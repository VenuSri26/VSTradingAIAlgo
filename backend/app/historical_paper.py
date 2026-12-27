"""Historical only. One weekly ORB opportunity per session, isolated paper ledger."""
import json
from pathlib import Path

import pandas as pd

from app import store
from app.config import settings
from app.market_time import IST, is_regular_nse_fo_day
from app.opening_range import BAR_DURATION, opening_range_signal
from app.paper_auto_trader import _cutoff_reached
from app.paper_clock import at
from app.paper_costs import weekly_paper_fees
from app.paper_journal import journal_csv, journal_rows
from app.paper_monitor import monitor_once
from app.paper_trade_management import ensure_management
from app.risk_replay import plan, strike_and_side
from app.risk_supervisor import evaluate_paper_entry
from app.trading_report import TradingReportService
from app.trading_report_scheduler import TradingReportScheduler
from app.weekly_replay import LOT, TICK, WINDOWS, candles

MIN_VOLUME = LOT * 4


class Reports(TradingReportService):
    def _broker_snapshot(self):
        return dict(connected=False, orders=[], trades=[], positions=[], errors=[])

    def build(self, report_type, now=None):
        report = super().build(report_type, now)
        report["safety"]["broker_access"] = "NONE"
        report["analysis"] = dict(status="HISTORICAL_PAPER", message="Archived weekly NIFTY bars only")
        return report


class Mark:
    def __init__(self, side, strike, price, stamp):
        self.side, self.strike, self.price, self.stamp = side, strike, price, stamp

    def get_option_chain(self, atm_range):
        return dict(timestamp=self.stamp.isoformat(),
                    chain={self.side: [dict(strike=self.strike, ltp=self.price)]})


def budget(price):
    return plan(float(price), TICK, LOT, settings.paper_capital, 5,
                weekly=True, debit_cap=True, max_lots=1)


def select(chain, signal, entry):
    atm, side = strike_and_side(signal)
    prior = entry - BAR_DURATION
    for step in range(21):
        strike = int(atm + (50 if side == "CE" else -50) * step)
        bars = chain.get((side, strike))
        if bars is None or prior not in bars.index or bars.at[prior, "volume"] < MIN_VOLUME:
            continue
        if budget(bars.at[prior, "close"]):
            return side, strike, bars
    return None


def monitor(side, strike, bars, entry):
    for stamp, bar in bars.loc[entry:].iterrows():
        if bar.volume < MIN_VOLUME:
            continue
        # Conservative executable mark. Never book a nonpositive price.
        mark = round(float(bar.close) - settings.paper_slippage_rupees, 2)
        if mark < TICK:
            continue
        now = (stamp + BAR_DURATION).to_pydatetime()
        with at(now):
            result = monitor_once(Mark(side, strike, mark, now), now)
        if result["action"] == "ERROR":
            raise RuntimeError(result["detail"])
        if result["action"] == "CLOSED":
            return result["status"]
    return "UNRESOLVED_EXIT"


def session(index, chain, expiry, day):
    key = "historical:" + day.date().isoformat()

    def skip(reason, setup_id=None):
        store.record_paper_automation_run("SKIPPED", reason, setup_id, cycle_key=key)
        return reason

    signal = opening_range_signal(index)[1]["signal"] if len(index) == 125 else None
    if not signal:
        with at(day.replace(hour=15, minute=30)):
            return skip("NO_SIGNAL" if len(index) == 125 else "INCOMPLETE_SPOT")
    entry = pd.Timestamp(signal["confirmed_at"]).tz_convert(IST)
    with at(entry):
        if _cutoff_reached(entry):
            return skip("ENTRY_CUTOFF")
        choice = select(chain, signal, entry)
        if choice is None:
            return skip("NO_LIQUID_AFFORDABLE_CONTRACT")
        side, strike, bars = choice
        # Entry-bar participation is an ex-post fill veto, never a strike selector.
        if entry not in bars.index or bars.at[entry, "volume"] < MIN_VOLUME:
            return skip("ENTRY_UNFILLED")
        raw = float(bars.at[entry, "open"])
        order = budget(raw)
        if not order:
            return skip("OPEN_OUTSIDE_BUDGET")
        if abs(raw + settings.paper_slippage_rupees - order["buy"]) > 1e-6:
            return skip("UNSUPPORTED_FILL")
        levels = dict(option_type=side, strike=strike, entry_low=raw, entry_high=raw,
                      stop_loss=order["stop"], target_1=order["target"],
                      target_2=order["target"], risk_reward=2)
        decision = dict(decision="BUY_" + side, grade="REPLAY", plan=levels,
                        explanation="Historical opening range breakout")
        setup_id = store.create_trade_setup(key, dict(timestamp=entry.isoformat(), expiry=expiry,
            strategy_version="historical_weekly_orb", source="HISTORICAL_PAPER", decision=decision))
        if not setup_id:
            raise RuntimeError("Invalid or duplicate historical setup")
        setup = store.review_trade_setup(setup_id, "APPROVED", "Historical simulation only")
        risk = evaluate_paper_entry(setup, raw, quantity=LOT)
        if not risk.approved:
            return skip("RISK_BLOCKED: " + ", ".join(risk.reasons), setup_id)
        trade_id = store.open_paper_trade(setup_id, LOT, raw, settings.paper_slippage_rupees)
        ensure_management(store.get_open_paper_trade())
        store.record_paper_automation_run("OPENED", "Historical breakout", setup_id, trade_id,
                                          dict(risk=risk.to_dict(), order=order, expiry=expiry), key)
    return monitor(side, strike, bars, entry)


def scheduled(scheduler, stamp):
    with at(stamp):
        result = scheduler.run_once(stamp)
        if not result["generated"] or scheduler.run_once(stamp)["generated"]:
            raise RuntimeError(str(result.get("last_error") or "Unexpected report schedule"))
        return result["report"]["summary"]


def run(folder):
    if (settings.trading_mode != "mock" or settings.live_orders_enabled
            or not settings.paper_auto_trader_enabled or not settings.paper_auto_monitor_enabled
            or not settings.trading_report_scheduler_enabled
            or Path(store.DB_PATH).resolve() != Path("data/paper.db").resolve()
            or Path(store.DB_PATH).exists()):
        raise RuntimeError("Require a fresh, isolated paper worker")
    with store.historical_connection(), weekly_paper_fees():
        _replay(folder)


def _replay(folder):
    reports = Reports("data/reports.jsonl", None)
    pre = TradingReportScheduler(reports, "PRE_MARKET", "09:00")
    post = TradingReportScheduler(reports, "POST_MARKET", "15:40")

    def load(name):
        df = pd.read_parquet(folder / (name + ".parquet"), engine="pyarrow")
        return df.loc[df.timestamp.between("2026-04-01", "2026-05-29 15:30")].drop_duplicates()

    spot = candles(load("NIFTY"))
    days = []
    for start, end in WINDOWS:
        expiry = "2026-" + end
        bars = candles(load(expiry), expiry)
        for day in pd.date_range("2026-" + start, min(expiry, "2026-05-29"), tz=IST):
            if not is_regular_nse_fo_day(day.date()):
                continue
            date = day.date().isoformat()
            scheduled(pre, day.replace(hour=9))
            options = bars.loc[bars.index.normalize() == day]
            chain = dict(tuple(options.groupby(["option_type", "strike"])))
            outcome = session(spot.loc[spot.index.normalize() == day], chain, expiry, day)
            summary = scheduled(post, day.replace(hour=15, minute=40))
            rows = journal_rows(date)
            counters = store.get_session_dict(date)
            if (counters["trades_today"] != len(rows)
                    or round(counters["daily_pnl"], 2) != summary["paper_net_pnl"]
                    or any(r["estimated_costs"] != r["cost_breakdown"]["total"]
                           or r["cost_model_version"] != "WEEKLY_ORB_V1"
                           or r["closed_at"] <= r["opened_at"] for r in rows)
                    or summary["paper_trades"] != len(rows) or summary["decision_cycles"] != 1
                    or summary["application_execution_orders"] or summary["zerodha_orders"]
                    or summary["paper_net_pnl"] != round(sum(r["net_pnl"] or 0 for r in rows), 2)
                    or any(not r["monitor_events"] or r["remaining_quantity"] for r in rows)
                    or summary["paper_open"]):
                raise RuntimeError(f"Unreconciled session {date} {outcome}")
            days.append(dict(date=date, expiry=expiry, outcome=outcome, trade=rows[0] if rows else None))
    Path("journal.csv").write_text(journal_csv(), encoding="utf-8")
    Path("result.json").write_text(json.dumps(days, allow_nan=False), encoding="utf-8")
