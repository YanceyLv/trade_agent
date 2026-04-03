from backend.config import RESONANCE_TIMEFRAMES
from backend.core.data.market import fetch_ohlcv
from backend.core.strategy.base import BaseStrategy
from backend.core.strategy.filter import precheck_filter
from backend.core.strategy.indicators import add_indicators


def get_resonance_timeframes(base_timeframe, resonance_timeframes=None):
    configured_timeframes = resonance_timeframes or RESONANCE_TIMEFRAMES
    return list(dict.fromkeys([base_timeframe, *configured_timeframes]))


def generate_signal(df, symbol, timeframe):
    latest = df.iloc[-1]

    filter_result = precheck_filter(df, symbol)

    if filter_result["blocked"]:
        return {
            "symbol": symbol,
            "timeframe": timeframe,
            "timestamp": str(latest["timestamp"]),
            "close": float(latest["close"]),
            "signal": "观望",
            "reason": filter_result["reason"],
        }

    if latest["ema_9"] > latest["ema_21"] and latest["rsi_14"] > 55:
        signal = "偏多"
        reason = "EMA多头 + RSI强"
    elif latest["ema_9"] < latest["ema_21"] and latest["rsi_14"] < 45:
        signal = "偏空"
        reason = "EMA空头 + RSI弱"
    else:
        signal = "观望"
        reason = "无共振"

    return {
        "symbol": symbol,
        "timeframe": timeframe,
        "timestamp": str(latest["timestamp"]),
        "close": float(latest["close"]),
        "signal": signal,
        "reason": reason,
    }


def combine_resonance_signals(symbol, signal_results):
    timeframes = [result["timeframe"] for result in signal_results]
    timeframe_label = "+".join(timeframes)
    timeframe_reason = "/".join(timeframes)
    signal_map = {
        result["timeframe"]: result
        for result in signal_results
    }

    signals = [result["signal"] for result in signal_results]

    if signals and all(signal == "偏多" for signal in signals):
        final_signal = "偏多"
        reason = f"{timeframe_reason} 多周期共振"
    elif signals and all(signal == "偏空" for signal in signals):
        final_signal = "偏空"
        reason = f"{timeframe_reason} 多周期共振"
    else:
        final_signal = "观望"
        reason = "多周期未共振"

    latest_result = signal_results[0]

    return {
        "symbol": symbol,
        "timeframe": timeframe_label,
        "timestamp": latest_result.get("timestamp"),
        "close": latest_result.get("close"),
        "signal": final_signal,
        "reason": reason,
        "signals": signal_map,
    }


class EmaRsiAtrStrategy(BaseStrategy):
    name = "ema_rsi_atr"
    display_name = "EMA + RSI + ATR"
    description = "Trend, strength, and volatility resonance across multiple timeframes."

    def run(self, exchange, symbol, timeframe, limit, options=None):
        strategy_options = options or {}
        resonance_timeframes = strategy_options.get("resonance_timeframes")
        timeframe_signals = []

        for current_timeframe in get_resonance_timeframes(
            timeframe,
            resonance_timeframes=resonance_timeframes,
        ):
            df = fetch_ohlcv(exchange, symbol, current_timeframe, limit)
            df = add_indicators(df)
            timeframe_signals.append(
                generate_signal(df, symbol, current_timeframe)
            )

        return combine_resonance_signals(symbol, timeframe_signals)
