"""Descriptive intraday regime using only completed index bars. No execution authority."""
import math

import pandas as pd


def describe(frame, confirmed_at):
    stamp = pd.Timestamp(confirmed_at)
    if stamp.tzinfo is None or frame.index.tz is None:
        raise ValueError("Timezone required")
    bars = frame.loc[frame.index + pd.Timedelta(minutes=3) <= stamp].tail(20)
    unknown = {"trend": "UNCERTAIN", "volatility": "UNCERTAIN", "bars": len(bars)}
    if len(bars) < 5 or bars.index[-1] + pd.Timedelta(minutes=3) != stamp:
        return unknown
    if not bars.index.to_series().diff().dropna().eq(pd.Timedelta(minutes=3)).all():
        return unknown
    close = bars.close
    travel = abs(close.iloc[0] - bars.open.iloc[0]) + close.diff().abs().sum()
    if not math.isfinite(travel) or travel <= 0 or bars.low.min() <= 0:
        return unknown
    efficiency = (close.iloc[-1] - bars.open.iloc[0]) / travel
    previous = close.shift(1).fillna(bars.open.iloc[0])
    ranges = bars.high.combine(previous, max) - bars.low.combine(previous, min)
    atr_bps = 10000 * ranges.mean() / close.iloc[-1]
    direction = "BULLISH" if efficiency > 0 else "BEARISH"
    trend = "SIDEWAYS" if abs(efficiency) < 0.25 else (
        "STRONG_" if abs(efficiency) >= 0.65 else "WEAK_") + direction
    return {"trend": trend, "bars": len(bars), "efficiency": round(float(efficiency), 4),
            "atr_bps": round(float(atr_bps), 3),
            "volatility": "HIGH" if atr_bps >= 15 else "LOW" if atr_bps <= 5 else "NORMAL",
            "ema5": round(float(close.ewm(span=5, adjust=False).mean().iloc[-1]), 3),
            "sma5": round(float(close.tail(5).mean()), 3)}
