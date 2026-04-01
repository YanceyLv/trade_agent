# strategy/filter.py

def precheck_filter(df, symbol):
    latest = df.iloc[-1]

    ema_gap_ratio = abs(latest["ema_9"] - latest["ema_21"]) / latest["close"]
    rsi = latest["rsi_14"]
    atr_ratio = latest["atr_14"] / latest["close"]

    print(f"\n[{symbol}] DEBUG:")
    print(f"EMA差距: {ema_gap_ratio:.5f}")
    print(f"RSI: {rsi:.2f}")
    print(f"ATR比例: {atr_ratio:.5f}")

    if 45 <= rsi <= 55:
        return {"blocked": True, "reason": "RSI中性"}

    if ema_gap_ratio < 0.001:
        return {"blocked": True, "reason": "趋势弱"}

    if atr_ratio < 0.002:
        return {"blocked": True, "reason": "波动低"}

    return {"blocked": False, "reason": ""}