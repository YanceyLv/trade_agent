# exchange/binance.py

import ccxt
from backend.config import PROXY


def create_exchange():
    return ccxt.binance({
        "enableRateLimit": True,
        "adjustForTimeDifference": True,
        "proxies": PROXY,
        "options": {
            "defaultType": "future",
        },
    })
