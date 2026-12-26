import pandas as pd
import pytest

from app.market_time import IST
from app.option_opening_range import LIQUID_BAR_CLOSE, replay


def fixture_archive():
    timestamp = pd.date_range("2026-12-01 09:15", periods=125, freq="3min", tz=IST)
    index = [{"timestamp": t.isoformat(), "open": 100, "high": 102, "low": 98, "close": 100} for t in timestamp]
    index[5].update(high=105, close=104)
    index[6].update(open=104, high=117, low=103, close=116)
    option = [
        {"timestamp": timestamp[6].isoformat(), "open": 20, "close": 99, "volume": 200},
        {"timestamp": timestamp[7].isoformat(), "open": 31, "close": 28, "volume": 200},
    ]
    contract = {"symbol": "NIFTY26DEC100CE", "token": 4321, "expiry": "2026-12-29", "side": "CE", "strike": 100, "lot_size": 65}
    return {
        "source": "fixture", "start": "2026-12-01", "end": "2026-12-01", "comparison_start": "2026-12-11",
        "expiry": "2026-12-29", "sessions": [{
            "session_date": "2026-12-01", "index": index, "contract": contract, "tick_size": 0.05, "option": option,
        }],
    }


def test_option_holdout_enters_on_next_open_and_exits_after_index_trigger():
    result = replay(fixture_archive())
    fill = result["sessions"][0]
    assert fill["entry_at"] == "2026-12-01T09:33:00+05:30"
    assert fill["exit_at"] == "2026-12-01T09:36:00+05:30"
    assert fill["index_exit_reason"] == "TARGET"
    assert (fill["buy_premium"], fill["sell_premium"]) == (20.5, 30.5)
    assert fill["gross_after_slippage_inr"] == 650.0
    assert fill["slippage_inr"] == 65.0
    assert fill["fees_inr"]["stt"] == 3.0
    assert fill["total_fees_inr"] == 51.63
    assert result["summary"]["net_inr"] == 598.37
    assert result["summary"]["index_net_points"] == 11.0
    attribution = result["attribution"]
    assert attribution["pnl_before_slippage_and_fees_inr"] == 715.0
    assert attribution["by_index_exit_reason"]["TARGET"] == {"trades": 1, "net_inr": 598.37}
    assert attribution["by_option_side"]["CE"] == {"trades": 1, "net_inr": 598.37}


def test_missing_exact_fill_is_unavailable_instead_of_using_a_different_quote():
    dataset = fixture_archive()
    dataset["sessions"][0]["option"].pop()
    result = replay(dataset)
    assert result["sessions"][0]["status"] == "DATA_UNAVAILABLE"
    assert result["summary"]["unavailable_sessions"] == 1
    assert result["summary"]["net_inr"] is None
    assert result["summary"]["index_net_points"] == 11.0
    assert result["attribution"]["by_index_exit_reason"] == {}
    assert result["sessions"][0]["fill_issues"] == [{
        "fill": "exit", "candle_start": "2026-12-01T09:36:00+05:30", "required_volume": 65,
        "reason": "MISSING_CANDLE", "reported_volume": None,
    }]


def test_two_close_replay_does_not_substitute_the_archived_baseline_strike():
    dataset = fixture_archive()
    session = dataset["sessions"][0]
    session["index"][6].update(high=127, close=126)
    session["index"][7].update(open=126, high=128, low=100, close=125)

    result = replay(dataset, strategy="nifty_opening_range_two_close",
                    exit_policy=LIQUID_BAR_CLOSE, max_exit_participation=0.25)

    assert result["sessions"][0]["signal"]["reference_price"] == 126
    assert result["sessions"][0]["status"] == "DATA_UNAVAILABLE"
    assert result["sessions"][0]["detail"].startswith("Archived option does not match")
    assert result["summary"]["net_inr"] is None


@pytest.mark.parametrize(("volume", "reason"), [(30, "INSUFFICIENT_VOLUME"), (None, "VOLUME_UNAVAILABLE")])
def test_entry_volume_issues_include_the_observed_quantity(volume, reason):
    dataset = fixture_archive()
    dataset["sessions"][0]["option"][0]["volume"] = volume
    result = replay(dataset)
    assert result["sessions"][0]["fill_issues"] == [{
        "fill": "entry", "candle_start": "2026-12-01T09:33:00+05:30", "required_volume": 65,
        "reason": reason, "reported_volume": volume,
    }]
    assert result["summary"]["net_inr"] is None


def test_queued_exit_waits_for_full_lot_volume_and_uses_that_candles_close():
    dataset = fixture_archive()
    session = dataset["sessions"][0]
    session["option"][1]["volume"] = 0
    session["option"].append({"timestamp": session["index"][8]["timestamp"], "open": 29, "close": 27, "volume": 130})

    result = replay(dataset, exit_policy=LIQUID_BAR_CLOSE)["sessions"][0]

    assert result["exit_trigger"] == "TARGET"
    assert result["exit_requested_at"] == "2026-12-01T09:36:00+05:30"
    assert result["exit_candle_start"] == "2026-12-01T09:39:00+05:30"
    assert result["exit_at"] == "2026-12-01T09:42:00+05:30"
    assert result["exit_candle_volume"] == 130
    assert result["sell_premium"] == 26.5
    assert result["skipped_exit_bars"] == 1


def test_eod_exit_ignores_volume_before_cutoff_and_waits_until_close_of_eligible_bar():
    dataset = fixture_archive()
    session = dataset["sessions"][0]
    session["index"][6].update(high=108, close=106)  # The index target is never hit.
    for candle in session["index"][7:]:
        candle["low"] = 99
    for offset, volume in ((-4, 130), (-3, 0), (-2, 65), (-1, 0)):
        session["option"].append({"timestamp": session["index"][offset]["timestamp"], "close": 29, "volume": volume})

    result = replay(dataset, exit_policy=LIQUID_BAR_CLOSE)["sessions"][0]

    assert result["exit_trigger"] == "EOD_CUTOFF"
    assert result["exit_requested_at"] == "2026-12-01T15:20:00+05:30"
    assert result["exit_candle_start"] == "2026-12-01T15:24:00+05:30"
    assert result["exit_at"] == "2026-12-01T15:27:00+05:30"
    assert result["skipped_exit_bars"] == 1


def test_queued_exit_without_volume_never_carries_to_next_session():
    dataset = fixture_archive()
    session = dataset["sessions"][0]
    session["index"][6].update(high=108, close=106)
    for candle in session["index"][7:]:
        candle["low"] = 99
    session["option"].append({"timestamp": "2026-12-02T09:15:00+05:30", "close": 50, "volume": 390})

    result = replay(dataset, exit_policy=LIQUID_BAR_CLOSE)

    assert result["summary"]["net_inr"] is None
    assert {issue["reason"] for issue in result["sessions"][0]["fill_issues"]} == {"MISSING_CANDLE"}
    assert len(result["sessions"][0]["fill_issues"]) == 3


def test_liquid_exit_policy_does_not_open_at_or_after_cutoff():
    dataset = fixture_archive()
    index = dataset["sessions"][0]["index"]
    for offset in (5, 6):
        index[offset].update(open=100, high=102, low=98, close=100)
    index[-4].update(high=105, close=104)  # The next candle opens at 15:21.

    result = replay(dataset, exit_policy=LIQUID_BAR_CLOSE)

    assert result["sessions"][0]["status"] == "NO_FILL"
    assert result["summary"]["replayed"] == 0


def test_participation_cap_queues_exit_until_the_required_traded_volume():
    dataset = fixture_archive()
    session = dataset["sessions"][0]
    session["option"][1]["volume"] = 195
    session["option"].append({"timestamp": session["index"][8]["timestamp"], "close": 27, "volume": 260})

    result = replay(dataset, exit_policy=LIQUID_BAR_CLOSE, max_exit_participation=0.25)["sessions"][0]

    assert result["required_exit_volume"] == 260
    assert result["skipped_exit_bars"] == 1
    assert result["exit_candle_volume"] == 260
    assert result["exit_at"] == "2026-12-01T09:42:00+05:30"
