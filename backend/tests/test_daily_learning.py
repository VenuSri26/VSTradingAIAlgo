import csv
from pathlib import Path
from types import SimpleNamespace

from app.daily_learning import Learning, sheets, study
from app.desk_replay import replay


def record(day, value, **kwargs):
    stamp = f"2026-12-{day:02d}T10:00:00+05:30"
    return dict(dict(id=str(day), signal_at=stamp, closed=stamp, status="CLOSED",
                     version="weekly-v1", strategy="trend", condition="BULLISH",
                     direction="BUY CE", exit_reason="STOP" if value < 0 else "TARGET",
                     net=value*100, costs=20, R=value), **kwargs)


def test_walk_forward_excludes_same_day_future_and_other_books():
    rows = [record(1, 1), record(1, -1, id="put", direction="BUY PE"),
            record(1, -3, id="shadow", version="weekly-v2"),
            record(2, 1), record(3, 1), record(4, -1)]
    result = study(rows[::-1], 1)
    assert result["1"]["prior_count"] == 0
    assert result["2"]["prior_ids"] == "1"
    assert result["2"]["baseline_R"] == 0
    assert result["3"]["tests"] == 1
    assert result["3"]["model_mae_R"] == 0
    assert result["3"]["baseline_mae_R"] == 1
    assert result["3"] == study(rows[:-1], 1)["3"]
    assert "review only" in result["3"]["validation"]


def test_carry_and_veto_never_create_fictitious_pnl():
    rows = [record(1, -1.1, closed=record(3, 0)["closed"]),
            record(2, 1), dict(record(4, 0), status="VETO", closed=None, block="Depth")]
    days = {s["day"]: s for s in sheets(rows, {}, 30)}
    assert days["2026-12-01"]["items"][0]["status"] == "OPEN"
    assert days["2026-12-02"]["items"][0]["prior_count"] == 0
    close = days["2026-12-03"]
    assert close["net"] == -110 and close["signals"] == 0
    assert "exceeded" in close["items"][0]["lesson"]
    assert days["2026-12-04"]["signals"] == 0


def test_replay_learning_and_zero_day(tmp_path):
    folder = tmp_path/"journal"
    folder.mkdir()
    replay(folder)
    desk = SimpleNamespace(db=folder/"replay.db", folder=folder, c={"minimum_sample": 30})
    worker = Learning(desk)
    data = worker.refresh()
    assert data["latest"]["post"] and data["latest"]["items"] == []
    assert len(data["days"]) == 2
    for day in data["days"]:
        path = Path(worker.folder)/(day+".csv")
        with path.open(encoding="utf-8-sig") as stream:
            row, = csv.DictReader(stream)
        if day.endswith("28"):
            assert float(row["net"]) > 0 and row["prior_count"] == "0"
        else:
            assert row["exits"] == "0" and "coverage" in row["summary"]
    assert Learning(desk).refresh()["days"] == data["days"]


def test_locked_export_retries_and_preserves_briefings(tmp_path, monkeypatch):
    from app import daily_learning
    folder = tmp_path/"journal"
    folder.mkdir()
    replay(folder)
    worker = Learning(SimpleNamespace(db=folder/"replay.db", folder=folder, c={"minimum_sample": 30}))
    write = daily_learning.export

    def locked(path, sheet):
        if sheet["day"].endswith("29"):
            raise PermissionError()
        write(path, sheet)

    monkeypatch.setattr(daily_learning, "export", locked)
    result = worker.refresh()
    assert [s["day"] for s in worker.archive] == ["2026-12-29", "2026-12-28"]
    assert worker.archive[1]["items"][0]["exit_reason"] == "TARGET"
    assert worker.archive[1]["briefings"]["post"]
    assert result["locked"] == ["2026-12-29"]
    assert result["days"] == ["2026-12-28"]
    assert set(result["briefings"]) == {"pre", "post"}
    monkeypatch.setattr(daily_learning, "export", write)
    assert worker.refresh()["days"] == ["2026-12-29", "2026-12-28"]
