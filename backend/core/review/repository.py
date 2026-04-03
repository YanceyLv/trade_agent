import json
import os
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pymysql
from dotenv import load_dotenv

from backend.core.review.models import CompletedTrade, NormalizedFill, TradeLeg


load_dotenv()


class ReviewRepository:
    """Persist and load review data from MySQL."""

    def __init__(self):
        if not self._database or not self._user or not self._password:
            raise RuntimeError(
                "Missing MySQL configuration. Set MYSQL_DATABASE, MYSQL_USER, and MYSQL_PASSWORD."
            )

    @property
    def _host(self) -> str:
        return os.getenv("MYSQL_HOST", "127.0.0.1")

    @property
    def _port(self) -> int:
        return int(os.getenv("MYSQL_PORT", "3306"))

    @property
    def _database(self) -> str | None:
        return os.getenv("MYSQL_DATABASE")

    @property
    def _user(self) -> str | None:
        return os.getenv("MYSQL_USER")

    @property
    def _password(self) -> str | None:
        return os.getenv("MYSQL_PASSWORD")

    def save_trade_fills(self, fills: list[NormalizedFill]) -> int:
        """Insert normalized fills into trade_fills and ignore duplicates."""
        if not fills:
            return 0

        rows = [
            (
                fill.trade_id,
                fill.order_id,
                fill.symbol,
                fill.side,
                fill.position_side,
                fill.price,
                fill.qty,
                fill.signed_qty,
                fill.quote_quantity,
                fill.realized_pnl,
                fill.fee,
                fill.fee_asset,
                fill.time_ms,
                self._to_mysql_datetime(fill.executed_at),
                fill.is_buyer,
                fill.is_maker,
                json.dumps(
                    {
                        "trade_id": fill.trade_id,
                        "order_id": fill.order_id,
                        "symbol": fill.symbol,
                        "side": fill.side,
                        "position_side": fill.position_side,
                        "price": fill.price,
                        "qty": fill.qty,
                        "signed_qty": fill.signed_qty,
                        "quote_quantity": fill.quote_quantity,
                        "realized_pnl": fill.realized_pnl,
                        "fee": fill.fee,
                        "fee_asset": fill.fee_asset,
                        "time_ms": fill.time_ms,
                        "executed_at": fill.executed_at.isoformat(),
                        "is_buyer": fill.is_buyer,
                        "is_maker": fill.is_maker,
                    },
                    ensure_ascii=False,
                ),
            )
            for fill in fills
        ]

        sql = """
        INSERT IGNORE INTO trade_fills (
            trade_id,
            order_id,
            symbol,
            side,
            position_side,
            price,
            qty,
            signed_qty,
            quote_qty,
            realized_pnl,
            fee,
            fee_asset,
            time_ms,
            executed_at,
            is_buyer,
            is_maker,
            raw_json
        )
        VALUES (
            %s, %s, %s, %s, %s, %s, %s, %s,
            %s, %s, %s, %s, %s, %s, %s, %s,
            %s
        )
        """

        connection = self._create_connection()

        try:
            with connection.cursor() as cursor:
                cursor.executemany(sql, rows)
                return int(cursor.rowcount)
        finally:
            connection.close()

    def load_trade_fills(
        self,
        *,
        start_time: datetime,
        end_time: datetime,
        symbol: str | None = None,
    ) -> list[NormalizedFill]:
        """Load normalized fills from trade_fills for a time range."""
        sql = """
        SELECT
            trade_id,
            order_id,
            symbol,
            executed_at,
            side,
            position_side,
            price,
            qty,
            signed_qty,
            quote_qty,
            realized_pnl,
            fee,
            fee_asset,
            time_ms,
            is_buyer,
            is_maker
        FROM trade_fills
        WHERE executed_at >= %s
          AND executed_at < %s
        """
        params: list[object] = [
            self._to_mysql_datetime(start_time),
            self._to_mysql_datetime(end_time),
        ]

        if symbol:
            sql += " AND symbol = %s"
            params.append(symbol)

        sql += " ORDER BY executed_at ASC, time_ms ASC, symbol ASC, trade_id ASC"

        connection = self._create_connection()

        try:
            with connection.cursor() as cursor:
                cursor.execute(sql, tuple(params))
                rows = cursor.fetchall()
        finally:
            connection.close()

        return [self._row_to_normalized_fill(row) for row in rows]

    def save_completed_trades(self, trades: list[CompletedTrade]) -> int:
        """Insert completed trades into completed_trades and ignore duplicates."""
        if not trades:
            return 0

        rows = [
            (
                trade.trade_id,
                trade.symbol,
                trade.position_side,
                self._to_mysql_datetime(trade.open_time),
                self._to_mysql_datetime(trade.close_time),
                trade.duration_seconds,
                trade.closed_qty,
                trade.open_avg_price,
                trade.close_avg_price,
                trade.realized_pnl,
                trade.total_fee,
                trade.net_pnl,
                trade.fills_count,
                len(trade.legs),
            )
            for trade in trades
        ]

        sql = """
        INSERT IGNORE INTO completed_trades (
            completed_trade_id,
            symbol,
            position_side,
            open_time,
            close_time,
            duration_seconds,
            closed_qty,
            open_avg_price,
            close_avg_price,
            realized_pnl,
            total_fee,
            net_pnl,
            fills_count,
            legs_count
        )
        VALUES (
            %s, %s, %s, %s, %s, %s, %s,
            %s, %s, %s, %s, %s, %s, %s
        )
        """

        connection = self._create_connection()

        try:
            with connection.cursor() as cursor:
                cursor.executemany(sql, rows)
                return int(cursor.rowcount)
        finally:
            connection.close()

    def save_trade_legs(self, legs: list[TradeLeg]) -> int:
        """Insert semantic trade legs into trade_legs and ignore duplicates."""
        if not legs:
            return 0

        rows = [
            (
                leg.leg_id,
                leg.completed_trade_id,
                leg.action_type,
                leg.symbol,
                leg.position_side,
                self._to_mysql_datetime(leg.executed_at),
                leg.qty,
                leg.avg_price,
                leg.realized_pnl,
                leg.total_fee,
                leg.sequence,
                leg.fills_count,
            )
            for leg in legs
        ]

        sql = """
        INSERT IGNORE INTO trade_legs (
            trade_leg_id,
            completed_trade_id,
            action_type,
            symbol,
            position_side,
            executed_at,
            qty,
            avg_price,
            realized_pnl,
            total_fee,
            sequence,
            fills_count
        )
        VALUES (
            %s, %s, %s, %s, %s, %s,
            %s, %s, %s, %s, %s, %s
        )
        """

        connection = self._create_connection()

        try:
            with connection.cursor() as cursor:
                cursor.executemany(sql, rows)
                return int(cursor.rowcount)
        finally:
            connection.close()

    def save_trade_leg_fills(self, legs: list[TradeLeg]) -> int:
        """Insert trade leg to fill mapping rows and ignore duplicates."""
        if not legs:
            return 0

        fill_id_map = self._load_fill_id_map_for_legs(legs)
        rows: list[tuple[str, int, int]] = []

        for leg in legs:
            for index, fill in enumerate(leg.fills, start=1):
                fill_id = fill_id_map.get((fill.symbol, fill.trade_id))
                if fill_id is None:
                    continue
                rows.append((leg.leg_id, fill_id, index))

        if not rows:
            return 0

        sql = """
        INSERT IGNORE INTO trade_leg_fills (
            trade_leg_id,
            fill_id,
            fill_sequence
        )
        VALUES (%s, %s, %s)
        """

        connection = self._create_connection()

        try:
            with connection.cursor() as cursor:
                cursor.executemany(sql, rows)
                return int(cursor.rowcount)
        finally:
            connection.close()

    def list_completed_trades(
        self,
        days: int = 7,
        symbol: str | None = None,
        position_side: str | None = None,
    ) -> list[CompletedTrade]:
        """List recent completed trades ordered by close time descending."""
        end_time = datetime.now(timezone.utc)
        start_time = end_time - timedelta(days=days)

        sql = """
        SELECT
            completed_trade_id,
            symbol,
            position_side,
            open_time,
            close_time,
            duration_seconds,
            closed_qty,
            open_avg_price,
            close_avg_price,
            realized_pnl,
            total_fee,
            net_pnl,
            fills_count
        FROM completed_trades
        WHERE close_time >= %s
        """
        params: list[object] = [self._to_mysql_datetime(start_time)]

        if symbol:
            sql += " AND symbol = %s"
            params.append(symbol)

        if position_side:
            sql += " AND position_side = %s"
            params.append(position_side)

        sql += " ORDER BY close_time DESC, id DESC"

        connection = self._create_connection()

        try:
            with connection.cursor() as cursor:
                cursor.execute(sql, tuple(params))
                rows = cursor.fetchall()
        finally:
            connection.close()

        return [self._row_to_completed_trade(row) for row in rows]

    def list_trade_legs(
        self,
        completed_trade_id: int | str,
    ) -> list[TradeLeg]:
        """List trade legs for one completed trade ordered by sequence."""
        resolved_trade_id = self._resolve_completed_trade_id(completed_trade_id)

        if resolved_trade_id is None:
            return []

        connection = self._create_connection()

        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT
                        trade_leg_id,
                        completed_trade_id,
                        symbol,
                        position_side,
                        action_type,
                        executed_at,
                        qty,
                        avg_price,
                        realized_pnl,
                        total_fee,
                        sequence,
                        fills_count
                    FROM trade_legs
                    WHERE completed_trade_id = %s
                    ORDER BY sequence ASC, executed_at ASC, id ASC
                    """,
                    (resolved_trade_id,),
                )
                rows = cursor.fetchall()
        finally:
            connection.close()

        return [self._row_to_trade_leg(row) for row in rows]

    def get_completed_trade_detail(
        self,
        review_trade_id: str,
    ) -> CompletedTrade | None:
        """Load one completed trade, its legs, and all related fills."""
        connection = self._create_connection()

        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT
                        completed_trade_id,
                        symbol,
                        position_side,
                        open_time,
                        close_time,
                        duration_seconds,
                        closed_qty,
                        open_avg_price,
                        close_avg_price,
                        realized_pnl,
                        total_fee,
                        net_pnl,
                        fills_count
                    FROM completed_trades
                    WHERE completed_trade_id = %s
                    LIMIT 1
                    """,
                    (review_trade_id,),
                )
                trade_row = cursor.fetchone()

                if trade_row is None:
                    return None

                cursor.execute(
                    """
                    SELECT
                        trade_leg_id,
                        completed_trade_id,
                        symbol,
                        position_side,
                        action_type,
                        executed_at,
                        qty,
                        avg_price,
                        realized_pnl,
                        total_fee,
                        sequence,
                        fills_count
                    FROM trade_legs
                    WHERE completed_trade_id = %s
                    ORDER BY sequence ASC, executed_at ASC, id ASC
                    """,
                    (review_trade_id,),
                )
                leg_rows = cursor.fetchall()

                cursor.execute(
                    """
                    SELECT
                        tlf.trade_leg_id,
                        tlf.fill_sequence,
                        tf.trade_id,
                        tf.order_id,
                        tf.symbol,
                        tf.executed_at,
                        tf.side,
                        tf.position_side,
                        tf.price,
                        tf.qty,
                        tf.signed_qty,
                        tf.quote_qty,
                        tf.realized_pnl,
                        tf.fee,
                        tf.fee_asset,
                        tf.time_ms,
                        tf.is_buyer,
                        tf.is_maker
                    FROM trade_leg_fills tlf
                    INNER JOIN trade_fills tf
                        ON tf.id = tlf.fill_id
                    INNER JOIN trade_legs tl
                        ON tl.trade_leg_id = tlf.trade_leg_id
                    WHERE tl.completed_trade_id = %s
                    ORDER BY tl.sequence ASC, tlf.fill_sequence ASC, tf.executed_at ASC, tf.id ASC
                    """,
                    (review_trade_id,),
                )
                fill_rows = cursor.fetchall()
        finally:
            connection.close()

        trade = self._row_to_completed_trade(trade_row)
        legs = [self._row_to_trade_leg(row) for row in leg_rows]
        leg_map = {leg.leg_id: leg for leg in legs}
        ordered_fills: list[NormalizedFill] = []

        for row in fill_rows:
            fill = self._row_to_normalized_fill(row)
            leg = leg_map.get(row["trade_leg_id"])
            if leg is not None:
                leg.fills.append(fill)
            ordered_fills.append(fill)

        trade.legs = legs
        trade.fills = ordered_fills
        return trade

    def _load_fill_id_map_for_legs(
        self,
        legs: list[TradeLeg],
    ) -> dict[tuple[str, str], int]:
        fill_keys = {
            (fill.symbol, fill.trade_id)
            for leg in legs
            for fill in leg.fills
        }
        return self._load_fill_id_map(fill_keys)

    def _load_fill_id_map(
        self,
        fill_keys: set[tuple[str, str]],
    ) -> dict[tuple[str, str], int]:
        connection = self._create_connection()
        fill_id_map: dict[tuple[str, str], int] = {}

        try:
            with connection.cursor() as cursor:
                for symbol, trade_id in fill_keys:
                    cursor.execute(
                        """
                        SELECT id
                        FROM trade_fills
                        WHERE symbol = %s
                          AND trade_id = %s
                        """,
                        (symbol, trade_id),
                    )
                    row = cursor.fetchone()
                    if row is not None:
                        fill_id_map[(symbol, trade_id)] = int(row["id"])
        finally:
            connection.close()

        return fill_id_map

    def _resolve_completed_trade_id(
        self,
        completed_trade_id: int | str,
    ) -> str | None:
        if isinstance(completed_trade_id, str) and completed_trade_id:
            return completed_trade_id

        if not isinstance(completed_trade_id, int):
            return None

        connection = self._create_connection()

        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT completed_trade_id
                    FROM completed_trades
                    WHERE id = %s
                    LIMIT 1
                    """,
                    (completed_trade_id,),
                )
                row = cursor.fetchone()
        finally:
            connection.close()

        if row is None:
            return None

        return row["completed_trade_id"]

    def _create_connection(self):
        return pymysql.connect(
            host=self._host,
            port=self._port,
            user=self._user,
            password=self._password,
            database=self._database,
            charset="utf8mb4",
            autocommit=True,
            cursorclass=pymysql.cursors.DictCursor,
        )

    @staticmethod
    def _to_mysql_datetime(value: datetime) -> datetime:
        if value.tzinfo is None:
            return value
        return value.astimezone(timezone.utc).replace(tzinfo=None)

    @staticmethod
    def _to_utc_datetime(value: datetime) -> datetime:
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)

    @staticmethod
    def _to_float(value: Decimal | float | int | None) -> float:
        if value is None:
            return 0.0
        return float(value)

    def _row_to_completed_trade(self, row: dict) -> CompletedTrade:
        return CompletedTrade(
            trade_id=row["completed_trade_id"],
            symbol=row["symbol"],
            position_side=row["position_side"],
            open_time=self._to_utc_datetime(row["open_time"]),
            close_time=self._to_utc_datetime(row["close_time"]),
            duration_seconds=int(row["duration_seconds"]),
            closed_qty=self._to_float(row["closed_qty"]),
            open_avg_price=self._to_float(row["open_avg_price"]),
            close_avg_price=self._to_float(row["close_avg_price"]),
            realized_pnl=self._to_float(row["realized_pnl"]),
            total_fee=self._to_float(row["total_fee"]),
            net_pnl=self._to_float(row["net_pnl"]),
            fills_count=int(row["fills_count"]),
            fills=[],
            legs=[],
        )

    def _row_to_trade_leg(self, row: dict) -> TradeLeg:
        return TradeLeg(
            leg_id=row["trade_leg_id"],
            completed_trade_id=row["completed_trade_id"],
            symbol=row["symbol"],
            position_side=row["position_side"],
            action_type=row["action_type"],
            executed_at=self._to_utc_datetime(row["executed_at"]),
            qty=self._to_float(row["qty"]),
            avg_price=self._to_float(row["avg_price"]),
            realized_pnl=self._to_float(row["realized_pnl"]),
            total_fee=self._to_float(row["total_fee"]),
            sequence=int(row["sequence"]),
            fills_count=int(row["fills_count"]),
            fills=[],
        )

    def _row_to_normalized_fill(self, row: dict) -> NormalizedFill:
        return NormalizedFill(
            trade_id=row["trade_id"],
            order_id=row["order_id"],
            symbol=row["symbol"],
            executed_at=self._to_utc_datetime(row["executed_at"]),
            side=row["side"],
            position_side=row["position_side"],
            price=self._to_float(row["price"]),
            qty=self._to_float(row["qty"]),
            signed_qty=self._to_float(row["signed_qty"]),
            quote_quantity=self._to_float(row["quote_qty"]),
            realized_pnl=self._to_float(row["realized_pnl"]),
            fee=self._to_float(row["fee"]),
            fee_asset=row["fee_asset"],
            time_ms=int(row["time_ms"]),
            is_buyer=row["is_buyer"],
            is_maker=row["is_maker"],
        )
