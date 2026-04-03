# main.py

from backend.core.data.market import get_high_volume_symbols
from backend.core.exchange.binance import create_exchange
from backend.core.scanner.scanner import scan_symbols
from backend.config import KLINE_LIMIT, TIMEFRAME, VOLUME_THRESHOLD


def main():
    print("Manual test script. Start the backend service with: uvicorn backend.app:app")

    exchange = create_exchange()
    symbols = get_high_volume_symbols(VOLUME_THRESHOLD)
    results = scan_symbols(exchange, symbols, TIMEFRAME, KLINE_LIMIT)

    print("\n=== 最终信号 ===")

    if not results:
        print("⚠️ 没有信号")
        return

    for result in results:
        print(result)


if __name__ == "__main__":
    main()
