from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from backend.core.review.models import CompletedTrade, TradeLeg
from backend.core.review.service import ReviewService
from backend.core.review.sync import review_sync_task_manager
from backend.schemas import (
    LatestSignalsResponse,
    ReviewSyncStartRequest,
    ReviewSyncStartResponse,
    ReviewSyncTaskResponse,
    ReviewTradeLegResponse,
    ReviewTradeLegsResponse,
    ReviewTradeResponse,
    ReviewTradesResponse,
    ScanRequest,
    ScanResponse,
    StrategiesResponse,
)
from backend.service import execute_scan, get_strategy_payload
from backend.state import latest_signals_store
from backend.config import ACTIVE_STRATEGY


load_dotenv()


app = FastAPI(
    title="Trade Agent API",
    version="0.1.0",
    description="FastAPI service for strategy discovery and manual signal scans.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/strategies", response_model=StrategiesResponse)
def list_available_strategies():
    try:
        return get_strategy_payload(ACTIVE_STRATEGY)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/scan", response_model=ScanResponse)
def run_scan(scan_request: ScanRequest):
    try:
        result = execute_scan(scan_request)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    latest_signals_store.set(result)
    return result


@app.get("/signals/latest", response_model=LatestSignalsResponse)
def get_latest_signals():
    latest = latest_signals_store.get()
    return {
        "has_data": latest is not None,
        "latest": latest,
    }


def serialize_completed_trade(trade: CompletedTrade) -> dict:
    return {
        "trade_id": trade.trade_id,
        "symbol": trade.symbol,
        "position_side": trade.position_side,
        "open_time": trade.open_time.isoformat(),
        "close_time": trade.close_time.isoformat(),
        "duration_seconds": trade.duration_seconds,
        "closed_qty": trade.closed_qty,
        "open_avg_price": trade.open_avg_price,
        "close_avg_price": trade.close_avg_price,
        "realized_pnl": trade.realized_pnl,
        "total_fee": trade.total_fee,
        "net_pnl": trade.net_pnl,
        "fills_count": trade.fills_count,
    }


def serialize_trade_leg(leg: TradeLeg) -> dict:
    return {
        "leg_id": leg.leg_id,
        "completed_trade_id": leg.completed_trade_id,
        "symbol": leg.symbol,
        "position_side": leg.position_side,
        "action_type": leg.action_type,
        "executed_at": leg.executed_at.isoformat(),
        "qty": leg.qty,
        "avg_price": leg.avg_price,
        "realized_pnl": leg.realized_pnl,
        "total_fee": leg.total_fee,
        "sequence": leg.sequence,
        "fills_count": leg.fills_count,
    }


def serialize_review_sync_task(task) -> dict:
    return {
        "task_id": task.task_id,
        "status": task.status,
        "batch_size": task.batch_size,
        "total_batches": task.total_batches,
        "processed_batches": task.processed_batches,
        "total_symbols": task.total_symbols,
        "processed_symbols": task.processed_symbols,
        "total_fills": task.total_fills,
        "inserted_trade_fills_count": task.trade_fills_inserted_count,
        "inserted_completed_trades_count": task.completed_trades_inserted_count,
        "inserted_trade_legs_count": task.trade_legs_inserted_count,
        "inserted_trade_leg_fills_count": task.trade_leg_fills_inserted_count,
        "message": task.message,
        "started_at": task.started_at.isoformat() if task.started_at else None,
        "finished_at": task.finished_at.isoformat() if task.finished_at else None,
    }


@app.get("/review/trades", response_model=ReviewTradesResponse)
def list_review_trades(
    days: int = 7,
    symbol: str | None = None,
    position_side: str | None = None,
):
    trades = ReviewService().get_completed_trades(
        days=days,
        symbol=symbol,
        position_side=position_side,
    )
    return {
        "days": days,
        "symbol": symbol,
        "position_side": position_side,
        "count": len(trades),
        "trades": [serialize_completed_trade(trade) for trade in trades],
    }


@app.get(
    "/review/trades/{completed_trade_id:path}/legs",
    response_model=ReviewTradeLegsResponse,
)
def list_review_trade_legs(completed_trade_id: str):
    legs = ReviewService().get_trade_legs(completed_trade_id)
    if not legs:
        raise HTTPException(status_code=404, detail="Completed trade not found")

    return {
        "completed_trade_id": completed_trade_id,
        "count": len(legs),
        "legs": [serialize_trade_leg(leg) for leg in legs],
    }


@app.post("/review/sync/start", response_model=ReviewSyncStartResponse)
def start_review_sync(request: ReviewSyncStartRequest):
    task = review_sync_task_manager.start_task(batch_size=request.batch_size)
    return {
        "task_id": task.task_id,
        "status": task.status,
        "message": task.message,
        "batch_size": task.batch_size,
        "started_at": task.started_at.isoformat() if task.started_at else None,
        "finished_at": task.finished_at.isoformat() if task.finished_at else None,
    }


@app.get("/review/sync/{task_id}", response_model=ReviewSyncTaskResponse)
def get_review_sync_task(task_id: str):
    task = review_sync_task_manager.get_task(task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Sync task not found")

    return serialize_review_sync_task(task)
