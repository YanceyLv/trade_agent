# config.py

PROXY = {
    "http": "http://127.0.0.1:7890",
    "https": "http://127.0.0.1:7890",
}

TIMEFRAME = "15m"
RESONANCE_TIMEFRAMES = [TIMEFRAME, "1h"]
ACTIVE_STRATEGY = "ema_rsi_atr"
KLINE_LIMIT = 100

VOLUME_THRESHOLD = 100_000_000  # 1亿

SLEEP_INTERVAL = 0.1
