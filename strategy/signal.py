# strategy/signal.py

from strategy.filter import precheck_filter


def generate_signal(df, symbol, timeframe):
    latest = df.iloc[-1]

    filter_result = precheck_filter(df, symbol)

    if filter_result["blocked"]:
        return {
            "symbol": symbol,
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