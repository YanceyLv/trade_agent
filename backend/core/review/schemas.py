from datetime import datetime

from pydantic import BaseModel


class ReviewTradeItemResponse(BaseModel):
    trade_id: str
    symbol: str
    position_side: str
    open_time: datetime
    close_time: datetime
    duration_seconds: int
    closed_qty: float
    open_avg_price: float
    close_avg_price: float
    realized_pnl: float
    total_fee: float
    net_pnl: float
    fills_count: int


class ReviewLatestResponse(BaseModel):
    trades_count: int
    trades: list[ReviewTradeItemResponse]
