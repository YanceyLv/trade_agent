# exchange/binance.py

import ccxt
from config import PROXY


def create_exchange():
    return ccxt.binance({
        "enableRateLimit": True,
        "proxies": PROXY,
        "options": {
            "defaultType": "future",
        },
    })