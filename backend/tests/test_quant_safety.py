from datetime import datetime, timezone
from unittest.mock import Mock

import pytest
from fastapi import HTTPException

from app import store
from app.config import settings
from app.data_sources.base import DataUnavailable
from app.data_sources.zerodha_client import ZerodhaDataSource
from app.live_intelligence import analyse_live_market
from app.risk_supervisor import evaluate_paper_entry
from app.routes import execution_submit


@pytest.mark.parametrize("stamp", ["bad", "2026-10-01T10:00:00", "2026-10-01T10:01:00Z", "2026-10-01T09:59:00Z"])
def test_invalid_snapshot_clock(stamp):
    snapshot = {"timestamp": stamp, "spot": 100, "chain": {"CE": [{"strike": 100, "ltp": 20, "oi": 2}]}}
    now = datetime(2026, 10, 1, 10, tzinfo=timezone.utc)
    assert analyse_live_market(snapshot, as_of=now)["status"] == "BLOCKED"


def test_live_paths_fail_closed_even_with_flag(monkeypatch):
    monkeypatch.setattr(settings, "live_orders_enabled", True)
    source = object.__new__(ZerodhaDataSource)
    source._kite = Mock()
    for method in (source.place_order, source.place_autoslice_order):
        with pytest.raises(DataUnavailable):
            method("NIFTY26DEC25000CE", "BUY", 65)
    with pytest.raises(HTTPException) as blocked:
        execution_submit("fixture", None)
    assert blocked.value.status_code == 409
    assert not source._kite.mock_calls


def test_risk_limits_use_actual_target_and_remaining_loss(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "DB_PATH", str(tmp_path / "risk.db"))
    monkeypatch.setattr(settings, "paper_capital", 100000)
    setup = {"status": "APPROVED", "stop_loss": 90, "target_1": 120, "risk_reward": 99}
    assert not evaluate_paper_entry(setup, 100, 65).approved
    setup["target_1"] = 130
    assert evaluate_paper_entry(setup, 100, 65).approved
    monkeypatch.setattr(store, "get_session_dict", lambda: {"daily_pnl": -2700, "trades_today": 1, "consecutive_losses": 1})
    assert not evaluate_paper_entry(setup, 100, 65).approved
