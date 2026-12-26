import pandas as pd
import pytest

from app.market_time import IST
from app.opening_range import PRESET_NAME
from app.strategy_lab import validate_strategy


def session_payload(day: str = "2026-12-24") -> dict:
    timestamps = pd.date_range(f"{day} 09:15", periods=125, freq="3min", tz=IST)
    candles = [
        {"timestamp": timestamp.isoformat(), "open": 100, "high": 102, "low": 98, "close": 100}
        for timestamp in timestamps
    ]
    return {"candles": candles, "strategy": PRESET_NAME}


@pytest.mark.parametrize("direction", ["LONG", "SHORT"])
def test_opening_range_waits_for_confirmation_and_enters_on_the_next_open(direction):
    payload = session_payload()
    candles = payload["candles"]
    candles[5].update(high=106, low=96, close=102)  # Both wicks breach, but the close is inside the range.
    candles[6].update(open=101, high=105, low=100, close=104)
    candles[7].update(open=104, high=117, low=103, close=116)
    if direction == "SHORT":
        for candle in candles:
            opening, high, low, close = (candle[key] for key in ("open", "high", "low", "close"))
            candle.update(open=200-opening, high=200-low, low=200-high, close=200-close)

    result = validate_strategy(payload)

    assert result["result_unit"] == "index_points"
    assert result["opening_range"]["signal"]["confirmed_at"] == candles[7]["timestamp"]
    assert result["summary"]["total"] == 1
    trade = result["trades"][0]
    assert trade["side"] == direction and trade["reason"] == "TARGET"
    assert pd.Timestamp(trade["entry_time"]) == pd.Timestamp(candles[7]["timestamp"])
    assert trade["net_pnl"] == 11.0


def test_breakout_on_final_close_does_not_create_a_trade():
    payload = session_payload()
    payload["candles"][-1].update(high=111, close=110)

    result = validate_strategy(payload)

    assert result["opening_range"]["signal"] is None
    assert result["trades"] == []


def test_missing_candle_invalidates_single_session_preset():
    payload = session_payload()
    del payload["candles"][3]

    with pytest.raises(ValueError, match="complete regular NSE session"):
        validate_strategy(payload)


def test_multi_session_replay_resets_opening_range_and_exits_before_the_next_session():
    first = session_payload("2026-12-23")["candles"]
    second = session_payload()["candles"]
    first[-2].update(high=105, close=104)
    first[-1].update(open=104, high=106, low=103, close=105)
    for candle in second:
        for field in ("open", "high", "low", "close"):
            candle[field] += 30
    result = validate_strategy({"candles": second + first, "strategy": PRESET_NAME})

    earlier, later = result["opening_range_sessions"]
    assert earlier["session_date"] == "2026-12-23" and earlier["outcome"] == "TIME_EXIT"
    assert earlier["trade_count"] == 1 and earlier["net_points"] == 0
    assert later["session_date"] == "2026-12-24" and later["range_high"] == 132
    assert later["outcome"] == "NO_SIGNAL" and later["trade_count"] == 0
    assert result["summary"]["total"] == 1
    assert result["trades"][0]["exit_candle_closes_at"] == "2026-12-23T15:30:00+05:30"


@pytest.mark.parametrize(("opening_close", "expected_trades"), [(101, 1), (100, 0), (99, 0)])
def test_direction_filter_checks_first_breakout_against_opening_move(opening_close, expected_trades):
    payload = session_payload()
    payload["strategy"] = "nifty_opening_range_directional"
    candles = payload["candles"]
    candles[4]["close"] = opening_close
    candles[5].update(high=105, close=104)
    candles[6].update(low=96, close=97)  # A later aligned breakout cannot replace the first.

    result = validate_strategy(payload)

    assert result["summary"]["total"] == expected_trades


def test_two_close_confirmation_resets_on_direction_changes_and_inside_closes():
    payload = session_payload()
    payload["strategy"] = "nifty_opening_range_two_close"
    candles = payload["candles"]
    candles[5].update(high=106, close=105)
    candles[6].update(low=96, close=97)
    candles[8].update(low=96, close=97)
    candles[9].update(low=96, close=97)
    candles[10].update(open=97, low=85, high=98, close=86)

    result = validate_strategy(payload)

    assert result["opening_range"]["signal"]["confirmed_at"] == candles[10]["timestamp"]
    trade = result["trades"][0]
    assert trade["side"] == "SHORT" and trade["reason"] == "TARGET"
    assert pd.Timestamp(trade["entry_time"]) == pd.Timestamp(candles[10]["timestamp"])


@pytest.mark.parametrize("direction", ["LONG", "SHORT"])
def test_retest_requires_a_later_boundary_touch_after_a_fresh_breakout(direction):
    payload = session_payload()
    payload["strategy"] = "nifty_opening_range_retest"
    candles = payload["candles"]
    candles[5].update(open=101, high=105, low=101, close=104)  # Breakout may touch the boundary, but cannot confirm itself.
    candles[6].update(open=104, high=105, low=103, close=104)
    candles[7].update(open=104, high=105, low=101, close=102)  # Inside close resets the setup.
    candles[8].update(open=102, high=105, low=101, close=104)
    candles[9].update(open=104, high=105, low=102, close=104)
    candles[10].update(open=104, high=117, low=103, close=116)
    if direction == "SHORT":
        for candle in candles:
            opening, high, low, close = (candle[key] for key in ("open", "high", "low", "close"))
            candle.update(open=200-opening, high=200-low, low=200-high, close=200-close)

    result = validate_strategy(payload)

    assert result["opening_range"]["signal"]["confirmed_at"] == candles[10]["timestamp"]
    trade = result["trades"][0]
    assert trade["side"] == direction and trade["reason"] == "TARGET"
    assert pd.Timestamp(trade["entry_time"]) == pd.Timestamp(candles[10]["timestamp"])
