import os
import time
from datetime import datetime, timedelta, timezone
from typing import Any

import ccxt
from dotenv import load_dotenv

from backend.core.exchange.binance import create_exchange
from backend.core.review.models import RawTradeFill


load_dotenv()


class ReviewFetcher:
    """Fetch recent Binance Futures user trades as raw review fills."""

    API_KEY_ENV = "BINANCE_API_KEY"
    API_SECRET_ENV = "BINANCE_API_SECRET"
    DEFAULT_DAYS = 7
    DEFAULT_LIMIT = 1000
    MAX_SYMBOL_RETRIES = 3
    RETRY_SLEEP_SECONDS = 1

    def __init__(self, exchange: ccxt.Exchange | None = None):
        self.exchange = exchange or self._create_authenticated_exchange()
        self._review_symbols_cache: list[str] | None = None

    def fetch_last_week_fills(self) -> list[RawTradeFill]:
        """Fetch user trade fills from the last 7 days."""
        end_time = datetime.now(timezone.utc)
        start_time = end_time - timedelta(days=self.DEFAULT_DAYS)
        return self.fetch_recent_fills(start_time=start_time, end_time=end_time)

    def fetch_last_week_fills_for_symbols(
        self,
        symbols: list[str],
    ) -> list[RawTradeFill]:
        """Fetch user trade fills from the last 7 days for the given symbols."""
        end_time = datetime.now(timezone.utc)
        start_time = end_time - timedelta(days=self.DEFAULT_DAYS)
        return self.fetch_recent_fills(
            start_time=start_time,
            end_time=end_time,
            symbols=symbols,
        )

    def list_review_symbols(
        self,
        *,
        offset: int = 0,
        batch_size: int = 50,
    ) -> list[str]:
        """Return a deterministic batch of review symbols for incremental sync."""
        if offset < 0:
            raise ValueError("offset must be greater than or equal to 0")

        if batch_size <= 0:
            raise ValueError("batch_size must be greater than 0")

        symbols = self._get_futures_symbols()
        return symbols[offset:offset + batch_size]

    def refresh_review_symbols(self) -> list[str]:
        """Force reload and cache the review symbol universe."""
        self._review_symbols_cache = self._load_review_symbols()
        return self._review_symbols_cache

    def fetch_recent_fills(
        self,
        *,
        start_time: datetime,
        end_time: datetime,
        symbols: list[str] | None = None,
    ) -> list[RawTradeFill]:
        """Load raw fills for the requested time range."""
        start_time = self._ensure_utc(start_time)
        end_time = self._ensure_utc(end_time)

        if start_time >= end_time:
            raise ValueError("start_time must be earlier than end_time")

        symbols = symbols or self._get_futures_symbols()
        fills_by_key: dict[tuple[str, str], RawTradeFill] = {}

        for symbol in symbols:
            for fill in self._fetch_symbol_fills_with_retry(
                symbol=symbol,
                start_time=start_time,
                end_time=end_time,
            ):
                fills_by_key[(fill.symbol, fill.trade_id)] = fill

        fills = list(fills_by_key.values())
        fills.sort(key=lambda item: (item.time_ms, item.symbol, item.trade_id))
        return fills

    def _create_authenticated_exchange(self) -> ccxt.Exchange:
        api_key = os.getenv(self.API_KEY_ENV)
        api_secret = os.getenv(self.API_SECRET_ENV)

        if not api_key or not api_secret:
            raise RuntimeError(
                f"Missing Binance credentials. Set {self.API_KEY_ENV} and {self.API_SECRET_ENV}."
            )

        exchange = create_exchange()
        exchange.apiKey = api_key
        exchange.secret = api_secret
        return exchange

    def _get_futures_symbols(self) -> list[str]:
        if self._review_symbols_cache is None:
            self._review_symbols_cache = self._load_review_symbols()

        return self._review_symbols_cache

    def _load_review_symbols(self) -> list[str]:
        """Load Binance USDT-margined perpetual symbols as the review universe."""
        markets = self.exchange.load_markets()
        symbols: list[str] = []

        for symbol, market in markets.items():
            if not market.get("active", True):
                continue

            # Review currently targets Binance USDT perpetual contracts only,
            # which best matches the rest of the project's futures trading scope.
            if not market.get("swap"):
                continue

            if not market.get("linear"):
                continue

            if market.get("quote") != "USDT":
                continue

            symbols.append(symbol)

        return sorted(symbols)

    def _fetch_symbol_fills(
        self,
        *,
        symbol: str,
        start_time: datetime,
        end_time: datetime,
    ) -> list[RawTradeFill]:
        """Fetch one symbol's user trades with simple time-based pagination."""
        fills: list[RawTradeFill] = []
        since_ms = self._to_milliseconds(start_time)
        end_time_ms = self._to_milliseconds(end_time)

        while since_ms < end_time_ms:
            try:
                trades = self.exchange.fetch_my_trades(
                    symbol=symbol,
                    since=since_ms,
                    limit=self.DEFAULT_LIMIT,
                    params={
                        "startTime": since_ms,
                        "endTime": end_time_ms,
                    },
                )
            except ccxt.BadSymbol:
                # Some unified market symbols may not support private trade history.
                break
            except ccxt.BaseError as exc:
                raise RuntimeError(
                    f"Failed to fetch Binance Futures trades for {symbol}: {exc}"
                ) from exc

            if not trades:
                break

            for trade in trades:
                fills.append(self._to_raw_trade_fill(trade))

            last_trade_ms = max(
                self._extract_trade_timestamp_ms(trade)
                for trade in trades
            )

            if len(trades) < self.DEFAULT_LIMIT or last_trade_ms >= end_time_ms:
                break

            since_ms = last_trade_ms + 1

        return fills

    def _fetch_symbol_fills_with_retry(
        self,
        *,
        symbol: str,
        start_time: datetime,
        end_time: datetime,
    ) -> list[RawTradeFill]:
        """Retry one symbol a few times and skip it if network errors persist."""
        for attempt in range(1, self.MAX_SYMBOL_RETRIES + 1):
            try:
                return self._fetch_symbol_fills(
                    symbol=symbol,
                    start_time=start_time,
                    end_time=end_time,
                )
            except (ccxt.RequestTimeout, ccxt.NetworkError) as exc:
                if attempt >= self.MAX_SYMBOL_RETRIES:
                    print(
                        f"[review.fetcher] skip symbol={symbol} after "
                        f"{self.MAX_SYMBOL_RETRIES} attempts: "
                        f"{type(exc).__name__}: {exc}"
                    )
                    return []

                print(
                    f"[review.fetcher] retry symbol={symbol} "
                    f"attempt={attempt}/{self.MAX_SYMBOL_RETRIES} "
                    f"reason={type(exc).__name__}: {exc}"
                )
                time.sleep(self.RETRY_SLEEP_SECONDS)
            except ccxt.BaseError as exc:
                print(
                    f"[review.fetcher] skip symbol={symbol} after "
                    f"{attempt} attempts: "
                    f"{type(exc).__name__}: {exc}"
                )
                return []

    def _to_raw_trade_fill(self, trade: dict[str, Any]) -> RawTradeFill:
        info = trade.get("info") or {}
        time_ms = self._extract_trade_timestamp_ms(trade)
        symbol = (
            trade.get("symbol")
            or info.get("symbol")
            or ""
        )
        trade_id = str(
            trade.get("id")
            or info.get("id")
            or info.get("tradeId")
            or ""
        )

        if not symbol or not trade_id:
            raise ValueError("Trade payload missing required symbol or trade id")

        side = trade.get("side") or info.get("side")
        is_buyer = self._to_bool(
            info.get("buyer", trade.get("isBuyer"))
        )

        if side is None and is_buyer is not None:
            side = "BUY" if is_buyer else "SELL"

        return RawTradeFill(
            trade_id=trade_id,
            order_id=self._to_optional_string(
                trade.get("order")
                or info.get("orderId")
            ),
            symbol=symbol,
            side=side,
            position_side=info.get("positionSide"),
            price=self._to_optional_float(trade.get("price") or info.get("price")),
            qty=self._to_optional_float(
                trade.get("amount")
                or trade.get("contracts")
                or info.get("qty")
            ),
            quote_qty=self._to_optional_float(
                trade.get("cost")
                or info.get("quoteQty")
            ),
            realized_pnl=self._to_optional_float(info.get("realizedPnl")),
            commission=self._to_optional_float(
                trade.get("fee", {}).get("cost")
                if isinstance(trade.get("fee"), dict)
                else info.get("commission")
            ),
            commission_asset=(
                trade.get("fee", {}).get("currency")
                if isinstance(trade.get("fee"), dict)
                else info.get("commissionAsset")
            ),
            time_ms=time_ms,
            executed_at=datetime.fromtimestamp(time_ms / 1000, tz=timezone.utc),
            is_buyer=is_buyer,
            is_maker=self._to_bool(
                trade.get("maker", info.get("maker"))
            ),
            raw=info if info else trade,
        )

    @staticmethod
    def _ensure_utc(value: datetime) -> datetime:
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)

    @staticmethod
    def _to_milliseconds(value: datetime) -> int:
        return int(value.timestamp() * 1000)

    @staticmethod
    def _extract_trade_timestamp_ms(trade: dict[str, Any]) -> int:
        info = trade.get("info") or {}
        timestamp = (
            trade.get("timestamp")
            or info.get("time")
            or info.get("timestamp")
        )

        if timestamp is None:
            raise ValueError("Trade payload missing timestamp")

        return int(timestamp)

    @staticmethod
    def _to_optional_float(value: Any) -> float | None:
        if value is None or value == "":
            return None
        return float(value)

    @staticmethod
    def _to_optional_string(value: Any) -> str | None:
        if value is None or value == "":
            return None
        return str(value)

    @staticmethod
    def _to_bool(value: Any) -> bool | None:
        if value is None:
            return None
        if isinstance(value, bool):
            return value
        if isinstance(value, str):
            normalized = value.strip().lower()
            if normalized in {"true", "1"}:
                return True
            if normalized in {"false", "0"}:
                return False
        if isinstance(value, (int, float)):
            return bool(value)
        return None
