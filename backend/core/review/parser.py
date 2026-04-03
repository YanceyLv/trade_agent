from backend.core.review.models import NormalizedFill, RawTradeFill


class ReviewParser:
    """Convert exchange-specific raw fills into canonical review models."""

    def parse_fills(self, raw_fills: list[RawTradeFill]) -> list[NormalizedFill]:
        """Normalize raw fills into a consistent internal format."""
        return self.normalize_trade_fills(raw_fills)

    def normalize_trade_fills(
        self,
        fills: list[RawTradeFill],
    ) -> list[NormalizedFill]:
        """Normalize raw trade fills and return them ordered by execution time."""
        normalized_fills = [
            self._normalize_fill(fill)
            for fill in fills
        ]
        return sorted(
            normalized_fills,
            key=lambda item: (item.executed_at, item.time_ms, item.symbol, item.trade_id),
        )

    def _normalize_fill(self, fill: RawTradeFill) -> NormalizedFill:
        side = self._normalize_side(fill)
        position_side = self._normalize_position_side(fill.position_side)
        qty = self._normalize_number(fill.qty)
        price = self._normalize_number(fill.price)
        quote_quantity = self._normalize_quote_quantity(fill, price=price, qty=qty)
        fee = self._normalize_number(fill.commission)
        realized_pnl = self._normalize_number(fill.realized_pnl)
        signed_qty = qty if side == "BUY" else -qty

        return NormalizedFill(
            trade_id=fill.trade_id,
            order_id=fill.order_id,
            symbol=fill.symbol,
            executed_at=fill.executed_at,
            side=side,
            position_side=position_side,
            price=price,
            qty=qty,
            signed_qty=signed_qty,
            quote_quantity=quote_quantity,
            realized_pnl=realized_pnl,
            fee=fee,
            fee_asset=fill.commission_asset,
            time_ms=fill.time_ms,
            is_buyer=fill.is_buyer,
            is_maker=fill.is_maker,
        )

    def _normalize_side(self, fill: RawTradeFill) -> str:
        if fill.side:
            side = fill.side.strip().upper()
            if side in {"BUY", "SELL"}:
                return side

        if fill.is_buyer is True:
            return "BUY"

        if fill.is_buyer is False:
            return "SELL"

        raise ValueError(
            f"Unable to normalize side for trade {fill.trade_id} on {fill.symbol}"
        )

    @staticmethod
    def _normalize_position_side(position_side: str | None) -> str:
        if not position_side:
            return "BOTH"

        normalized = position_side.strip().upper()
        if normalized in {"LONG", "SHORT", "BOTH"}:
            return normalized

        return "BOTH"

    @staticmethod
    def _normalize_number(value: float | None) -> float:
        if value is None:
            return 0.0
        return float(value)

    def _normalize_quote_quantity(
        self,
        fill: RawTradeFill,
        *,
        price: float,
        qty: float,
    ) -> float:
        if fill.quote_qty is not None:
            return float(fill.quote_qty)

        if price > 0 and qty > 0:
            return price * qty

        return 0.0
