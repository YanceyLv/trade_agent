# data/market.py

import pandas as pd
import requests
from backend.config import PROXY


def fetch_ohlcv(exchange, symbol: str, timeframe: str, limit: int) -> pd.DataFrame:
    ohlcv = exchange.fetch_ohlcv(symbol=symbol, timeframe=timeframe, limit=limit)

    df = pd.DataFrame(ohlcv, columns=[
        "timestamp", "open", "high", "low", "close", "volume"
    ])
    df["timestamp"] = pd.to_datetime(df["timestamp"], unit="ms")

    return df


def get_high_volume_symbols(threshold: float):
    url = "https://fapi.binance.com/fapi/v1/ticker/24hr"

    res = requests.get(url, proxies=PROXY, timeout=10)
    data = res.json()

    symbols = []

    for item in data:
        try:
            symbol = item["symbol"]

            if not symbol.endswith("USDT"):
                continue

            quote_volume = float(item["quoteVolume"])
            price = float(item["lastPrice"])

            if price < 0.01:
                continue

            if quote_volume >= threshold:
                symbols.append(symbol.replace("USDT", "/USDT"))

        except Exception:
            continue

    print(f"\n筛选出 {len(symbols)} 个币（成交额>1亿）")

    return symbols
