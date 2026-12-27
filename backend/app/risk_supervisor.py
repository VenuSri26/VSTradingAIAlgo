from __future__ import annotations
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from math import isfinite
from app.config import settings
from app.paper_clock import now as paper_now
from app import store
from app.paper_costs import option_trade_costs

@dataclass
class RiskDecision:
    approved: bool
    reasons: list[str]
    warnings: list[str]
    max_quantity: int
    requested_quantity: int
    risk_rupees: float
    capital_required: float

    def to_dict(self) -> dict:
        return asdict(self)

def evaluate_paper_entry(setup: dict, entry_price: float, quantity: int | None = None) -> RiskDecision:
    reasons: list[str] = []
    warnings: list[str] = []
    state = store.get_risk_state()
    session = store.get_session_dict()
    if state.get("kill_switch"):
        reasons.append(f"Emergency kill switch is active: {state.get('reason') or 'No reason supplied'}")
    if store.get_open_paper_trade():
        reasons.append("A paper trade is already open")
    if setup.get("status") != "APPROVED":
        reasons.append("Only APPROVED setups may be executed")
    if session["trades_today"] >= min(3, settings.max_trades_per_day):
        reasons.append("Maximum trades per day reached")
    loss_limit = min(settings.daily_loss_limit, settings.paper_capital * 0.03)
    if session["daily_pnl"] <= -loss_limit:
        reasons.append("Daily loss limit reached")
    if session["consecutive_losses"] >= settings.max_consecutive_losses:
        reasons.append("Consecutive-loss lockout is active")
    stop = float(setup.get("stop_loss") or 0)
    effective_entry = entry_price + settings.paper_slippage_rupees
    target = float(setup.get("target_1") or 0)
    if not all(isfinite(v) for v in (entry_price, effective_entry, stop, target, settings.paper_capital,
                                      settings.max_risk_per_trade_pct, settings.daily_loss_limit, session["daily_pnl"])):
        return RiskDecision(False, reasons + ["Invalid numeric risk input"], warnings, 0, 0, 0, 0)
    if entry_price <= 0 or stop <= 0 or effective_entry <= stop:
        reasons.append("Invalid entry/stop-loss relationship")
        return RiskDecision(False, reasons, warnings, 0, quantity or 0, 0.0, 0.0)
    stop_fill = stop - settings.paper_slippage_rupees
    if stop_fill <= 0 or settings.paper_slippage_rupees < 0 or settings.nifty_lot_size <= 0:
        return RiskDecision(False, reasons + ["Invalid stop fill or lot size"], warnings, 0, 0, 0, 0)

    def planned_loss(qty):
        if qty <= 0:
            return 0.0
        fees = option_trade_costs(effective_entry, stop_fill, qty)["total"]
        return round((effective_entry - stop_fill) * qty + fees, 2)

    risk_per_unit = effective_entry - stop
    risk_budget = min(settings.paper_capital * min(2, settings.max_risk_per_trade_pct) / 100,
                      max(0, loss_limit + min(0, session["daily_pnl"])))
    raw_max = int(risk_budget // risk_per_unit)
    max_qty_risk = (raw_max // settings.nifty_lot_size) * settings.nifty_lot_size
    capital_limit = settings.paper_capital * settings.max_capital_utilization_pct / 100
    raw_capital_qty = int(capital_limit // effective_entry)
    max_qty_capital = (raw_capital_qty // settings.nifty_lot_size) * settings.nifty_lot_size
    # Fixed brokerage caps make fees nonlinear. Search only executable whole lots.
    low, high = 0, min(max_qty_risk, max_qty_capital) // settings.nifty_lot_size
    while low < high:
        mid = (low + high + 1) // 2
        if planned_loss(mid * settings.nifty_lot_size) <= risk_budget:
            low = mid
        else:
            high = mid - 1
    max_qty = low * settings.nifty_lot_size
    requested = max_qty if quantity is None else quantity
    if requested <= 0 or max_qty <= 0:
        reasons.append("Risk or capital settings do not permit one lot")
    if requested % settings.nifty_lot_size != 0:
        reasons.append(f"Quantity must be a multiple of {settings.nifty_lot_size}")
    if requested > max_qty:
        reasons.append(f"Requested quantity exceeds safe maximum of {max_qty}")
    risk_rupees = planned_loss(requested)
    capital_required = round(effective_entry * max(requested, 0), 2)
    if target - effective_entry + 1e-9 < risk_per_unit * max(2.0, settings.min_risk_reward):
        reasons.append("Setup risk/reward is below the configured minimum")
    now = paper_now(ZoneInfo(settings.app_timezone))
    if now.weekday() >= 5:
        warnings.append("Market is closed for the weekend")
    return RiskDecision(not reasons, reasons, warnings, max_qty, requested, risk_rupees, capital_required)

def status() -> dict:
    session = store.get_session_dict()
    state = store.get_risk_state()
    limit = min(settings.daily_loss_limit, settings.paper_capital * 0.03)
    remaining_loss = max(0.0, limit + min(0, session["daily_pnl"]))
    remaining_trades = max(0, min(3, settings.max_trades_per_day) - session["trades_today"])
    blocked = bool(state.get("kill_switch")) or remaining_loss <= 0 or remaining_trades <= 0 or session["consecutive_losses"] >= settings.max_consecutive_losses
    return {
        "blocked": blocked, "kill_switch": bool(state.get("kill_switch")), "kill_switch_reason": state.get("reason"),
        "trades_today": session["trades_today"], "remaining_trades": remaining_trades,
        "daily_pnl": session["daily_pnl"], "daily_loss_limit": limit,
        "remaining_loss_capacity": round(remaining_loss, 2),
        "consecutive_losses": session["consecutive_losses"], "max_consecutive_losses": settings.max_consecutive_losses,
        "paper_capital": settings.paper_capital, "max_risk_per_trade_pct": settings.max_risk_per_trade_pct,
        "max_capital_utilization_pct": settings.max_capital_utilization_pct,
    }
