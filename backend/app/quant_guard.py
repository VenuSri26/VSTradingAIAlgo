"""Additional hard ceilings for advanced NIFTY paper studies. No order authority."""
from math import isfinite
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class Limits:
    planned_pct: float = 1
    loss_pct: float = 3
    count: int = 3
    positions: int = 1
    min_rr: float = 2

    def __post_init__(self):
        if not (0 < self.planned_pct <= 1 and 0 < self.loss_pct <= 3
                and type(self.count) is int and 1 <= self.count <= 3
                and self.positions == 1 and 2 <= self.min_rr <= 100):
            raise ValueError("Unsafe limits")


def guard(limits, capital, entry, loss, rr, rows, now):
    if now.tzinfo is None or not all(isfinite(x) and x > 0 for x in (capital, entry, loss, rr)):
        return "INVALID_PLAN"
    fills = [r for r in rows if r.get("opened")]
    if any(r["status"] != "CLOSED" or datetime.fromisoformat(r["closed"]) > now for r in fills):
        return "POSITION_LIMIT"
    day = now.date().isoformat()
    if sum(r["opened"][:10] == day for r in fills) >= limits.count:
        return "DAILY_COUNT"
    losses = [r["net"] for r in fills if r["closed"][:10] == day]
    if not all(isfinite(x) for x in losses):
        return "INVALID_LEDGER"
    if loss > capital * limits.planned_pct / 100:
        return "PLANNED_LOSS"
    if loss + sum(max(0, -x) for x in losses) > capital * limits.loss_pct / 100:
        return "DAILY_LOSS"
    if rr < limits.min_rr:
        return "REWARD_RISK"
    return None


def depth(q):
    bid, ask, b, a = (q[k] for k in ("bid","ask","bid_qty","ask_qty"))
    if not all(isfinite(x) and x > 0 for x in (bid, ask, b, a)) or bid > ask:
        raise ValueError("Invalid book")
    return dict(spread_pct=100*(ask-bid)/ask, imbalance=(b-a)/(b+a),
                microprice=(ask*b+bid*a)/(a+b), depth_lots=min(a,b)/q["lot"])


def audit_quote(q, now, c, *, stop_fraction=.20):
    from app.paper_rules import book, fresh, fees
    from app.risk_replay import plan
    if not fresh(q, now, c["max_age"]):
        return "STALE", {}
    if not book(q, now, c):
        return "DEPTH", {}
    try:
        d = depth(q)
        lot, tick, price = q["lot"], q["tick"], q["ask"]
        if not isfinite(tick) or tick <= 0 or int(lot) != lot or lot <= 0:
            return "SPEC", {}
        if d["spread_pct"] > c["spread_pct"] or q["bid"] <= .5:
            return "SPREAD", d
        levels = plan(price, tick, lot, c["capital"], c["risk_pct"], weekly=True,
                      max_lots=1, debit_cap=True, stop_fraction=stop_fraction)
        if not levels:
            return "LOT_BUDGET", d
        d.update(levels)
        cost = (levels["buy"]-q["bid"]+.5)*lot + fees(levels["buy"], q["bid"], lot)
        d["cost_pct"] = 100*cost/(price*lot)
        if cost > .03*price*lot:
            return "ROUND_TRIP_COST", d
        return None, d
    except (ArithmeticError, TypeError, ValueError):
        return "INVALID_BOOK", {}
