from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from backend.schemas import (
    LatestSignalsResponse,
    ScanRequest,
    ScanResponse,
    StrategiesResponse,
)
from backend.service import execute_scan, get_strategy_payload
from backend.state import latest_signals_store
from config import ACTIVE_STRATEGY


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
