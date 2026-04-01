from typing import Any

from pydantic import BaseModel, Field

from config import (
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
