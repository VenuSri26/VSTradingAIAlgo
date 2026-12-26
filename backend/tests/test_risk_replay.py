"""Synthetic option candles for execution and signal tests."""
import pytest
from app.risk_replay import plan, signals, simulate, compare_risk, STRATEGIES
from app.option_opening_range import _frame, _fees, _fill_price
from tests.test_research_competition import archive


def trade_data():
    data = archive()
    row = data["sessions"][0]
    for bar in row["option"]:
        bar["volume"] = 260
    signal = dict(signals(_frame(row["index"])))[STRATEGIES[0]]
    return row, data["expiry"], STRATEGIES[0], signal


def test_lots_and_after_cost_threshold():
    assert plan(100, .05, 65, 10000, 2) is None
    p = plan(100, .05, 65, 100000, 2)
    assert p["quantity"] == 65 and 0 < p["planned_risk"] <= 2000
    sell = _fill_price(p["target"], .05, buying=False)
    assert (sell - p["buy"]) * 65 - sum(_fees(p["buy"], sell, 65).values()) >= 2*p["planned_risk"] - .005
    for risk in (0, .9, 2.01, float("nan")):
        with pytest.raises(ValueError):
            plan(100, .05, 65, 100000, risk)


def test_ambiguous_stop_first_and_delayed_loss():
    row, expiry, name, signal = trade_data()
    row["option"][0]["low"] = 1
    row["option"][1].update(low=1, close=1)
    result = simulate(row, expiry, name, signal, 20000, 2)
    assert result["exit_trigger"] == "STOP_LOSS"
    assert result["budget_breach"] and result["realized_r"] < -1
    row["option"][1]["volume"] = 259
    assert simulate(row, expiry, name, signal, 20000, 2)["reason"] == "EXIT_VOLUME_OR_MISSING"
    row["option"][0]["volume"] = 259
    assert simulate(row, expiry, name, signal, 20000, 2)["reason"] == "ENTRY_VOLUME"


def test_no_fallback_or_lookahead():
    row, expiry, name, signal = trade_data()
    before = simulate(row, expiry, name, signal, 20000, 2)
    row["option"][1].update(high=500, close=500)
    after = simulate(row, expiry, name, signal, 20000, 2)
    assert before["quantity"] == after["quantity"] and before["net_inr"] != after["net_inr"]
    assert simulate(row, expiry, "nifty_premium_breakout", signal, 20000, 2)["reason"] == "NO_PREMIUM_HISTORY"
    assert simulate(row, expiry, name, dict(signal, side="SHORT"), 20000, 2)["reason"] == "CONTRACT_MISMATCH"
    row["option"].pop()
    row["option"][0].update(high=21, close=21)
    assert simulate(row, expiry, name, signal, 20000, 2)["reason"] == "PATH_GAP"


def test_new_signals_are_causal():
    row, *_ = trade_data()
    frame = _frame(row["index"])
    frame.loc[frame.index[8:14], ["close", "high"]] = 105
    frame.loc[frame.index[14], ["close", "low"]] = 50
    plans = dict(signals(frame))
    assert plans["nifty_failed_breakout"]["side"] == "SHORT"
    assert plans["nifty_ema_cross"]["side"] == "SHORT"
    frame.loc[frame.index[30]:, "close"] = 101
    assert plans == dict(signals(frame))


def test_rejections_and_unknown_pnl_are_distinct():
    data = archive()
    report = compare_risk([data], 10000)
    assert len(report["leaderboard"]) == 7
    assert report["leaderboard"][0]["covered"]["risk_rejected"] == 1
    assert report["leaderboard"][-1]["period_net"] is None
    assert report["decision"] == "NO_TRADE"
    with pytest.raises(ValueError):
        compare_risk([data, data], 10000)
