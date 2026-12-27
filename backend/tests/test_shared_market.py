from datetime import datetime, timedelta, timezone
from unittest.mock import Mock

import pytest

from app.config import Settings, validate
from app.data_sources import shared_market as feed
from app.data_sources.base import DataUnavailable


def setup_feed(tmp_path, monkeypatch, age=0):
    monkeypatch.setattr(feed, "sleep", lambda t: None)
    monkeypatch.setattr(feed, "session_open", lambda now: True)
    cache = tmp_path / ".kite-session.dpapi"
    cache.touch()
    stamp = datetime.now(timezone.utc) - timedelta(seconds=age)
    sdk = Mock(spec=["quote", "historical_data", "instruments"])
    sdk.instruments.return_value = [
        dict(name="NIFTY", segment="NFO-OPT", strike=25000, instrument_type=side,
             expiry=stamp.date() + timedelta(days=2), tradingsymbol=side) for side in ("CE", "PE")]
    sdk.quote.side_effect = [
        {feed.INDEX: dict(last_price=25000, timestamp=stamp), feed.VIX: dict(last_price=14, timestamp=stamp)},
        {"NFO:" + side: dict(last_price=100, timestamp=stamp) for side in ("CE", "PE")}]
    source = feed.SharedMarket(tmp_path, 10, loader=lambda folder: ("test", "fixture"),
                               factory=lambda **kw: sdk)
    return source, cache, sdk


def test_read_only_reuse_and_loss(tmp_path, monkeypatch):
    source, cache, sdk = setup_feed(tmp_path, monkeypatch)
    assert source.token_health()["fresh"]
    assert source.get_spot() == 25000
    assert source.get_option_chain()["chain"]["PE"][0]["ltp"] == 100
    assert source.token_health()["fresh"] and sdk.quote.call_count == 2
    assert not hasattr(source._kite, "orders")
    assert not hasattr(source._kite, "place_order")
    cache.unlink()
    assert source.token_health()["reason"] == "SESSION_MISSING"
    with pytest.raises(DataUnavailable):
        source.get_spot()


@pytest.mark.parametrize("owner_matches", [True, None])
def test_failed_loader_and_recovery(tmp_path, monkeypatch, owner_matches):
    # Hosted Windows runners may create files owned by the Administrators group.
    # The explicit mismatch path is covered by test_wrong_owner_no_sdk_and_recheck_replacement.
    monkeypatch.setattr(feed, "cache_owner_matches", lambda _: owner_matches)
    source, cache, sdk = setup_feed(tmp_path, monkeypatch)
    loader = source.loader
    source.loader = lambda folder: None
    assert source.token_health()["reason"] == "SESSION_UNAVAILABLE"
    sdk.quote.assert_not_called()
    source.loader = loader
    source.next_check = 0
    assert source.token_health()["fresh"]
    source.next_check = 0
    sdk.quote.side_effect = RuntimeError("private details")
    status = source.token_health()
    assert not status["connected"] and "private" not in str(status)


@pytest.mark.parametrize("age,reason", [(45, "STALE"), (-60, "QUOTE_INCOMPLETE")])
def test_unusable_timestamp(tmp_path, monkeypatch, age, reason):
    source, _, sdk = setup_feed(tmp_path, monkeypatch, age)
    assert source.token_health()["reason"] == reason
    with pytest.raises(DataUnavailable):
        source.get_ohlc("3m", 100)
    sdk.historical_data.assert_not_called()


def test_desktop_scope(tmp_path, monkeypatch):
    source, _, _ = setup_feed(tmp_path, monkeypatch)
    cfg = Settings(trading_mode="live", admin_token="fixture", kite_api_secret=None,
                   paper_auto_monitor_enabled=False, paper_auto_trader_enabled=False,
                   trading_report_scheduler_enabled=False)
    assert any("KITE_API_SECRET" in msg for msg in validate(cfg))
    cfg.desktop_market_source = source
    assert not validate(cfg)
    for flag in ("live_orders_enabled", "paper_auto_trader_enabled", "paper_auto_monitor_enabled",
                 "kite_websocket_requested", "trading_report_scheduler_enabled"):
        setattr(cfg, flag, True)
        assert validate(cfg)
        setattr(cfg, flag, False)


def test_closed_market_never_fresh_and_open_forces_refresh(tmp_path, monkeypatch):
    source, _, sdk = setup_feed(tmp_path, monkeypatch)
    monkeypatch.setattr(feed, "session_open", lambda now: False)
    assert source.token_health()["reason"] == "MARKET_CLOSED"
    assert source.status()["fresh"] is False
    monkeypatch.setattr(feed, "session_open", lambda now: True)
    sdk.quote.side_effect = RuntimeError("unavailable")
    assert not source.token_health()["connected"]
    assert sdk.quote.call_count == 3


def test_wrong_owner_no_sdk_and_recheck_replacement(tmp_path, monkeypatch):
    import os
    source, path, sdk = setup_feed(tmp_path, monkeypatch)
    monkeypatch.setattr(feed, "cache_owner_matches", lambda _: False)
    original = source.loader
    source.loader = lambda folder: None
    old = datetime(2026, 12, 26, 14, 11, tzinfo=feed.IST).timestamp()
    os.utime(path, (old, old))
    state = source.token_health()
    assert state["reason"] == "WINDOWS_USER_MISMATCH"
    assert state["session"]["same_windows_owner"] is False
    assert state["session"]["estimated_expiry"] == "2026-12-27T06:00:00+05:30"
    sdk.quote.assert_not_called()
    source.loader = original
    monkeypatch.setattr(feed, "cache_owner_matches", lambda _: True)
    os.utime(path, (old + 86400, old + 86400))
    assert source.token_health()["fresh"]


def test_expiry_estimate_and_loader_change(tmp_path, monkeypatch):
    source, path, sdk = setup_feed(tmp_path, monkeypatch)
    saved = datetime(2026, 12, 26, 14, 11, tzinfo=feed.IST)
    stamp = int(saved.timestamp() * 1e9)
    cutoff = datetime(2026, 12, 27, 6, tzinfo=feed.IST)
    assert not feed.cache_evidence(path, stamp, cutoff - timedelta(seconds=1))["past_expiry_window"]
    assert feed.cache_evidence(path, stamp, cutoff)["past_expiry_window"]
    (tmp_path / "session_cache.py").write_text("raise AssertionError")
    source.loader = feed.watch_loader
    assert source.token_health()["reason"] == "SESSION_LOADER_CHANGED"
    sdk.quote.assert_not_called()
