"""Paper-trading journal views and CSV export.

Read-only reporting over the existing restart-safe SQLite paper ledger.  This
module never submits broker orders and never mutates a trade.
"""
from __future__ import annotations

import csv
import io
import json
from collections import deque
from datetime import datetime
from math import isfinite
from typing import Any

from app import store
from app.config import settings
from app.market_time import IST
from app.paper_costs import COST_MODEL_VERSION, option_trade_costs


def _snapshot_value(setup: dict[str, Any], key: str) -> Any:
    try:
        payload = json.loads(setup.get("snapshot_json") or "{}")
    except (TypeError, json.JSONDecodeError):
        return None
    return payload.get(key)


def journal_rows(trading_day: str | None = None, limit: int = 200) -> list[dict[str, Any]]:
    trades = store.list_paper_trades(trading_day=trading_day, limit=limit)
    rows: list[dict[str, Any]] = []
    for trade in trades:
        timeline = store.get_trade_timeline(int(trade["id"])) or {}
        setup = timeline.get("setup") or {}
        management = timeline.get("management") or {}
        events = timeline.get("events") or []
        entry = float(trade["entry_price"])
        quantity = int(trade["quantity"])
        highest = management.get("highest_price")
        lowest = management.get("lowest_price")
        cost_breakdown = option_trade_costs(entry, float(trade["close_price"]), quantity) if trade.get("close_price") else None
        rows.append({
            "trade_id": trade["id"],
            "trading_day": trade["trading_day"],
            "opened_at": trade["opened_at"],
            "closed_at": trade.get("closed_at"),
            "option_type": trade["option_type"],
            "strike": trade["strike"],
            "quantity": trade["quantity"],
            "entry_price": trade["entry_price"],
            "entry_reference": trade.get("entry_reference"),
            "entry_slippage": trade.get("entry_slippage"),
            "stop_loss": trade["stop_loss"],
            "target_1": trade.get("target_1"),
            "target_2": trade.get("target_2"),
            "close_price": trade.get("close_price"),
            "status": trade["status"],
            "gross_pnl": trade.get("gross_pnl"),
            "estimated_costs": trade.get("estimated_costs"),
            "cost_model_version": cost_breakdown["model_version"] if cost_breakdown else COST_MODEL_VERSION,
            "cost_breakdown": cost_breakdown,
            "net_pnl": trade.get("net_pnl"),
            "exit_reason": trade.get("exit_reason"),
            "decision": setup.get("decision"),
            "grade": setup.get("grade"),
            "alignment_score": setup.get("alignment_score"),
            "explanation": setup.get("explanation"),
            "strategy_version": _snapshot_value(setup, "strategy_version"),
            "mfe": round((float(highest) - entry) * quantity, 2) if highest is not None else None,
            "mae": round((float(lowest) - entry) * quantity, 2) if lowest is not None else None,
            "remaining_quantity": management.get("remaining_quantity"),
            "highest_price": management.get("highest_price"),
            "active_stop_loss": management.get("active_stop_loss"),
            "monitor_events": len(events),
            "last_monitor_action": events[-1].get("action") if events else None,
        })
    return rows


def daily_summary(trading_day: str | None = None) -> dict[str, Any]:
    portfolio = store.paper_portfolio_summary(trading_day)
    rows = journal_rows(trading_day=trading_day, limit=200)
    open_rows = [r for r in rows if r["status"] == "OPEN"]
    return {
        "trading_day": trading_day or (rows[0]["trading_day"] if rows else None),
        "portfolio": portfolio,
        "open_positions": open_rows,
        "journal_entries": len(rows),
        "execution_mode": "PAPER_ONLY",
        "broker_orders_sent": False,
    }


def journal_csv(trading_day: str | None = None, limit: int = 200) -> str:
    rows = journal_rows(trading_day=trading_day, limit=limit)
    fields = list(rows[0].keys()) if rows else [
        "trade_id", "trading_day", "opened_at", "closed_at", "option_type", "strike",
        "quantity", "entry_price", "entry_reference", "entry_slippage", "stop_loss", "target_1", "target_2", "close_price",
        "status", "gross_pnl", "estimated_costs", "net_pnl", "exit_reason", "decision",
        "grade", "alignment_score", "explanation", "strategy_version", "mfe", "mae", "remaining_quantity", "highest_price",
        "active_stop_loss", "monitor_events", "last_monitor_action",
    ]
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=fields, extrasaction="ignore")
    writer.writeheader()
    writer.writerows(rows)
    return out.getvalue()


def _object(value) -> dict:
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except (ValueError, TypeError):
            return {}
    return value if isinstance(value, dict) else {}


def _number(value) -> float | int | None:
    return value if type(value) in (int, float) and isfinite(value) else None


def _event_time(value) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        timestamp = datetime.fromisoformat(value)
    except ValueError:
        return None
    return timestamp.astimezone(IST) if timestamp.utcoffset() is not None else None


def journal_market_fields(levels: dict, day: str) -> dict:
    if levels.get("session_date") and levels["session_date"] != day:
        levels = {}
    prior_close = _number(levels.get("pdc"))
    opening = _number(levels.get("today_open"))
    return {
        "prior_high": _number(levels.get("pdh")), "prior_low": _number(levels.get("pdl")),
        "prior_close": prior_close,
        "opening_gap_points": round(opening - prior_close, 2) if opening is not None and prior_close is not None else None,
    }


def _saved_leg(snapshot: dict, contract: dict, strike, side: str) -> dict:
    if strike is None or (contract.get("expiry") and snapshot.get("expiry") != contract["expiry"]):
        return {}
    legs = _object(snapshot.get("chain")).get(side)
    if not isinstance(legs, list):
        return {}
    matches = [leg for leg in legs if isinstance(leg, dict) and leg.get("strike") == strike]
    if contract.get("token") is not None:
        matches = [leg for leg in matches if leg.get("instrument_token") == contract["token"]]
    return matches[0] if len(matches) == 1 else {}


def _setup_row(row: dict) -> dict:
    snapshot = _object(row["snapshot_json"])
    decision = _object(snapshot.get("decision"))
    plan = _object(decision.get("plan"))
    contract = _object(row.get("contract_json")) or _object(plan.get("contract"))
    chain = _object(_object(snapshot.get("options")).get("snapshot"))
    side = {"CE_BUY": "CE", "PE_BUY": "PE"}[row["decision"]]
    strike = _number(contract.get("strike", row["strike"]))
    leg = _saved_leg(chain, contract, strike, side)
    risk = _number(_object(row.get("entry_risk_json")).get("risk_rupees"))
    iv = _number(plan.get("iv"))
    event = _event_time(row["generated_at"])
    day = event.date().isoformat() if event else row["trading_day"]
    return {
        "id": f"setup-{row['id']}", "date": day,
        "event_time": event.isoformat() if event else None,
        **journal_market_fields(_object(snapshot.get("levels")), day),
        "decision": side, "trigger": plan.get("trigger"), "strike": strike,
        "expiry": contract.get("expiry") or (chain.get("expiry") if leg else None),
        "bid": _number(leg.get("bid")), "ask": _number(leg.get("ask")),
        "iv_pct": iv if iv is not None else _number(leg.get("iv")),
        "invalidation": plan.get("invalidation"),
        "planned_loss_rupees": risk if risk is not None else _number(plan.get("max_risk_rupees")),
        "net_pnl_rupees": _number(row["net_pnl"]),
    }


def _no_trade_rows(limit: int, trading_day: str | None) -> deque:
    rows = deque(maxlen=limit)
    try:
        with open(settings.audit_log_path, encoding="utf-8", errors="replace") as source:
            for line_number, line in enumerate(source):
                record = _object(line)
                if record.get("decision") != "NO_TRADE":
                    continue
                event = _event_time(record.get("timestamp"))
                if event is None:
                    continue
                reasons = record.get("risk_reasons")
                trigger = record.get("explanation")
                if not trigger and isinstance(reasons, list):
                    trigger = "; ".join(reason for reason in reasons if isinstance(reason, str)) or None
                day = event.date().isoformat()
                if trading_day and day != trading_day:
                    continue
                rows.append({
                    "id": f"audit-{line_number}", "date": day, "event_time": event.isoformat(),
                    **journal_market_fields(_object(record.get("levels")), day),
                    "decision": "NO_TRADE", "trigger": trigger, "strike": None, "expiry": None,
                    "bid": None, "ask": None, "iv_pct": None, "invalidation": None,
                    "planned_loss_rupees": None, "net_pnl_rupees": None,
                })
    except FileNotFoundError:
        pass
    return rows


def recent_journal_rows(limit: int, source: str = "recorded", trading_day: str | None = None) -> list[dict]:
    limit = max(1, min(limit, 200))
    if source == "backtest":
        return store.list_backtest_journal(limit, trading_day)
    rows = [_setup_row(row) for row in store.list_journal_setups(limit, trading_day)]
    rows.extend(_no_trade_rows(limit, trading_day))
    return sorted(rows, key=lambda row: row["event_time"] or row["date"], reverse=True)[:limit]
