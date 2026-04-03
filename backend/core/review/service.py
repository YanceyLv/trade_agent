from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from backend.core.review.analyzer import ReviewAnalyzer
from backend.core.review.fetcher import ReviewFetcher
from backend.core.review.models import CompletedTrade, NormalizedFill
from backend.core.review.parser import ReviewParser
from backend.core.review.repository import ReviewRepository


@dataclass(slots=True)
class ReviewAnalyzeSummary:
    fills_count: int
    trades_count: int
    legs_count: int
    inserted_trades_count: int
    inserted_legs_count: int
    inserted_trade_fills_count: int


class ReviewService:
    """Coordinate review fetch, parse, analyze, persistence, and queries."""

    def __init__(
        self,
        fetcher: ReviewFetcher | None = None,
        parser: ReviewParser | None = None,
        analyzer: ReviewAnalyzer | None = None,
        repository: ReviewRepository | None = None,
    ):
        self.fetcher = fetcher or ReviewFetcher()
        self.parser = parser or ReviewParser()
        self.analyzer = analyzer or ReviewAnalyzer()
        self.repository = repository or ReviewRepository()

    def review_latest(
        self,
        *,
        start_time: datetime,
        end_time: datetime,
    ) -> list[CompletedTrade]:
        """Load stored fills and build completed trades for a time range."""
        fills = self.repository.load_trade_fills(
            start_time=start_time,
            end_time=end_time,
        )
        return self.analyzer.build_completed_trades(fills)

    def get_completed_trades(
        self,
        *,
        days: int = 7,
        symbol: str | None = None,
        position_side: str | None = None,
    ) -> list[CompletedTrade]:
        """List persisted completed trades for recent days."""
        return self.repository.list_completed_trades(
            days=days,
            symbol=symbol,
            position_side=position_side,
        )

    def get_trade_legs(
        self,
        completed_trade_id: int | str,
    ):
        """List persisted trade legs for one completed trade."""
        return self.repository.list_trade_legs(completed_trade_id)

    def get_completed_trade_detail(
        self,
        review_trade_id: str,
    ) -> CompletedTrade | None:
        """Load one persisted completed trade with legs and fills."""
        return self.repository.get_completed_trade_detail(review_trade_id)

    def analyze_and_save_from_fills(
        self,
        fills: list[NormalizedFill],
    ) -> ReviewAnalyzeSummary:
        """Analyze one in-memory batch of normalized fills and persist results."""
        trades, legs = self.analyzer.build_completed_trades_with_legs(fills)
        inserted_trades_count = self.repository.save_completed_trades(trades)
        inserted_legs_count = self.repository.save_trade_legs(legs)
        inserted_trade_fills_count = self.repository.save_trade_leg_fills(legs)

        return ReviewAnalyzeSummary(
            fills_count=len(fills),
            trades_count=len(trades),
            legs_count=len(legs),
            inserted_trades_count=inserted_trades_count,
            inserted_legs_count=inserted_legs_count,
            inserted_trade_fills_count=inserted_trade_fills_count,
        )

    def analyze_and_save_completed_trades(
        self,
        *,
        days: int = 7,
        symbol: str | None = None,
        start_time: datetime | None = None,
        end_time: datetime | None = None,
    ) -> ReviewAnalyzeSummary:
        """Read stored fills, analyze trades and legs, then persist results."""
        if end_time is None:
            end_time = datetime.now(timezone.utc)

        if start_time is None:
            start_time = end_time - timedelta(days=days)

        fills = self.repository.load_trade_fills(
            start_time=start_time,
            end_time=end_time,
            symbol=symbol,
        )
        return self.analyze_and_save_from_fills(fills)
