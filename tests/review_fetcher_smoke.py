import os

from backend.core.review.fetcher import ReviewFetcher
from backend.core.review.models import RawTradeFill


def main():
    has_api_key = bool(os.getenv("BINANCE_API_KEY"))
    has_api_secret = bool(os.getenv("BINANCE_API_SECRET"))

    print(f"BINANCE_API_KEY detected: {has_api_key}")
    print(f"BINANCE_API_SECRET detected: {has_api_secret}")

    try:
        fetcher = ReviewFetcher()
        fills = fetcher.fetch_last_week_fills()
    except Exception as exc:
        print(f"Fetcher raised: {type(exc).__name__}")
        print(f"Message: {exc}")
        return

    if not isinstance(fills, list):
        print(f"Unexpected result type: {type(fills).__name__}")
        return

    if not all(isinstance(fill, RawTradeFill) for fill in fills):
        print("Returned list contains non-RawTradeFill items")
        return

    print(f"Fetched fills count: {len(fills)}")

    if not fills:
        print(
            "No fills returned. This may mean there were no Binance Futures trades "
            "in the last 7 days, or there may be an issue with API permissions, "
            "time range handling, or the current symbol scanning approach."
        )
        return

    for index, fill in enumerate(fills[:3], start=1):
        print(
            f"[{index}] "
            f"symbol={fill.symbol}, "
            f"side={fill.side}, "
            f"position_side={fill.position_side}, "
            f"qty={fill.qty}, "
            f"executed_at={fill.executed_at.isoformat()}"
        )


if __name__ == "__main__":
    main()
