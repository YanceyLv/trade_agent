from dataclasses import dataclass, field
from datetime import datetime
from typing import Any


@dataclass(slots=True)
class RawTradeFill:
    """Raw user-trade payload close to Binance Futures trade history fields."""

    trade_id: str
    order_id: str | None
    symbol: str
    # Exchange-reported order side such as BUY / SELL.
    side: str | None
    # Exchange-reported position side such as LONG / SHORT / BOTH.
    position_side: str | None
    price: float | None
    qty: float | None
    quote_qty: float | None
    realized_pnl: float | None
    commission: float | None
    commission_asset: str | None
    time_ms: int
    executed_at: datetime
    # Binance buyer flag on the fill itself, independent from position direction.
    is_buyer: bool | None = None
    is_maker: bool | None = None
    raw: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class NormalizedFill:
    """Canonical fill shape used by downstream review parsing and analysis."""

    trade_id: str
    order_id: str | None
    symbol: str
    executed_at: datetime
    side: str
    position_side: str
    price: float
    qty: float
    signed_qty: float
    quote_quantity: float
    realized_pnl: float
    fee: float
    fee_asset: str | None
    time_ms: int
    is_buyer: bool | None = None
    is_maker: bool | None = None


@dataclass(slots=True)
class TradeLeg:
    """Single semantic trading action within one completed trade."""

    leg_id: str
    completed_trade_id: str
    symbol: str
    position_side: str
    action_type: str
    executed_at: datetime
    qty: float
    avg_price: float
    realized_pnl: float
    total_fee: float
    sequence: int
    fills_count: int = 0
    fills: list[NormalizedFill] = field(default_factory=list)


@dataclass(slots=True)
class CompletedTrade:
    """Single completed round-trip trade reconstructed from normalized fills."""

    trade_id: str
    symbol: str
    position_side: str
    open_time: datetime
    close_time: datetime
    duration_seconds: int
    # Total closed quantity for this completed round-trip trade.
    closed_qty: float
    open_avg_price: float
    close_avg_price: float
    realized_pnl: float
    total_fee: float
    net_pnl: float
    fills_count: int
    fills: list[NormalizedFill] = field(default_factory=list)
    legs: list[TradeLeg] = field(default_factory=list)
