# backend.config

import os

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

MYSQL_HOST = os.getenv("MYSQL_HOST", "127.0.0.1")
MYSQL_PORT = int(os.getenv("MYSQL_PORT", "3306"))
MYSQL_DATABASE = os.getenv("MYSQL_DATABASE")
MYSQL_USER = os.getenv("MYSQL_USER")
MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD")
