"""Fixed research hypotheses. No broker dependencies or parameter search."""
import pandas as pd

from app.market_time import IST
from app.opening_range import BAR_DURATION
from app.option_opening_range import _fees, _fill_price

NEW = ("nifty_channel", "nifty_pullback", "nifty_band_reentry")
POLICY = dict(max_cost_pct=3, prior_bars=3, minimum_volume_multiple=20)


def new_signals(frame, *, recurring=False):
    close = frame.close
    fast = close.ewm(span=8, adjust=False, min_periods=8).mean()
    slow = close.ewm(span=21, adjust=False, min_periods=21).mean()
    mean = close.rolling(20).mean()
    width = 2 * close.rolling(20).std(ddof=0)
    lower, upper = mean - width, mean + width
    inside = close.between(lower, upper)
    rules = (
        (close > frame.high.shift().rolling(10).max(),
         close < frame.low.shift().rolling(10).min()),
        ((fast > slow) & (slow > slow.shift()) & (close.shift() <= fast.shift()) & (close > fast),
         (fast < slow) & (slow < slow.shift()) & (close.shift() >= fast.shift()) & (close < fast)),
        ((close.shift() < lower.shift()) & inside, (close.shift() > upper.shift()) & inside),
    )
    for name, (up, down) in zip(NEW, rules):
        if recurring:
            up = up & ~up.shift(fill_value=False)
            down = down & ~down.shift(fill_value=False)
        hits = frame.index[up | down]
        if not len(hits):
            yield name, None
            continue
        for stamp in (hits if recurring else hits[:1]):
            yield name, dict(side="LONG" if up.at[stamp] else "SHORT",
                             reference_price=float(close.at[stamp]),
                             confirmed_at=(stamp + BAR_DURATION).tz_convert(IST).isoformat())


def screen(option, entry, raw, tick, qty):
    """Flat-price round trip at entry. Liquidity uses only bars closed before entry."""
    buy = _fill_price(raw, tick, buying=True)
    sell = _fill_price(raw, tick, buying=False)
    cost = round((buy - sell) * qty + sum(_fees(buy, sell, qty).values()), 2)
    cost_pct = cost * 100 / (raw * qty)
    stamps = pd.date_range(end=entry - BAR_DURATION, periods=POLICY["prior_bars"], freq=BAR_DURATION)
    history = option.reindex(stamps)
    evidence = dict(estimated_cost=cost, cost_pct=round(cost_pct, 4))
    if history.volume.isna().any():
        return dict(evidence, status="DATA_UNAVAILABLE", reason="FILTER_HISTORY_MISSING")
    minimum = int(history.volume.min())
    evidence["prior_min_units"] = minimum
    expensive = cost_pct > POLICY["max_cost_pct"]
    thin = minimum < POLICY["minimum_volume_multiple"] * qty
    if expensive or thin:
        return dict(evidence, status="FILTERED",
                    reason="COST_AND_VOLUME" if expensive and thin else "COST" if expensive else "VOLUME")
    return evidence
