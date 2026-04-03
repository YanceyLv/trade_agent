import argparse
import os
import time
from pathlib import Path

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
    )

    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT COUNT(*) FROM trade_fills")
            total_rows = int(cursor.fetchone()[0])

            cursor.execute(
                """
                SELECT symbol, side, position_side, qty, executed_at
                FROM trade_fills
                ORDER BY id DESC
                LIMIT 5
                """
            )
            latest_rows = cursor.fetchall()
    finally:
        connection.close()

    print("Database verification")
    print(f"trade_fills_total_rows={total_rows}")

    if not latest_rows:
        print("trade_fills_latest_rows=empty")
        return

    for index, row in enumerate(latest_rows, start=1):
        symbol, side, position_side, qty, executed_at = row
        print(
            f"[{index}] "
            f"symbol={symbol}, "
            f"side={side}, "
            f"position_side={position_side}, "
            f"qty={qty}, "
            f"executed_at={executed_at}"
        )


def main():
    parser = argparse.ArgumentParser(
        description="Run one full review trade fill sync round."
    )
    parser.add_argument("--batch-size", type=int, default=20)
    args = parser.parse_args()

    service = ReviewSyncService()
    offset = 0
    total_batches = 0
    total_symbols = 0
    total_fills = 0
    total_inserted = 0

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
        total_inserted += summary.inserted_count

        print("Review sync batch completed")
        print(f"offset={summary.offset}")
        print(f"symbols_count={summary.symbols_count}")
        print(f"fills_count={summary.fills_count}")
        print(f"inserted_count={summary.inserted_count}")

        offset += args.batch_size
        time.sleep(1)

    print("Review sync round completed")
    print(f"total_batches={total_batches}")
    print(f"total_symbols={total_symbols}")
    print(f"total_fills={total_fills}")
    print(f"total_inserted={total_inserted}")
    print_database_verification()


if __name__ == "__main__":
    main()
