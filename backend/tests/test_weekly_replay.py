"""Synthetic fixtures only. The Parquet dependency is optional."""
import pandas as pd
import pytest
from app.weekly_replay import candles, weekly_trade, plan, STRATEGIES

TIMES = pd.date_range("2026-05-18 09:30", freq="min", periods=9, tz="Asia/Kolkata")


def fixture():
    return pd.DataFrame(dict(timestamp=TIMES, symbol="NIFTY", expiry="2026-05-19",
                             option_type="CE", strike=23500, open=20., high=22.,
                             low=19., close=21., volume=650))


def test_complete_minutes_and_lot_units():
    raw = fixture()
    assert len(candles(raw.iloc[1:], "2026-05-19")) == 2
    with pytest.raises(ValueError):
        candles(pd.concat([raw, raw]), "2026-05-19")
    raw.loc[0, "volume"] = 5
    with pytest.raises(ValueError):
        candles(raw, "2026-05-19")


def test_weekly_cap_does_not_change_regular_cap():
    assert plan(21, .05, 65, 10000, 5, weekly=True)["planned_risk"] <= 500
    with pytest.raises(ValueError):
        plan(21, .05, 65, 10000, 5)
    with pytest.raises(ValueError):
        plan(21, .05, 65, 10000, 5.01, weekly=True)


def test_strike_chosen_before_open_and_never_replaced():
    bars = candles(fixture(), "2026-05-19")
    bars.loc[TIMES[3], "low"] = 10
    atm = bars.copy()
    atm.loc[TIMES[0], "close"] = 110
    chain = {("CE", 23500): atm, ("CE", 23550): bars}
    signal = dict(confirmed_at=TIMES[3].isoformat(), side="LONG", reference_price=23500)
    def trade():
        return weekly_trade(chain, "2026-05-19", STRATEGIES[0], signal, 10000, 5, debit_cap=False)
    result = trade()
    assert result["strike"] == 23550 and result["quantity"] == 65
    assert result["exit_trigger"] == "STOP_LOSS"
    bars.loc[TIMES[3], "open"] = 120
    assert trade()["status"] == "RISK_REJECTED" and trade()["strike"] == 23550
    chain[("CE", 23550)] = bars.drop(TIMES[3])
    assert trade()["reason"] == "ENTRY_BAR_MISSING"


@pytest.mark.parametrize("capital", [10000, 100000])
def test_debit_cap_includes_fees(capital):
    for raw in [1, 3, 5, 6, 7, 15, 35, 76, 120]:
        order = plan(raw, .05, 65, capital, 5, weekly=True, debit_cap=True)
        if order:
            assert order["buy"] * order["quantity"] < order["debit_reserve"] <= capital * .05
            assert order["planned_risk"] <= order["debit_reserve"]
    assert not plan(capital * .05 / 65, .05, 65, capital, 5, weekly=True, debit_cap=True)
