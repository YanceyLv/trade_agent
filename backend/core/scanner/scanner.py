# scanner/scanner.py

import time
from backend.config import ACTIVE_STRATEGY, SLEEP_INTERVAL
from backend.core.strategy.registry import get_strategy


def scan_symbols(
    exchange,
    symbols,
    timeframe,
    limit,
    strategy_name=None,
    strategy_options=None,
):
    results = []
    strategy = get_strategy(strategy_name or ACTIVE_STRATEGY)

    for i, symbol in enumerate(symbols):
        print(f"\n====== {symbol} ({i+1}/{len(symbols)}) ======")

        try:
            result = strategy.run(
                exchange,
                symbol,
                timeframe,
                limit,
                options=strategy_options,
            )

            if result["signal"] != "观望":
                results.append(result)

            time.sleep(SLEEP_INTERVAL)

        except Exception as e:
            print(f"{symbol} 出错: {e}")

    return results
