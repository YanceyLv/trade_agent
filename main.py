# main.py

from exchange.binance import create_exchange
from data.market import get_high_volume_symbols
from scanner.scanner import scan_symbols
from config import TIMEFRAME, KLINE_LIMIT, VOLUME_THRESHOLD


def main():
    exchange = create_exchange()

    symbols = get_high_volume_symbols(VOLUME_THRESHOLD)

    results = scan_symbols(exchange, symbols, TIMEFRAME, KLINE_LIMIT)

    print("\n=== 最终信号 ===")

    if not results:
        print("⚠️ 没有信号")
    else:
        for r in results:
            print(r)


if __name__ == "__main__":
    main()