"""Synthetic data for time boundaries and cost/volume vetoes."""
import pandas as pd
import pytest

from app.weekly_filters import NEW, new_signals, screen
from app.weekly_replay import weekly_trade


def bars():
    times = pd.date_range("2026-05-18 09:15", periods=40, freq="3min", tz="Asia/Kolkata")
    return pd.DataFrame(dict(low=68., high=72., open=70., close=70., volume=1300), index=times)


def test_cost_and_volume_use_only_prior_activity():
    option = bars()
    t = option.index[12]
    def check(price):
        return screen(option, t, price, .05, 65)
    before = check(70)
    assert before["cost_pct"] < 3 and "status" not in before
    assert check(6)["reason"] == "COST"
    option.loc[t:, "volume"] = 0
    assert check(70) == before
    option.loc[option.index[9], "volume"] = 1299
    assert check(70)["reason"] == "VOLUME"
    assert check(6)["reason"] == "COST_AND_VOLUME"
    assert screen(option.drop(option.index[10]), t, 70, .05, 65)["status"] == "DATA_UNAVAILABLE"


def test_first_signal_is_unchanged_by_future_candles():
    frame = bars()
    frame.loc[frame.index[21], ["high", "close"]] = 80
    frame.loc[frame.index[22], ["low", "close"]] = 69
    frame.loc[frame.index[23], ["high", "close"]] = 78
    entries = dict(new_signals(frame))
    assert [entries[name]["side"] for name in NEW] == ["LONG", "LONG", "SHORT"]
    frame.loc[frame.index[24]:, ["high", "close"]] = 100
    assert dict(new_signals(frame)) == entries
    assert all(s is None for _, s in new_signals(bars()))


@pytest.mark.parametrize("price,capital,expected", [(6., 10000, "FILTERED"), (70., 100000, "REPLAYED")])
def test_filter_and_full_debit_cap(price, capital, expected):
    option = bars()
    option[["open", "low", "close", "high"]] = price
    option.loc[option.index[12], "low"] = price / 2
    signal = dict(confirmed_at=option.index[12].isoformat(), side="LONG", reference_price=23500)
    row = weekly_trade({("CE", 23500): option}, "2026-05-19", NEW[0], signal, capital, 5, filtered=True)
    assert row["status"] == expected
    if expected == "REPLAYED":
        assert row["debit_reserve"] <= capital * .05
    else:
        assert "net_inr" not in row


def test_pair_excludes_unknown_control_without_dropping_unrelated_dates():
    from app.risk_replay import leaderboard
    day = "2026-01-08"
    def rows(status):
        return [dict(session_date=day, status=status)]
    results = {"nifty_opening_range": rows("NO_SIGNAL"),
               "nifty_channel": rows("DATA_UNAVAILABLE"),
               "nifty_channel_filtered": rows("FILTERED")}
    board = leaderboard(results, {day}, 10000, 5)["leaderboard"]
    assert board[0]["paired"]["sessions"] == 1
    assert board[2]["control"] == "nifty_channel"
    assert board[2]["paired"]["sessions"] == board[2]["baseline"]["sessions"] == 0
    assert board[2]["covered"]["filtered"] == 1
