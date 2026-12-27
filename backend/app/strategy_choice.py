"""First eligible setup per day. Only completed 3-minute Nifty bars."""
import pandas as pd
from app.band_holdout import evidence
from app.market_time import IST
from app.opening_range import BAR_DURATION
from app.research_regime import describe
from app.weekly_filters import new_signals


def candidates(frame, start=None):
    if len(frame) < 6:
        return {}
    start = start or frame.index[0].tz_convert(IST).normalize() + pd.Timedelta(hours=9, minutes=15)
    if not frame.index.tz_convert(IST).equals(pd.date_range(start, periods=len(frame), freq=BAR_DURATION)):
        raise ValueError("Incomplete index history")
    opening = frame.iloc[:5]
    high, low = opening.high.max(), opening.low.min()
    close = frame.close
    sides = (close > high).astype(int) - (close < low).astype(int)
    sides.iloc[:5] = 0
    choices = {}
    for name, mask in (("breakout", sides.ne(0)), ("confirmed", sides.ne(0) & sides.eq(sides.shift()))):
        hits = frame.index[mask]
        if len(hits):
            t = hits[0]
            choices[name] = dict(side="LONG" if sides[t] > 0 else "SHORT", reference_price=float(close[t]),
                                 confirmed_at=(t + BAR_DURATION).isoformat())
    band = dict(new_signals(frame))["nifty_band_reentry"]
    if band and all(evidence(frame, band)["checks"].values()):
        choices["reentry"] = band
    trend = choices.get("confirmed")
    if trend:
        regime = describe(frame, trend["confirmed_at"])
        aligned = "BULLISH" if trend["side"] == "LONG" else "BEARISH"
        if regime["trend"].endswith(aligned) and regime["volatility"] == "NORMAL":
            choices["trend"] = trend
    eligible = [dict(choices[k], strategy=k) for k in ("trend", "reentry") if k in choices]
    if eligible:
        choices["selector"] = min(eligible, key=lambda r: r["confirmed_at"])
    return choices
