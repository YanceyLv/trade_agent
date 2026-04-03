from dataclasses import dataclass, replace
from datetime import datetime, timezone
import math
from threading import Lock, Thread
from uuid import uuid4

from backend.core.review.fetcher import ReviewFetcher
from backend.core.review.parser import ReviewParser
from backend.core.review.repository import ReviewRepository
from backend.core.review.service import ReviewService


@dataclass(slots=True)
class ReviewSyncSummary:
    offset: int
    batch_size: int
    symbols_count: int
    fills_count: int
    inserted_count: int
    inserted_trade_fills_count: int
    inserted_completed_trades_count: int
    inserted_trade_legs_count: int
    inserted_trade_leg_fills_count: int
    symbols: list[str]


@dataclass(slots=True)
class ReviewSyncRoundSummary:
    batch_size: int
    total_batches: int
    total_symbols: int
    total_fills: int
    inserted_trade_fills_count: int
    inserted_completed_trades_count: int
    inserted_trade_legs_count: int
    inserted_trade_leg_fills_count: int


@dataclass(slots=True)
class ReviewSyncTaskStatus:
    task_id: str
    batch_size: int
    status: str
    total_symbols: int = 0
    processed_symbols: int = 0
    total_batches: int = 0
    processed_batches: int = 0
    total_fills: int = 0
    trade_fills_inserted_count: int = 0
    completed_trades_inserted_count: int = 0
    trade_legs_inserted_count: int = 0
    trade_leg_fills_inserted_count: int = 0
    message: str = ""
    started_at: datetime | None = None
    finished_at: datetime | None = None


class ReviewSyncService:
    """Sync review trade fills into MySQL and analyze them into review tables."""

    ALL_SYMBOLS_BATCH_SIZE = 1_000_000

    def __init__(
        self,
        fetcher: ReviewFetcher | None = None,
        parser: ReviewParser | None = None,
        repository: ReviewRepository | None = None,
        review_service: ReviewService | None = None,
    ):
        self.fetcher = fetcher or ReviewFetcher()
        self.parser = parser or ReviewParser()
        self.repository = repository or ReviewRepository()
        self.review_service = review_service or ReviewService(
            fetcher=self.fetcher,
            parser=self.parser,
            repository=self.repository,
        )

    def sync_trade_fills_batch(
        self,
        *,
        offset: int = 0,
        batch_size: int = 50,
    ) -> ReviewSyncSummary:
        symbols = self.fetcher.list_review_symbols(
            offset=offset,
            batch_size=batch_size,
        )
        raw_fills = self.fetcher.fetch_last_week_fills_for_symbols(symbols)
        normalized_fills = self.parser.parse_fills(raw_fills)
        inserted_trade_fills_count = self.repository.save_trade_fills(normalized_fills)
        analyze_summary = self.review_service.analyze_and_save_from_fills(
            normalized_fills
        )

        return ReviewSyncSummary(
            offset=offset,
            batch_size=batch_size,
            symbols_count=len(symbols),
            fills_count=len(normalized_fills),
            inserted_count=inserted_trade_fills_count,
            inserted_trade_fills_count=inserted_trade_fills_count,
            inserted_completed_trades_count=analyze_summary.inserted_trades_count,
            inserted_trade_legs_count=analyze_summary.inserted_legs_count,
            inserted_trade_leg_fills_count=(
                analyze_summary.inserted_trade_fills_count
            ),
            symbols=symbols,
        )

    def sync_all(
        self,
        *,
        batch_size: int = 50,
        progress_callback=None,
    ) -> ReviewSyncRoundSummary:
        all_symbols = self.fetcher.list_review_symbols(
            offset=0,
            batch_size=self.ALL_SYMBOLS_BATCH_SIZE,
        )
        total_symbols = len(all_symbols)
        total_batches = math.ceil(total_symbols / batch_size) if total_symbols else 0

        if progress_callback is not None:
            progress_callback(
                total_symbols=total_symbols,
                total_batches=total_batches,
                message="Sync task started",
            )

        total_fills = 0
        total_trade_fills_inserted = 0
        total_completed_trades_inserted = 0
        total_trade_legs_inserted = 0
        total_trade_leg_fills_inserted = 0
        processed_symbols = 0
        processed_batches = 0
        offset = 0

        while True:
            summary = self.sync_trade_fills_batch(
                offset=offset,
                batch_size=batch_size,
            )

            if summary.symbols_count == 0:
                break

            processed_batches += 1
            processed_symbols += summary.symbols_count
            total_fills += summary.fills_count
            total_trade_fills_inserted += summary.inserted_trade_fills_count
            total_completed_trades_inserted += (
                summary.inserted_completed_trades_count
            )
            total_trade_legs_inserted += summary.inserted_trade_legs_count
            total_trade_leg_fills_inserted += (
                summary.inserted_trade_leg_fills_count
            )

            if progress_callback is not None:
                progress_callback(
                    processed_symbols=processed_symbols,
                    processed_batches=processed_batches,
                    total_fills=total_fills,
                    trade_fills_inserted_count=total_trade_fills_inserted,
                    completed_trades_inserted_count=(
                        total_completed_trades_inserted
                    ),
                    trade_legs_inserted_count=total_trade_legs_inserted,
                    trade_leg_fills_inserted_count=(
                        total_trade_leg_fills_inserted
                    ),
                    message=(
                        f"Processed batch {processed_batches}/{total_batches}"
                    ),
                )

            offset += batch_size

        return ReviewSyncRoundSummary(
            batch_size=batch_size,
            total_batches=total_batches,
            total_symbols=total_symbols,
            total_fills=total_fills,
            inserted_trade_fills_count=total_trade_fills_inserted,
            inserted_completed_trades_count=total_completed_trades_inserted,
            inserted_trade_legs_count=total_trade_legs_inserted,
            inserted_trade_leg_fills_count=total_trade_leg_fills_inserted,
        )


class ReviewSyncTaskManager:
    """In-memory background sync task manager for review sync progress polling."""

    def __init__(self):
        self._lock = Lock()
        self._tasks: dict[str, ReviewSyncTaskStatus] = {}

    def start_task(self, *, batch_size: int) -> ReviewSyncTaskStatus:
        task_id = str(uuid4())
        task = ReviewSyncTaskStatus(
            task_id=task_id,
            batch_size=batch_size,
            status="pending",
            message="Task created",
        )

        with self._lock:
            self._tasks[task_id] = task

        thread = Thread(
            target=self._run_task,
            args=(task_id, batch_size),
            daemon=True,
        )
        thread.start()
        return self.get_task(task_id)

    def get_task(self, task_id: str) -> ReviewSyncTaskStatus | None:
        with self._lock:
            task = self._tasks.get(task_id)
            if task is None:
                return None
            return replace(task)

    def _run_task(self, task_id: str, batch_size: int) -> None:
        self._update_task(
            task_id,
            status="running",
            message="Sync task is running",
            started_at=datetime.now(timezone.utc),
        )

        service = ReviewSyncService()

        try:
            summary = service.sync_all(
                batch_size=batch_size,
                progress_callback=lambda **kwargs: self._update_task(
                    task_id,
                    **kwargs,
                ),
            )
        except Exception as exc:
            self._update_task(
                task_id,
                status="failed",
                message=f"{type(exc).__name__}: {exc}",
                finished_at=datetime.now(timezone.utc),
            )
            return

        self._update_task(
            task_id,
            status="success",
            total_symbols=summary.total_symbols,
            processed_symbols=summary.total_symbols,
            total_batches=summary.total_batches,
            processed_batches=summary.total_batches,
            total_fills=summary.total_fills,
            trade_fills_inserted_count=summary.inserted_trade_fills_count,
            completed_trades_inserted_count=(
                summary.inserted_completed_trades_count
            ),
            trade_legs_inserted_count=summary.inserted_trade_legs_count,
            trade_leg_fills_inserted_count=(
                summary.inserted_trade_leg_fills_count
            ),
            message="Sync task finished successfully",
            finished_at=datetime.now(timezone.utc),
        )

    def _update_task(self, task_id: str, **updates) -> None:
        with self._lock:
            task = self._tasks.get(task_id)
            if task is None:
                return
            for key, value in updates.items():
                setattr(task, key, value)


review_sync_task_manager = ReviewSyncTaskManager()
