"""Synthetic filter and historical sizing checks."""
import pandas as pd
import pytest

from app.band_holdout import LOT, evidence, wilder_rsi
from app.weekly_replay import candles, weekly_trade


def test_wilder_seed_and_smoothing():
    assert wilder_rsi(pd.Series(range(15))) == 100
    assert wilder_rsi(pd.Series(range(15, 0, -1))) == 0
    assert wilder_rsi(pd.Series([10] * 15)) == 50
    assert wilder_rsi(pd.Series([*range(15), 13])) == pytest.approx(100 * 13 / 14)


@pytest.mark.parametrize("side,sign", [("LONG", -1), ("SHORT", 1)])
def test_reversal_rsi_uses_only_closed_candles(side, sign):
    times = pd.date_range("2025-09-01 09:15", periods=40, freq="3min", tz="Asia/Kolkata")
    close = pd.Series([25000 + sign * i for i in range(40)], index=times)
    close.iloc[20] = close.iloc[19] - sign * 3
    frame = pd.DataFrame(dict(open=close, close=close, low=close-10, high=close+10))
    signal = dict(confirmed_at=times[21], side=side)
    before = evidence(frame, signal)
    assert before["checks"] == dict(rsi=True, trend=False, volatility=True)
    frame.iloc[21:] = 50000
    assert evidence(frame, signal) == before
    frame["high"] += 100
    assert not evidence(frame, signal)["checks"]["volatility"]


def test_2025_lot_applies_to_volume_and_debit():
    times = pd.date_range("2025-09-01 09:15", periods=18, freq="min", tz="Asia/Kolkata")
    raw = pd.DataFrame(dict(timestamp=times, symbol="NIFTY", expiry="2025-09-02", strike=23500,
                            option_type="CE", open=60., close=60., high=62., low=59., volume=750))
    raw.loc[12, "low"] = 30
    with pytest.raises(ValueError):
        candles(raw, "2025-09-02")
    chain = {("CE", 23500): candles(raw, "2025-09-02", lot=LOT)}
    signal = dict(confirmed_at=times[12], side="LONG", reference_price=23500)
    row = weekly_trade(chain, "2025-09-02", "nifty_band_reentry", signal, 100000, 5,
                       filtered=True, lot=LOT)
    assert row["status"] == "REPLAYED" and row["quantity"] == 75
    assert row["debit_reserve"] <= 5000


def test_shared_dates_without_opening_range():
    from app.risk_replay import leaderboard
    day = "2025-09-01"
    book = {"base": [dict(session_date=day, status="DATA_UNAVAILABLE")],
            "combined": [dict(session_date=day, status="FILTERED")]}
    result = leaderboard(book, {day}, 10000, 5, shared_control="base")
    assert result["excluded"] == [day]
    assert result["leaderboard"][1]["paired"]["sessions"] == 0
