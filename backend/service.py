from datetime import datetime, timezone
from uuid import uuid4

from backend.core.data.market import get_high_volume_symbols
from backend.core.exchange.binance import create_exchange
from backend.core.scanner.scanner import scan_symbols
from backend.core.strategy.registry import get_strategy, list_strategies


def get_strategy_payload(active_strategy):
    get_strategy(active_strategy)
    return {
        "active_strategy": active_strategy,
        "strategies": list_strategies(),
    }


def execute_scan(scan_request):
    strategy = get_strategy(scan_request.strategy)
    exchange = create_exchange()
    symbols = get_high_volume_symbols(scan_request.volume_threshold)

    scan_result = scan_symbols(
        exchange=exchange,
        symbols=symbols,
        timeframe=scan_request.timeframe,
        limit=scan_request.kline_limit,
        strategy_name=strategy.name,
        strategy_options={
            "resonance_timeframes": [
                scan_request.timeframe,
                scan_request.confirmation_timeframe,
            ],
        },
    )

    return {
        "run_id": str(uuid4()),
        "scanned_at": datetime.now(timezone.utc).isoformat(),
        "settings": {
            "strategy": strategy.name,
            "timeframe": scan_request.timeframe,
            "confirmation_timeframe": scan_request.confirmation_timeframe,
            "volume_threshold": scan_request.volume_threshold,
            "kline_limit": scan_request.kline_limit,
        },
        "universe_size": len(symbols),
        "signal_count": len(scan_result),
        "signals": scan_result,
    }
