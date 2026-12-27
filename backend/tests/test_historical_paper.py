from datetime import datetime, timezone

import pandas as pd
import pytest

from app import historical_paper as replay, store
from app.config import settings
from app.paper_clock import at, now


def test_historical_time_restored():
    stamp = datetime(2026, 4, 1, 9, 30, tzinfo=replay.IST)
    with at(stamp):
        assert now(timezone.utc).hour == 4
        with pytest.raises(ValueError):
            with at(datetime(2026, 4, 2)):
                pytest.fail()
        assert now(replay.IST) == stamp
    assert abs((now(timezone.utc) - datetime.now(timezone.utc)).total_seconds()) < 2


def test_reject_live_worker(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "live_orders_enabled", True)
    with pytest.raises(RuntimeError):
        replay.run(tmp_path)


@pytest.mark.parametrize("last,clock,expected", [
    (20, "09:33", "CLOSED_SL"), (70, "09:33", "CLOSED_TARGET_2"),
    (30, "15:18", "CLOSED_EOD"), (30, "09:33", "UNRESOLVED_EXIT"),
])
def test_paper_session(monkeypatch, tmp_path, last, clock, expected):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(store, "DB_PATH", str(tmp_path / "test.db"))
    monkeypatch.setattr(settings, "paper_capital", 100000)
    monkeypatch.setattr(settings, "trading_mode", "mock")
    monkeypatch.setattr(settings, "live_orders_enabled", False)
    day = pd.Timestamp("2026-04-01", tz=replay.IST)
    entry = day.replace(hour=9, minute=30)
    signal = dict(side="LONG", reference_price=23000, confirmed_at=entry.isoformat())
    monkeypatch.setattr(replay, "opening_range_signal", lambda _: (None, dict(signal=signal)))
    bars = pd.DataFrame(dict(volume=[260, 260, 260], open=[30, 30, 30], close=[30, 30, last]),
                        index=[entry - replay.BAR_DURATION, entry, pd.Timestamp("2026-04-01 " + clock, tz=replay.IST)])
    with store.historical_connection(), replay.weekly_paper_fees():
        assert replay.session(range(125), {("CE", 23000): bars}, "2026-04-07", day) == expected
        row, = replay.journal_rows("2026-04-01")
        assert row["monitor_events"] == 2
        assert row["entry_price"] == 30.5
        if expected == "UNRESOLVED_EXIT":
            assert row["status"] == "OPEN"
        else:
            assert row["status"] == expected and row["remaining_quantity"] == 0
            assert row["net_pnl"] == round(row["gross_pnl"] - row["estimated_costs"], 2)
            assert row["cost_breakdown"]["brokerage"] == 40
            assert row["cost_model_version"] == "WEEKLY_ORB_V1"
            assert row["close_price"] == last - .5
