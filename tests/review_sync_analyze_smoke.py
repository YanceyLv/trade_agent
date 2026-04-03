import argparse
import os
from pathlib import Path
import time

import pymysql
from dotenv import load_dotenv

from backend.core.review.sync import ReviewSyncService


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
            totals = {}
            for table_name in [
                "trade_fills",
                "completed_trades",
                "trade_legs",
                "trade_leg_fills",
            ]:
                cursor.execute(f"SELECT COUNT(*) AS total FROM {table_name}")
                totals[table_name] = int(cursor.fetchone()["total"])

            cursor.execute(
                """
                SELECT
                    id,
                    completed_trade_id,
                    symbol,
                    position_side,
                    open_time,
                    close_time,
                    closed_qty,
                    net_pnl
                FROM completed_trades
                ORDER BY id DESC
                LIMIT 1
                """
            )
            latest_trade = cursor.fetchone()

            latest_legs = []
            latest_leg_fills = []
            latest_leg_fill_count = 0

            if latest_trade is not None:
                cursor.execute(
                    """
                    SELECT
                        id,
                        trade_leg_id,
                        action_type,
                        executed_at,
                        qty,
                        avg_price,
                        sequence
                    FROM trade_legs
                    WHERE completed_trade_id = %s
                    ORDER BY sequence ASC, executed_at ASC, id ASC
                    """,
                    (latest_trade["completed_trade_id"],),
                )
                latest_legs = cursor.fetchall()

                if latest_legs:
                    cursor.execute(
                        """
                        SELECT COUNT(*) AS total
                        FROM trade_leg_fills
                        WHERE trade_leg_id = %s
                        """,
                        (latest_legs[0]["trade_leg_id"],),
                    )
                    latest_leg_fill_count = int(cursor.fetchone()["total"])

                    cursor.execute(
                        """
                        SELECT
                            tlf.fill_sequence,
                            tf.trade_id,
                            tf.symbol,
                            tf.side,
                            tf.position_side,
                            tf.qty,
                            tf.price,
                            tf.executed_at
                        FROM trade_leg_fills tlf
                        INNER JOIN trade_fills tf
                            ON tf.id = tlf.fill_id
                        WHERE tlf.trade_leg_id = %s
                        ORDER BY tlf.fill_sequence ASC, tf.id ASC
                        LIMIT 5
                        """,
                        (latest_legs[0]["trade_leg_id"],),
                    )
                    latest_leg_fills = cursor.fetchall()
    finally:
        connection.close()

    print("Database verification")
    print(f"trade_fills_total={totals['trade_fills']}")
    print(f"completed_trades_total={totals['completed_trades']}")
    print(f"trade_legs_total={totals['trade_legs']}")
    print(f"trade_leg_fills_total={totals['trade_leg_fills']}")

    if latest_trade is None:
        print("latest_completed_trade=empty")
        return

    print("[latest_completed_trade]")
    print(f"id={latest_trade['id']}")
    print(f"trade_id={latest_trade['completed_trade_id']}")
    print(f"symbol={latest_trade['symbol']}")
    print(f"position_side={latest_trade['position_side']}")
    print(f"open_time={latest_trade['open_time']}")
    print(f"close_time={latest_trade['close_time']}")
    print(f"closed_qty={latest_trade['closed_qty']}")
    print(f"net_pnl={latest_trade['net_pnl']}")

    print(f"latest_completed_trade_legs_count={len(latest_legs)}")
    for leg in latest_legs:
        print("[trade_leg]")
        print(f"id={leg['id']}")
        print(f"action_type={leg['action_type']}")
        print(f"executed_at={leg['executed_at']}")
        print(f"qty={leg['qty']}")
        print(f"avg_price={leg['avg_price']}")
        print(f"sequence={leg['sequence']}")

    if latest_legs:
        print(
            "first_trade_leg_fill_count="
            f"{latest_leg_fill_count}"
        )
        for fill in latest_leg_fills:
            print("[trade_leg_fill]")
            print(f"fill_sequence={fill['fill_sequence']}")
            print(f"trade_id={fill['trade_id']}")
            print(f"symbol={fill['symbol']}")
            print(f"side={fill['side']}")
            print(f"position_side={fill['position_side']}")
            print(f"qty={fill['qty']}")
            print(f"price={fill['price']}")
            print(f"executed_at={fill['executed_at']}")


def main():
    parser = argparse.ArgumentParser(
        description="Run one full review sync-and-analyze round and verify results."
    )
    parser.add_argument("--batch-size", type=int, default=20)
    args = parser.parse_args()

    service = ReviewSyncService()
    offset = 0
    total_batches = 0
    total_symbols = 0
    total_fills = 0
    total_trade_fills_inserted = 0
    total_completed_trades_inserted = 0
    total_trade_legs_inserted = 0
    total_trade_leg_fills_inserted = 0

    while True:
        summary = service.sync_trade_fills_batch(
            offset=offset,
            batch_size=args.batch_size,
        )

        if summary.symbols_count == 0:
            break

        total_batches += 1
        total_symbols += summary.symbols_count
        total_fills += summary.fills_count
        total_trade_fills_inserted += summary.inserted_trade_fills_count
        total_completed_trades_inserted += (
            summary.inserted_completed_trades_count
        )
        total_trade_legs_inserted += summary.inserted_trade_legs_count
        total_trade_leg_fills_inserted += (
            summary.inserted_trade_leg_fills_count
        )

        print("[sync_batch]")
        print(f"offset={summary.offset}")
        print(f"symbols_count={summary.symbols_count}")
        print(f"fills_count={summary.fills_count}")
        print(
            "trade_fills_inserted_count="
            f"{summary.inserted_trade_fills_count}"
        )
        print(
            "completed_trades_inserted_count="
            f"{summary.inserted_completed_trades_count}"
        )
        print(
            "trade_legs_inserted_count="
            f"{summary.inserted_trade_legs_count}"
        )
        print(
            "trade_leg_fills_inserted_count="
            f"{summary.inserted_trade_leg_fills_count}"
        )

        offset += args.batch_size
        time.sleep(1)

    print("Review sync-and-analyze smoke test")
    print(f"total_batches={total_batches}")
    print(f"total_symbols={total_symbols}")
    print(f"total_fills={total_fills}")
    print(f"trade_fills_inserted_count={total_trade_fills_inserted}")
    print(
        "completed_trades_inserted_count="
        f"{total_completed_trades_inserted}"
    )
    print(f"trade_legs_inserted_count={total_trade_legs_inserted}")
    print(
        "trade_leg_fills_inserted_count="
        f"{total_trade_leg_fills_inserted}"
    )

    print_database_verification()


if __name__ == "__main__":
    main()
