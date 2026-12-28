from datetime import datetime, timedelta

from app.desktop_stream import Runtime
from app.desk_replay import snapshot
from app.paper_rules import IST
from app.shadow_desk import ShadowDesk, comparison

NOW = datetime(2026, 12, 28, 9, 36, tzinfo=IST)


class Feed:
    pass


def runtime(folder):
    return Runtime(folder, folder/"base.db", Feed(), None)


def step(rt, seconds, ask=65, **flags):
    now = NOW + timedelta(seconds=seconds)
    market = snapshot(now, ask, ask-.05)
    frame = market["frame"]
    frame.iloc[6, 0] = 24055
    if flags.get("reclaim"):
        frame.loc[NOW] = [24066, 24069, 24034, 24040]
    if flags.get("thin"):
        market["quotes"]["100"]["bid_qty"] = 0
    rt.process(now, market)
    assert not rt.shadow_error
    return comparison(rt.desk, rt.shadow, rt.desk.status(), market["quotes"], now)


def test_shared_entry_independent_reclaim_and_persistence(tmp_path):
    rt = runtime(tmp_path)
    step(rt, -181, 60)
    step(rt, -1, 64)
    step(rt, 0)
    pair = step(rt, 2)["pairs"][0]
    a, b = pair["active"], pair["shadow"]
    assert a["version"] == "weekly-v1" and b["version"] == "weekly-v2"
    assert a["buy"] == b["buy"] and a["status"] == b["status"] == "OPEN"
    assert rt.shadow.db != rt.desk.db and not rt.shadow.c["webhook"]
    assert rt.shadow.c["risk_pct"] == rt.desk.c["risk_pct"] == 5
    assert step(rt, 4, 68)["pairs"][0]["shadow"]["mark"]["net"] > 0
    step(rt, 179, reclaim=True)
    assert rt.shadow.active("OPEN")
    step(rt, 181, reclaim=True, thin=True)
    assert rt.shadow.active("OPEN")
    rt = runtime(tmp_path)
    pair = step(rt, 183)["pairs"][0]
    assert pair["shadow"]["exit_reason"] == "RANGE_RECLAIM"
    assert pair["active"]["status"] == "OPEN"
    pair = step(rt, 184, 110)["pairs"][0]
    assert pair["active"]["exit_reason"] == "TARGET"
    assert pair["active"]["net"] != pair["shadow"]["net"]
    for ledger in (rt.desk, rt.shadow):
        assert len(ledger.closed()) == 1
        assert (ledger.folder/"2026-12-28.csv").is_file()


def test_late_start_no_invented_signal_and_missing_momentum(tmp_path):
    rt = runtime(tmp_path)
    pair = step(rt, 0)["pairs"][0]
    assert pair["shadow"]["status"] == "VETO"
    assert "missing_momentum" in pair["shadow"]["block"]
    assert step(rt, 2)["pairs"][0]["active"]["status"] == "OPEN"
    rt.shadow = ShadowDesk(tmp_path/"late", rt.c)
    summary = step(rt, 181)
    assert summary["pairs"] == []


def test_pause_and_shadow_failure_do_not_promote_or_interrupt(tmp_path, monkeypatch):
    rt = runtime(tmp_path)
    step(rt, -181, 60)
    step(rt, -1, 64)
    step(rt, 0)
    rt.desk.control("pause")
    pair = step(rt, 2)["pairs"][0]
    assert pair["shadow"]["status"] == pair["active"]["status"] == "BLOCKED"
    rt.desk.control("resume")
    def fail(*args):
        raise RuntimeError("shadow offline")
    monkeypatch.setattr(rt.shadow, "observe", fail)
    rt.process(NOW, snapshot(NOW))
    assert rt.status()["shadow_error"] == "RuntimeError"
    assert rt.desk.state["version"] == "weekly-v1" and not rt.desk.state["paused"]
