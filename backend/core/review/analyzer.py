from collections import defaultdict

from backend.core.review.models import CompletedTrade, NormalizedFill, TradeLeg


class ReviewAnalyzer:
    """Build completed trades and semantic trade legs from normalized fills."""

    POSITION_EPSILON = 1e-9
    ORDERLESS_EVENT_WINDOW_MS = 1000

    def build_completed_trades(
        self,
        fills: list[NormalizedFill],
    ) -> list[CompletedTrade]:
        """Reconstruct completed round-trip trades from normalized fills."""
        completed_trades, _ = self.build_completed_trades_with_legs(fills)
        return completed_trades

    def build_completed_trades_with_legs(
        self,
        fills: list[NormalizedFill],
    ) -> tuple[list[CompletedTrade], list[TradeLeg]]:
        """Reconstruct completed trades and the ordered legs inside each trade."""
        grouped_fills: dict[tuple[str, str], list[NormalizedFill]] = defaultdict(list)

        for fill in fills:
            grouped_fills[(fill.symbol, fill.position_side)].append(fill)

        completed_trades: list[CompletedTrade] = []
        trade_legs: list[TradeLeg] = []

        for (symbol, position_side), group_fills in grouped_fills.items():
            ordered_fills = sorted(
                group_fills,
                key=lambda item: (item.executed_at, item.time_ms, item.trade_id),
            )
            group_trades, group_legs = self._build_group_completed_trades(
                symbol=symbol,
                position_side=position_side,
                fills=ordered_fills,
            )
            completed_trades.extend(group_trades)
            trade_legs.extend(group_legs)

        completed_trades.sort(
            key=lambda item: (item.open_time, item.close_time, item.trade_id),
        )
        trade_legs.sort(
            key=lambda item: (item.executed_at, item.sequence, item.leg_id),
        )
        return completed_trades, trade_legs

    def _build_group_completed_trades(
        self,
        *,
        symbol: str,
        position_side: str,
        fills: list[NormalizedFill],
    ) -> tuple[list[CompletedTrade], list[TradeLeg]]:
        completed_trades: list[CompletedTrade] = []
        trade_legs: list[TradeLeg] = []
        current_cycle: list[NormalizedFill] = []
        net_position = 0.0

        for fill in fills:
            next_position = net_position + fill.signed_qty

            if self._is_zero(net_position):
                current_cycle = [fill]
                net_position = next_position

                if self._is_zero(net_position):
                    current_cycle = []
                continue

            crossed_zero = (
                (net_position > 0 and next_position < 0)
                or (net_position < 0 and next_position > 0)
            )

            current_cycle.append(fill)

            if crossed_zero:
                # First-stage analyzer only emits exact round trips.
                # If one fill over-closes and flips the position, skip this cycle.
                current_cycle = []
                net_position = 0.0
                continue

            net_position = next_position

            if self._is_zero(net_position):
                trade = self._to_completed_trade(
                    symbol=symbol,
                    position_side=position_side,
                    fills=current_cycle,
                )
                legs = self._build_trade_legs(
                    completed_trade_id=trade.trade_id,
                    symbol=symbol,
                    position_side=position_side,
                    fills=current_cycle,
                )
                trade.legs = list(legs)
                completed_trades.append(trade)
                trade_legs.extend(legs)
                current_cycle = []
                net_position = 0.0

        return completed_trades, trade_legs

    def _to_completed_trade(
        self,
        *,
        symbol: str,
        position_side: str,
        fills: list[NormalizedFill],
    ) -> CompletedTrade:
        open_qty_total = 0.0
        open_notional_total = 0.0
        close_qty_total = 0.0
        close_notional_total = 0.0
        realized_pnl_total = 0.0
        fee_total = 0.0
        net_position = 0.0

        for fill in fills:
            fill_qty = abs(fill.signed_qty)
            same_direction = (
                self._is_zero(net_position)
                or (net_position > 0 and fill.signed_qty > 0)
                or (net_position < 0 and fill.signed_qty < 0)
            )

            if same_direction:
                opening_qty = fill_qty
                closing_qty = 0.0
            else:
                closing_qty = min(abs(net_position), fill_qty)
                opening_qty = max(0.0, fill_qty - abs(net_position))

            if opening_qty > 0:
                open_qty_total += opening_qty
                open_notional_total += opening_qty * fill.price

            if closing_qty > 0:
                close_qty_total += closing_qty
                close_notional_total += closing_qty * fill.price

            realized_pnl_total += fill.realized_pnl
            fee_total += fill.fee
            net_position += fill.signed_qty

        open_avg_price = (
            open_notional_total / open_qty_total
            if open_qty_total > 0
            else 0.0
        )
        close_avg_price = (
            close_notional_total / close_qty_total
            if close_qty_total > 0
            else 0.0
        )

        open_time = fills[0].executed_at
        close_time = fills[-1].executed_at
        duration_seconds = max(0, int((close_time - open_time).total_seconds()))
        closed_qty = close_qty_total if close_qty_total > 0 else open_qty_total
        trade_id = f"{symbol}:{position_side}:{fills[0].trade_id}:{fills[-1].trade_id}"

        return CompletedTrade(
            trade_id=trade_id,
            symbol=symbol,
            position_side=position_side,
            open_time=open_time,
            close_time=close_time,
            duration_seconds=duration_seconds,
            closed_qty=closed_qty,
            open_avg_price=open_avg_price,
            close_avg_price=close_avg_price,
            realized_pnl=realized_pnl_total,
            total_fee=fee_total,
            net_pnl=realized_pnl_total - fee_total,
            fills_count=len(fills),
            fills=list(fills),
            legs=[],
        )

    def _build_trade_legs(
        self,
        *,
        completed_trade_id: str,
        symbol: str,
        position_side: str,
        fills: list[NormalizedFill],
    ) -> list[TradeLeg]:
        legs: list[TradeLeg] = []
        net_position = 0.0
        order_events = self._build_order_events(fills)

        for sequence, event in enumerate(order_events, start=1):
            action_type = self._determine_action_type(
                net_position=net_position,
                signed_qty=event["signed_qty"],
            )
            leg_id = f"{completed_trade_id}:L{sequence}"
            legs.append(
                TradeLeg(
                    leg_id=leg_id,
                    completed_trade_id=completed_trade_id,
                    symbol=symbol,
                    position_side=position_side,
                    action_type=action_type,
                    executed_at=event["executed_at"],
                    qty=event["qty"],
                    avg_price=event["avg_price"],
                    realized_pnl=event["realized_pnl"],
                    total_fee=event["total_fee"],
                    sequence=sequence,
                    fills_count=len(event["fills"]),
                    fills=list(event["fills"]),
                )
            )
            net_position += event["signed_qty"]

        return legs

    def _build_order_events(
        self,
        fills: list[NormalizedFill],
    ) -> list[dict]:
        events: list[dict] = []

        for fill in fills:
            if events and self._should_merge_fill_into_event(events[-1], fill):
                self._append_fill_to_event(events[-1], fill)
            else:
                events.append(
                    {
                        "order_id": fill.order_id,
                        "executed_at": fill.executed_at,
                        "last_time_ms": fill.time_ms,
                        "signed_qty": fill.signed_qty,
                        "qty": abs(fill.signed_qty),
                        "notional": fill.price * abs(fill.signed_qty),
                        "avg_price": fill.price,
                        "realized_pnl": fill.realized_pnl,
                        "total_fee": fill.fee,
                        "fills": [fill],
                    }
                )

        for event in events:
            qty = event["qty"]
            event["avg_price"] = event["notional"] / qty if qty > 0 else 0.0

        return events

    def _should_merge_fill_into_event(
        self,
        event: dict,
        fill: NormalizedFill,
    ) -> bool:
        event_order_id = event["order_id"]
        fill_order_id = fill.order_id

        if event_order_id and fill_order_id:
            return event_order_id == fill_order_id

        if event_order_id or fill_order_id:
            return False

        same_direction = (
            (event["signed_qty"] > 0 and fill.signed_qty > 0)
            or (event["signed_qty"] < 0 and fill.signed_qty < 0)
        )
        close_in_time = (
            fill.time_ms - event["last_time_ms"] <= self.ORDERLESS_EVENT_WINDOW_MS
        )
        return same_direction and close_in_time

    def _append_fill_to_event(
        self,
        event: dict,
        fill: NormalizedFill,
    ) -> None:
        fill_qty = abs(fill.signed_qty)
        event["last_time_ms"] = fill.time_ms
        event["signed_qty"] += fill.signed_qty
        event["qty"] += fill_qty
        event["notional"] += fill.price * fill_qty
        event["realized_pnl"] += fill.realized_pnl
        event["total_fee"] += fill.fee
        event["fills"].append(fill)

    def _determine_action_type(
        self,
        *,
        net_position: float,
        signed_qty: float,
    ) -> str:
        next_position = net_position + signed_qty

        if self._is_zero(net_position):
            return "OPEN"

        same_direction = (
            (net_position > 0 and signed_qty > 0)
            or (net_position < 0 and signed_qty < 0)
        )
        if same_direction:
            return "ADD"

        if self._is_zero(next_position):
            return "CLOSE"

        return "REDUCE"

    def _is_zero(self, value: float) -> bool:
        return abs(value) <= self.POSITION_EPSILON
