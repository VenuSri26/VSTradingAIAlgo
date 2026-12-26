from hashlib import sha256
import json

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from app import store
from app.import_backtest_journal import import_backtest
from app.main import app
from app.market_time import IST


def session(day: str, price: int) -> dict:
    times = pd.date_range(f"{day} 09:15", periods=125, freq="3min", tz=IST)
    return {"session_date": day, "index": [
        {"timestamp": timestamp.isoformat(), "open": price, "high": price + 2, "low": price - 1, "close": price + 1}
        for timestamp in times
    ]}


def test_import_populates_separate_backtest_view_and_is_idempotent(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "DB_PATH", str(tmp_path / "journal.db"))
    first = session("2026-11-02", 104)
    first["contract"] = {"strike": 100, "expiry": "2026-12-29"}
    second = session("2026-11-03", 110)
    prior_path, archive_path, report_path = (tmp_path / name for name in ("prior.json", "archive.json", "report.json"))
    prior_path.write_text(json.dumps({"sessions": [session("2026-10-30", 100)]}), encoding="utf-8")
    raw = json.dumps({"sessions": [first, second]}).encode()
    archive_path.write_bytes(raw)
    report_path.write_text(json.dumps({
        "purpose": "RESEARCH_ONLY", "archive_sha256": sha256(raw).hexdigest(),
        "exit_policy": "liquid-bar-close", "max_exit_participation": 1.0,
        "sessions": [
            {"session_date": "2026-11-02", "status": "REPLAYED", "net_inr": -123.45, "signal": {
                "side": "LONG", "confirmed_at": "2026-11-02T09:33:00+05:30", "stop": 103,
            }},
            {"session_date": "2026-11-03", "status": "NO_SIGNAL", "signal": None},
        ],
    }), encoding="utf-8")

    for _ in range(2):
        assert import_backtest(report_path, archive_path, prior_path)["rows"] == 2

    client = TestClient(app)
    rows = client.get("/api/paper/journal?source=backtest").json()["rows"]
    assert len(rows) == 2
    no_trade, replayed = rows
    assert no_trade["decision"] == "NO_TRADE" and no_trade["simulated_pnl_rupees"] is None
    assert no_trade["event_time"] == "2026-11-03T15:30:00+05:30"
    assert replayed["source"] == "backtest" and replayed["event_time"] == "2026-11-02T09:33:00+05:30"
    assert (replayed["prior_high"], replayed["prior_low"], replayed["prior_close"], replayed["opening_gap_points"]) == (102, 99, 101, 3)
    assert (replayed["strike"], replayed["expiry"], replayed["invalidation"]) == (100, "2026-12-29", "Nifty at or below 103.00")
    assert replayed["simulated_pnl_rupees"] == -123.45
    assert all(replayed[key] is None for key in ("bid", "ask", "iv_pct", "net_pnl_rupees", "planned_loss_rupees"))
    assert client.get("/api/paper/journal").json()["trades"] == []
    assert not any(row.get("source") == "backtest" for row in client.get("/api/paper/journal?source=recorded").json()["rows"])
    assert client.get("/api/paper/journal?source=backtest&trading_day=2026-11-02").json()["rows"] == [replayed]
    report = json.loads(report_path.read_text(encoding="utf-8"))
    report["strategy"] = "nifty_opening_range_retest"
    report_path.write_text(json.dumps(report), encoding="utf-8")
    assert import_backtest(report_path, archive_path, prior_path)["rows"] == 2
    assert len(client.get("/api/paper/journal?source=backtest").json()["rows"]) == 4
    assert client.get("/api/paper/trades").json()["trades"] == []


def test_import_rejects_report_for_a_different_archive(tmp_path):
    report_path, archive_path = tmp_path / "report.json", tmp_path / "archive.json"
    report_path.write_text('{"purpose":"RESEARCH_ONLY","archive_sha256":"different"}', encoding="utf-8")
    archive_path.write_text('{}', encoding="utf-8")
    with pytest.raises(ValueError, match="does not match"):
        import_backtest(report_path, archive_path)
