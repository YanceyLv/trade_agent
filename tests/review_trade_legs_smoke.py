from datetime import datetime, timedelta, timezone

from backend.core.review.analyzer import ReviewAnalyzer
from backend.core.review.repository import ReviewRepository


def main():
    end_time = datetime.now(timezone.utc)
    start_time = end_time - timedelta(days=7)

    repository = ReviewRepository()
    analyzer = ReviewAnalyzer()

    fills = repository.load_trade_fills(
        start_time=start_time,
        end_time=end_time,
    )
    trades, _ = analyzer.build_completed_trades_with_legs(fills)

    print("Review trade legs smoke test")
    print(f"fills_count={len(fills)}")
    print(f"completed_trades_count={len(trades)}")

    for trade_index, trade in enumerate(trades[:3], start=1):
        print(f"[trade {trade_index}]")
        print(f"trade_id={trade.trade_id}")
        print(f"symbol={trade.symbol}")
        print(f"position_side={trade.position_side}")
        print(f"open_time={trade.open_time.isoformat()}")
        print(f"close_time={trade.close_time.isoformat()}")
        print(f"closed_qty={trade.closed_qty}")
        print(f"net_pnl={trade.net_pnl}")
        print(f"fills_count={trade.fills_count}")
        print(f"legs_count={len(trade.legs)}")

        for leg in trade.legs:
            print(
                f"  leg sequence={leg.sequence}, "
                f"action_type={leg.action_type}, "
                f"executed_at={leg.executed_at.isoformat()}, "
                f"qty={leg.qty}, "
                f"avg_price={leg.avg_price}, "
                f"realized_pnl={leg.realized_pnl}, "
                f"total_fee={leg.total_fee}, "
                f"fills_count={len(leg.fills)}"
            )


if __name__ == "__main__":
    main()
