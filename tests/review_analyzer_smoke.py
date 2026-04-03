import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pymysql
from dotenv import load_dotenv

from backend.core.review.service import ReviewService


def print_database_verification():
    root = Path(__file__).resolve().parents[1]
    load_dotenv(root / ".env")

    connection = pymysql.connect(
        host=os.getenv("MYSQL_HOST", "127.0.0.1"),
        port=int(os.getenv("MYSQL_PORT", "3306")),
        user=os.getenv("MYSQL_USER"),
        password=os.getenv("MYSQL_PASSWORD"),
        database=os.getenv("MYSQL_DATABASE") or "trade_agent",
        charset="utf8mb4",
        autocommit=True,
        cursorclass=pymysql.cursors.DictCursor,
    )

    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT COUNT(*) AS total FROM completed_trades")
            completed_trades_total = int(cursor.fetchone()["total"])

            cursor.execute("SELECT COUNT(*) AS total FROM completed_trade_fills")
            completed_trade_fills_total = int(cursor.fetchone()["total"])

            cursor.execute(
                """
                SELECT
                    completed_trade_id,
                    symbol,
                    position_side,
                    open_time,
                    close_time,
                    closed_qty,
                    net_pnl,
                    fills_count
                FROM completed_trades
                ORDER BY id DESC
                LIMIT 5
                """
            )
            latest_trades = cursor.fetchall()

            mapping_count = None
            if latest_trades:
                cursor.execute(
                    """
                    SELECT COUNT(*) AS total
                    FROM completed_trade_fills
                    WHERE completed_trade_id = %s
                    """,
                    (latest_trades[0]["completed_trade_id"],),
                )
                mapping_count = int(cursor.fetchone()["total"])
    finally:
        connection.close()

    print("Database verification")
    print(f"completed_trades_total={completed_trades_total}")
    print(f"completed_trade_fills_total={completed_trade_fills_total}")

    for index, trade in enumerate(latest_trades, start=1):
        print(f"[saved_trade {index}]")
        print(f"trade_id={trade['completed_trade_id']}")
        print(f"symbol={trade['symbol']}")
        print(f"position_side={trade['position_side']}")
        print(f"open_time={trade['open_time']}")
        print(f"close_time={trade['close_time']}")
        print(f"closed_qty={trade['closed_qty']}")
        print(f"net_pnl={trade['net_pnl']}")
        print(f"fills_count={trade['fills_count']}")

    if latest_trades and mapping_count is not None:
        print(
            "first_saved_trade_fill_mappings="
            f"{mapping_count}"
        )


def main():
    end_time = datetime.now(timezone.utc)
    start_time = end_time - timedelta(days=7)

    service = ReviewService()
    summary = service.analyze_and_save_completed_trades(
        start_time=start_time,
        end_time=end_time,
    )

    print("Review analyze-and-save smoke test")
    print(f"fills_count={summary.fills_count}")
    print(f"completed_trades_count={summary.trades_count}")
    print(f"inserted_completed_trades_count={summary.inserted_trades_count}")
    print(f"inserted_completed_trade_fills_count={summary.inserted_trade_fills_count}")

    print_database_verification()


if __name__ == "__main__":
    main()
