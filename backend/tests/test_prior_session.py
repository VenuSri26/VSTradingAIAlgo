from datetime import datetime, timedelta
from types import SimpleNamespace
from threading import RLock
from unittest.mock import Mock

import pandas as pd
import pytest

from app.data_sources.base import DataUnavailable
from app.data_sources.shared_market import SharedMarket
from app.desktop_stream import Runtime
from app.features import build_features
from app.market_time import IST
from app.paper_desk import PaperDesk
from app.paper_rules import policy

NOW = datetime(2026, 12, 28, 9, 36, tzinfo=IST)
PRIOR = dict(date="2026-12-24", open=105, high=110, low=90, close=100)


def candles(days):
    return pd.DataFrame(dict(open=[40, 99], high=[140, 102], low=[39, 97],
                             close=[98, 100], volume=[10, 12]),
                        index=pd.to_datetime(days, utc=True))


@pytest.mark.parametrize("forming", [True, False])
def test_completed_daily_and_session_ohlc(forming):
    intraday = candles(["2026-12-24 09:57", "2026-12-28 03:45"])
    daily = candles(["2026-12-22 18:30", "2026-12-23 18:30"])
    if forming:
        daily.loc[pd.Timestamp("2026-12-27 18:30Z")] = [1, 2, 1, 2, 1]
    f = build_features(intraday, daily.iloc[::-1], expected_prior=datetime(2026, 12, 24).date())
    assert (f.pdh, f.pdl, f.pdc) == (102, 97, 100)
    assert (f.day_open, f.session_high, f.session_low) == (99, 102, 97)
    with pytest.raises(DataUnavailable):
        build_features(intraday, daily.iloc[:1], expected_prior=datetime(2026, 12, 24).date())


def test_holiday_gap_and_missing_day(tmp_path):
    feed = SharedMarket(tmp_path, 10)
    bars = [dict(PRIOR, date=NOW), dict(PRIOR, date=NOW-timedelta(days=5))]
    feed._kite = SimpleNamespace(historical_data=lambda *args: bars)
    assert feed.prior_levels(NOW) is None
    bars.append(dict(PRIOR, date=NOW-timedelta(days=4)))
    assert feed.prior_levels(NOW) == PRIOR


def test_late_login_correction_survives_restart(tmp_path):
    def load():
        return PaperDesk(tmp_path/"ledger.db", tmp_path, policy())
    desk = load()
    desk.step(NOW-timedelta(hours=1), {"auth_error": True})
    original = next(a for a in desk.status()["alerts"] if a["code"] == "PRE")
    desk.step(NOW, {"prior":dict(PRIOR, date="2026-12-23")})
    assert not any(a["code"] == "PRE_UPDATE" for a in desk.status()["alerts"])
    for _ in range(2):
        desk = load()
        desk.step(NOW, {"prior": PRIOR})
    alerts = desk.status()["alerts"]
    assert original in alerts
    updates = [a for a in alerts if a["code"] == "PRE_UPDATE"]
    assert len(updates) == 1 and "close 100.00" in updates[0]["message"]


def test_retry_after_failure_during_market(tmp_path, monkeypatch):
    runtime = Runtime.__new__(Runtime)
    runtime.c = policy()
    runtime.cache = {"day": NOW.date(), "events": [], "sync": 9999}
    runtime.home = tmp_path
    runtime.stream = SimpleNamespace(connected=False, lock=RLock(), ticks={})
    runtime.feed = SimpleNamespace(status=lambda: dict(connected=True, reason=None),
                                   prior_levels=Mock(side_effect=[DataUnavailable(), PRIOR]))
    monkeypatch.setattr("app.desktop_stream.monotonic", lambda: 10)
    assert runtime.sample(NOW)["prior"] is None
    assert runtime.sample(NOW)["prior"] is None
    monkeypatch.setattr("app.desktop_stream.monotonic", lambda: 71)
    assert runtime.sample(NOW)["prior"] == PRIOR
    assert runtime.feed.prior_levels.call_count == 2
