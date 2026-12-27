from datetime import datetime, timezone

import pandas as pd
import pytest

from app.desktop_analysis import analyze, observe, phase
from app.market_time import IST
from app.strategy_choice import candidates


@pytest.mark.parametrize("day,hour,minute,expected", [
    (28,8,29,"OFF"), (28,8,30,"PRE_MARKET"), (28,9,15,"MARKET"),
    (28,15,30,"POST_MARKET"), (28,15,59,"POST_MARKET"), (28,16,0,"OFF"),
    (25,10,0,"OFF"), (27,10,0,"OFF"),
])
def test_window(day, hour, minute, expected):
    now = datetime(2026,12,day,hour,minute,tzinfo=IST).astimezone(timezone.utc)
    assert phase(now) == expected
    if expected == "OFF":
        assert not analyze(None,now)["orders"]


def bars():
    prices = [100,101,102,103,104,106,108,109,110]
    return pd.DataFrame(dict(open=prices, high=prices, low=prices, close=prices),
                        index=pd.date_range("2026-12-28 09:15", periods=9, freq="3min", tz=IST))


def test_first_confirmation_is_causal():
    frame = bars()
    assert "confirmed" not in candidates(frame.iloc[:6])
    assert candidates(frame.iloc[:7])["confirmed"] == candidates(frame)["confirmed"]
    with pytest.raises(ValueError):
        candidates(frame.drop(frame.index[1]))


def test_depth_and_cap():
    now = datetime(2026,12,28,10,tzinfo=IST)
    signal = dict(side="LONG",reference_price=24000)
    leg = dict(strike=24000,lot_size=65,tick_size=.05,bid=64.95,ask=65,quote_timestamp=now.isoformat())
    chain = dict(expiry="2026-12-29",chain=dict(CE=[leg]))
    assert observe(signal,chain,now,10,100000)["debit"] <= 5000
    assert "debit" not in observe(signal,chain,now,10,10000)
    leg["bid"] = 66
    assert "debit" not in observe(signal,chain,now,10,100000)
    leg.update(bid=64,quote_timestamp=now.replace(minute=1).isoformat())
    assert "debit" not in observe(signal,chain,now,10,100000)


def test_live_read_only():
    class Feed:
        def status(self):
            return dict(connected=True, fresh=True, reason=None, oldest_quote="test")

        def get_spot(self):
            return 110

        def get_vix(self):
            return 15

        def get_ohlc(self, timeframe, lookback):
            return bars()

    result = analyze(Feed(),datetime(2026,12,28,9,37,tzinfo=IST))
    assert result["bar"].startswith("2026-12-28T09:36")
    assert result["regime"]["trend"] == "STRONG_BULLISH"
    assert result["orders"] is False
