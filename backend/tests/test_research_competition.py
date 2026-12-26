"""Synthetic fixtures for archival and point-in-time invariants."""
import json
import sqlite3

import pytest

from app.competition import compare, metrics
from app.research_archive import chain_at, ingest
from app.research_models import examples
from tests.test_option_opening_range import fixture_archive


def archive():
    data = fixture_archive()
    for bar in data["sessions"][0]["option"]:
        bar.update(high=max(bar["open"], bar["close"]), low=min(bar["open"], bar["close"]))
    return data


def test_incremental_archive_detects_conflicts_and_excludes_partial_bars(tmp_path):
    data = archive()
    file = tmp_path / "test.json"
    file.write_text(json.dumps(data))
    with sqlite3.connect(":memory:") as db:
        assert ingest(db, file)[1]["inserted"] == 127
        assert ingest(db, file)[1]["inserted"] == 0
        assert not chain_at(db, "2026-12-01T09:35:59+05:30")
        assert chain_at(db, "2026-12-01T09:36:00+05:30")[0][-2] == 99
        data["sessions"][0]["option"][0]["volume"] = 800
        file.write_text(json.dumps(data))
        with pytest.raises(ValueError, match="Conflicting"):
            ingest(db, file)


def test_common_dates_exclude_unresolved_fills():
    data = archive()
    result = compare([data])
    assert result["excluded"] == ["2026-12-01"]
    assert all(row["common"]["sessions"] == 0 for row in result["leaderboard"])
    assert result["leaderboard"][0]["period_net"] is None
    assert result["decision"] == "NO_TRADE"
    with pytest.raises(ValueError, match="Overlapping"):
        compare([data, data])


def test_changing_future_low_changes_label_only():
    data = archive()
    before = list(examples(data))[0]
    data["sessions"][0]["index"][6]["low"] = 97
    after = list(examples(data))[0]
    assert before[:2] == after[:2]
    assert before[-1] == 1 and after[-1] == 0


def test_drawdown_stress_and_costs():
    rows = [dict(status="REPLAYED", session_date="2026-12-01", side="CE", exit_trigger="TARGET",
                 net_inr=pnl, slippage_inr=1, total_fees_inr=2) for pnl in (20, -10, -5)]
    result = metrics(rows)
    assert result["net"] == 5 and result["double_cost_net"] == -4
    assert result["drawdown"] == 15 and result["max_loss_streak"] == 2
    assert result == metrics(rows)


def test_regime_uses_completed_bars_and_rejects_gaps():
    from app.research_regime import describe
    from app.option_opening_range import _frame
    import pandas as pd
    frame = _frame(archive()["sessions"][0]["index"])
    stamp = frame.index[6]
    prefix = describe(frame, stamp)
    assert prefix["bars"] == 6 and prefix["trend"] != "UNCERTAIN"
    frame.loc[stamp:, "close"] = 1
    assert describe(frame, stamp) == prefix
    assert describe(frame.drop(frame.index[2]), stamp)["trend"] == "UNCERTAIN"
    assert describe(frame, stamp - pd.Timedelta(seconds=1))["bars"] == 5


def test_expanding_predictions_exclude_embargo_and_future(monkeypatch):
    from app import research_models
    rows = [(f"2026-10-{d:02}", [1, d], d % 2) for d in range(1, 26)]
    monkeypatch.setattr(research_models, "examples", lambda data: iter(data))
    first = research_models.benchmark([rows])["predictions"][0]
    assert first["train_end"] == "2026-10-20" and first["date"] == "2026-10-22"
    rows[20] = ("2026-10-21", [-1, 500], 0)
    assert research_models.benchmark([rows[:22]])["predictions"][0] == first
