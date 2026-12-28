"""Isolated fixtures, no broker session."""
import pandas as pd
import pytest

from app.desk_replay import snapshot
from app.market_time import IST
from app.weekly_v2 import confirmation, session_rows, compare, MINUTE

STAMP = pd.Timestamp("2026-12-28 09:36", tz=IST)


def replay(momentum=True, liquid=True, gap=False):
    frame = snapshot(STAMP)["frame"]
    frame.loc[STAMP] = [24066, 24070, 24035, 24040]
    frame.loc[STAMP + 3*MINUTE] = [24040, 24050, 24025, 24042]
    frame.iloc[6, 0] = 24055
    options = []
    for i in range(-4, 8):
        if gap and i == 2:
            continue
        mid = 69 if i == -4 and momentum else 70
        if i >= 5:
            mid = 48
        options.append(dict(timestamp=STAMP+i*MINUTE, strike=24050, option_type="CE",
                            close=mid, high=mid+1, low=mid-1, open=mid,
                            volume=0 if not liquid and i==3 else 2600))
    return {(d["capital"],d["version"]):d for d in session_rows(
        frame, pd.DataFrame(options), "2026-12-29", 65, STAMP.normalize(), 10)}


def test_reclaim_and_debit_limit():
    results = replay(liquid=False)
    for cap, version in results:
        event = results[cap,version]["events"][0]
        if cap == 10000:
            assert event["status"] == "SCREENED"
            continue
        assert event["reserve"] <= 5000 and event["initial_risk"] <= 5000
        assert event["friction"] > event["fees"] > 0
        if version == "weekly-v2":
            assert event["exit_reason"] == "RANGE_RECLAIM"
            assert pd.Timestamp(event["closed"]) == STAMP + 4*MINUTE
        else:
            assert event["exit_reason"] == "STOP"
            assert pd.Timestamp(event["closed"]) == STAMP + 6*MINUTE


def test_missing_exit_excludes_both_sides():
    results = replay(momentum=False, gap=True)
    assert results[100000,"weekly-v1"]["events"][0]["status"] == "UNRESOLVED"
    assert results[100000,"weekly-v2"]["events"][0]["gates"] == ["premium_momentum"]
    for row in compare(list(results.values())):
        if row["capital"] == 100000 and row["period"] == "all":
            assert row["days"] == 0 and row["excluded"] == ["2026-12-28"]


@pytest.mark.parametrize("side,sign", [("PE",-1), ("CE",1)])
def test_recovering_breakout_bar_rejected(side,sign):
    bars = snapshot(STAMP)["frame"]
    if sign < 0:
        bars = 48000-bars
        bars[["high","low"]] = bars[["low","high"]]
    bars.iloc[-1] = [24000+sign*55,24000+sign*55+5,24000+sign*55-5,24000+sign*52]
    _, failures = confirmation(bars,side)
    assert {"continuation","candle_direction"}.issubset(failures)



def test_cost_gate_is_binding_without_changing_risk():
    from app.weekly_v2 import cost_window
    for lot in (65, 75):
        assert cost_window(lot, 10000, 5)["ticks"] == 0
    assert cost_window(75, 100000, 10)["ticks"] == 0
    assert cost_window(65, 100000, 10)["low"] == 69.85


def test_one_minute_entry_is_not_a_signal_bar_fill():
    result = replay()
    for name in ("weekly-v1", "weekly-v2"):
        trade = result[100000, name]["events"][0]
        assert pd.Timestamp(trade["opened"]) == STAMP + MINUTE
        assert trade["net"] == round((trade["sell"]-trade["buy"])*65-trade["fees"], 2)
        assert trade["buy"] > trade["entry_mid"]


def test_intrabar_ambiguity_and_gap_execution():
    from app.weekly_v2 import exit_trade
    trade = replay()[100000,"weekly-v1"]["events"][0]
    options = pd.DataFrame({"open":[70,40], "high":[130,45],
                            "low":[30,39], "volume":[650,650]},
                           index=[STAMP,STAMP+MINUTE])
    event = exit_trade(trade, options, snapshot(STAMP)["frame"], STAMP, None, 10)
    assert event["exit_reason"] == "STOP"
    assert event["sell"] < 40 and pd.Timestamp(event["closed"]) == STAMP+MINUTE
