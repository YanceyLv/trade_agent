from typing import Any

from pydantic import BaseModel, Field

from backend.config import (
    ACTIVE_STRATEGY,
    KLINE_LIMIT,
    RESONANCE_TIMEFRAMES,
    TIMEFRAME,
    VOLUME_THRESHOLD,
)


DEFAULT_CONFIRMATION_TIMEFRAME = (
    RESONANCE_TIMEFRAMES[1]
    if len(RESONANCE_TIMEFRAMES) > 1
    else TIMEFRAME
)


class StrategyInfo(BaseModel):
    name: str
    display_name: str
    description: str


class StrategiesResponse(BaseModel):
    active_strategy: str
    strategies: list[StrategyInfo]


class ScanRequest(BaseModel):
    strategy: str = Field(default=ACTIVE_STRATEGY)
    timeframe: str = Field(default=TIMEFRAME)
    confirmation_timeframe: str = Field(default=DEFAULT_CONFIRMATION_TIMEFRAME)
    volume_threshold: float = Field(default=VOLUME_THRESHOLD, gt=0)
    kline_limit: int = Field(default=KLINE_LIMIT, ge=30, le=1000)


class ScanSettings(BaseModel):
    strategy: str
    timeframe: str
    confirmation_timeframe: str
    volume_threshold: float
    kline_limit: int


class ScanResponse(BaseModel):
    run_id: str
    scanned_at: str
    settings: ScanSettings
    universe_size: int
    signal_count: int
    signals: list[dict[str, Any]]


class LatestSignalsResponse(BaseModel):
    has_data: bool
    latest: ScanResponse | None


class ReviewTradeResponse(BaseModel):
    trade_id: str
    symbol: str
    position_side: str
    open_time: str
    close_time: str
    duration_seconds: int
    closed_qty: float
    open_avg_price: float
    close_avg_price: float
    realized_pnl: float
    total_fee: float
    net_pnl: float
    fills_count: int


class ReviewTradesResponse(BaseModel):
    days: int
    symbol: str | None
    position_side: str | None
    count: int
    trades: list[ReviewTradeResponse]


class ReviewTradeLegResponse(BaseModel):
    leg_id: str
    completed_trade_id: str
    symbol: str
    position_side: str
    action_type: str
    executed_at: str
    qty: float
    avg_price: float
    realized_pnl: float
    total_fee: float
    sequence: int
    fills_count: int


class ReviewTradeLegsResponse(BaseModel):
    completed_trade_id: str
    count: int
    legs: list[ReviewTradeLegResponse]


class ReviewSyncStartRequest(BaseModel):
    batch_size: int = Field(default=20, ge=1, le=500)


class ReviewSyncStartResponse(BaseModel):
    task_id: str
    status: str
    message: str
    batch_size: int
    started_at: str | None
    finished_at: str | None


class ReviewSyncTaskResponse(BaseModel):
    task_id: str
    status: str
    batch_size: int
    total_batches: int
    processed_batches: int
    total_symbols: int
    processed_symbols: int
    total_fills: int
    inserted_trade_fills_count: int
    inserted_completed_trades_count: int
    inserted_trade_legs_count: int
    inserted_trade_leg_fills_count: int
    message: str
    started_at: str | None
    finished_at: str | None
