"""Restart-safe automated paper-trade monitor.

The worker reads the single OPEN paper trade from SQLite on every iteration,
so a backend restart does not lose monitoring state. It only observes Zerodha
or mock quotes and updates the paper ledger; it never calls place_order().
"""
from __future__ import annotations

import asyncio
import json
import logging
import threading
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable
from zoneinfo import ZoneInfo

from app import store
from app.config import settings
from app.paper_clock import now as paper_now
from app.observability import record_alert

logger = logging.getLogger("vstradingai.paper_monitor")


@dataclass
class MonitorState:
    running: bool = False
    iterations: int = 0
    successful_quotes: int = 0
    quote_failures: int = 0
    last_checked_at: str | None = None
    last_price: float | None = None
    last_action: str = "NOT_STARTED"
    last_error: str | None = None
    active_trade_id: int | None = None


_state = MonitorState()
_lock = threading.RLock()


def _write_notification(event: dict[str, Any]) -> None:
    path = Path(settings.paper_notification_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {"timestamp": paper_now(timezone.utc).isoformat(), **event}
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(payload, default=str, separators=(",", ":")) + "\n")


def _is_eod(now: datetime | None = None) -> bool:
    local_now = now or paper_now(timezone.utc)
    if local_now.tzinfo is None:
        # Preserve compatibility for callers supplying an explicit local wall
        # clock while ensuring production's aware UTC timestamps are converted.
        local_now = local_now.replace(tzinfo=ZoneInfo(settings.app_timezone))
    else:
        local_now = local_now.astimezone(ZoneInfo(settings.app_timezone))
    hh, mm = [int(x) for x in settings.paper_eod_exit_time.split(":", 1)]
    return (local_now.hour, local_now.minute) >= (hh, mm)


def _quote_age_seconds(raw: str | None, now: datetime) -> float:
    if not raw:
        raise RuntimeError("Option quote timestamp is missing")
    try:
        quoted_at = datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
    except (TypeError, ValueError) as exc:
        raise RuntimeError("Option quote timestamp is invalid") from exc
    if quoted_at.tzinfo is None:
        raise RuntimeError("Option quote timestamp must include timezone")
    age = (now.astimezone(timezone.utc) - quoted_at.astimezone(timezone.utc)).total_seconds()
    if age < -5:
        raise RuntimeError(f"Option quote timestamp is in the future ({age:.1f}s)")
    if age > settings.paper_monitor_max_age_sec:
        raise RuntimeError(
            f"Option quote is stale ({age:.1f}s > {settings.paper_monitor_max_age_sec:.1f}s)"
        )
    return max(0.0, age)


def _option_price(data_source: Any, trade: dict[str, Any], now: datetime) -> tuple[float, str, float]:
    snapshot = data_source.get_option_chain(atm_range=20)
    legs = snapshot.get("chain", {}).get(trade["option_type"], [])
    leg = next((item for item in legs if int(item.get("strike", -1)) == int(trade["strike"])), None)
    if not leg or leg.get("ltp") is None:
        raise RuntimeError(f"No {trade['option_type']} quote for strike {trade['strike']}")
    timestamp = leg.get("quote_timestamp") or snapshot.get("timestamp")
    age = _quote_age_seconds(timestamp, now)
    return float(leg["ltp"]), str(timestamp), age


def _close_if_required(trade: dict[str, Any], current_price: float, force_eod: bool = False) -> dict[str, Any]:
    from app.paper_trade_management import evaluate
    result = evaluate(trade, current_price, force_eod=force_eod)
    detail = ",".join(result.get("actions") or []) or result.get("reason")
    store.record_paper_monitor_event(trade["id"], current_price, result["action"], detail)
    if result["action"] == "CLOSED":
        closed = result
        if closed.get("net_pnl") is not None:
            setup = store.get_trade_setup(trade["setup_id"])
            store.record_trade_result(closed["net_pnl"], (setup or {}).get("grade") or "B")
        event = {"event": "PAPER_TRADE_CLOSED", "trade_id": trade["id"],
                 "status": closed.get("status"), "reason": closed.get("reason"),
                 "close_price": current_price, "net_pnl": closed.get("net_pnl")}
        _write_notification(event)
        record_alert("INFO", "PAPER_TRADE_CLOSED", f"Paper trade {trade['id']} closed: {closed.get('reason')}")
    elif result["action"] == "MANAGED":
        _write_notification({"event": "PAPER_TRADE_MANAGED", "trade_id": trade["id"],
                             "actions": result.get("actions"), "current_price": current_price,
                             "remaining_quantity": result.get("remaining_quantity"),
                             "active_stop_loss": result.get("active_stop_loss")})
    return result


def monitor_once(data_source: Any, now: datetime | None = None) -> dict[str, Any]:
    now = now or paper_now(timezone.utc)
    trade = store.get_open_paper_trade()
    with _lock:
        _state.iterations += 1
        _state.last_checked_at = paper_now(timezone.utc).isoformat()
        _state.active_trade_id = trade["id"] if trade else None
    if not trade:
        with _lock:
            _state.last_action = "NO_OPEN_TRADE"
            _state.last_error = None
        return {"action": "NONE", "detail": "No open paper trade"}

    try:
        current_price, quote_timestamp, quote_age_sec = _option_price(data_source, trade, now)
        result = _close_if_required(trade, current_price, force_eod=_is_eod(now))
        with _lock:
            _state.successful_quotes += 1
            _state.last_price = current_price
            _state.last_action = result["action"]
            _state.last_error = None
        result["quote_timestamp"] = quote_timestamp
        result["quote_age_sec"] = round(quote_age_sec, 3)
        return result
    except Exception as exc:
        message = str(exc)
        store.record_paper_monitor_event(trade["id"], None, "ERROR", message)
        with _lock:
            _state.quote_failures += 1
            _state.last_action = "ERROR"
            _state.last_error = message
        record_alert("AMBER", "PAPER_MONITOR_QUOTE_FAILURE", message)
        logger.exception("paper_monitor_iteration_failed", extra={"event": "paper_monitor_iteration_failed"})
        return {"action": "ERROR", "detail": message, "trade_id": trade["id"]}


def status_snapshot() -> dict[str, Any]:
    with _lock:
        return {**asdict(_state), "enabled": settings.paper_auto_monitor_enabled,
                "interval_sec": settings.paper_monitor_interval_sec,
                "max_quote_age_sec": settings.paper_monitor_max_age_sec,
                "eod_exit_time": settings.paper_eod_exit_time,
                "execution_mode": "PAPER_ONLY"}


async def run_monitor_loop(data_source_factory: Callable[[], Any]) -> None:
    with _lock:
        _state.running = True
    logger.info("paper_monitor_started", extra={"event": "paper_monitor_started"})
    try:
        while True:
            if settings.paper_auto_monitor_enabled:
                await asyncio.to_thread(monitor_once, data_source_factory())
            await asyncio.sleep(settings.paper_monitor_interval_sec)
    except asyncio.CancelledError:
        logger.info("paper_monitor_stopped", extra={"event": "paper_monitor_stopped"})
        raise
    finally:
        with _lock:
            _state.running = False
