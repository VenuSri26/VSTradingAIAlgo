"""Shared weekly-v2 trend gates for historical and forward research."""
from app.opening_range import BAR_DURATION
from app.research_regime import describe


def confirmation(history, side):
    """Only completed Nifty bars up to the signal. Symmetric CE and PE gates."""
    sign = 1 if side == "CE" else -1
    opening = history.iloc[:5]
    edge = float(opening.high.max() if sign == 1 else opening.low.min())
    last = history.iloc[-1]
    regime = describe(history, history.index[-1] + BAR_DURATION)
    quality = sign * regime["efficiency"] / .65
    atr = regime["atr_bps"] * last.close / 10000
    tests = {
        "continuation": sign * (last.close - history.close.iloc[-2]) > 0,
        "candle_direction": sign * (last.close - last.open) > 0,
        "buffer": sign * (last.close - edge) >= .25 * atr,
        "quality": quality >= .60,
    }
    return edge, [key for key, passed in tests.items() if not passed]
