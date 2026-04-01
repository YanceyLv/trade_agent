import ccxt
import pandas as pd

proxy = {
    "http": "http://127.0.0.1:7890",
    "https": "http://127.0.0.1:7890",
}

exchange = ccxt.binance({
    "enableRateLimit": True,
    "proxies": proxy,
    "options": {
        "defaultType": "future",  # 👈 关键
    },
})

ohlcv = exchange.fetch_ohlcv("ETH/USDT", timeframe="15m", limit=20)

df = pd.DataFrame(ohlcv, columns=[
    "timestamp", "open", "high", "low", "close", "volume"
])

df["timestamp"] = pd.to_datetime(df["timestamp"], unit="ms")

print(df.tail(5))
