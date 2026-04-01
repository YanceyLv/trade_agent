# scanner/scanner.py

import time
from config import SLEEP_INTERVAL
from data.market import fetch_ohlcv
from strategy.indicators import add_indicators
from strategy.signal import generate_signal


def scan_symbols(exchange, symbols, timeframe, limit):
    results = []

    for i, symbol in enumerate(symbols):
        print(f"\n====== {symbol} ({i+1}/{len(symbols)}) ======")

        try:
            df = fetch_ohlcv(exchange, symbol, timeframe, limit)
            df = add_indicators(df)

            result = generate_signal(df, symbol, timeframe)

            if result["signal"] != "观望":
                results.append(result)

            time.sleep(SLEEP_INTERVAL)

        except Exception as e:
            print(f"{symbol} 出错: {e}")

    return results