"""Offline long option competition. All signals observed before next-bar execution."""
from collections import Counter
from datetime import date
from math import isfinite

import pandas as pd

from app.competition import metrics
from app.data_sources.base import DataUnavailable
from app.market_time import IST
from app.opening_range import BAR_DURATION, OPENING_RANGE_PRESETS, opening_range_signal
from app.option_contract import OptionContract
from app.option_opening_range import _exit_cutoff, _fees, _fill_price, _frame, strike_and_side

STRATEGIES = (*OPENING_RANGE_PRESETS, "nifty_ema_cross", "nifty_failed_breakout",
              "nifty_premium_breakout")


def signals(frame):
    for name in OPENING_RANGE_PRESETS:
        yield name, opening_range_signal(frame, name)[1]["signal"]
    close = frame.close
    fast = close.ewm(span=5, adjust=False).mean()
    slow = close.ewm(span=13, adjust=False).mean()
    upper, lower = frame.high.iloc[:5].max(), frame.low.iloc[:5].min()
    inside = close.between(lower, upper)
    for name, up, down, start in (
        ("nifty_ema_cross", (fast > slow) & (fast.shift() <= slow.shift()),
         (fast < slow) & (fast.shift() >= slow.shift()), 13),
        ("nifty_failed_breakout", inside & (close.shift() < lower),
         inside & (close.shift() > upper), 6),
    ):
        hits = frame.index[(up | down) & (frame.index >= frame.index[start])]
        signal = None
        if len(hits):
            t = hits[0]
            signal = dict(side="LONG" if up[t] else "SHORT", reference_price=float(close[t]),
                          confirmed_at=(t + BAR_DURATION).tz_convert(IST).isoformat())
        yield name, signal
    # Require the exact ATM premium to confirm the first index breakout.
    yield "nifty_premium_breakout", opening_range_signal(frame)[1]["signal"]


def plan(raw, tick, lot, capital, risk_pct, *, weekly=False, max_lots=None, debit_cap=False, stop_fraction=.20):
    if not (isfinite(capital) and 0 < capital <= 1e9 and 1 <= risk_pct <= (5 if weekly else 2)):
        raise ValueError("Invalid research capital or risk")
    buy = _fill_price(raw, tick, buying=True)
    if not .05 <= stop_fraction <= .20:
        raise ValueError("Invalid research stop")
    stop = round(buy * (1-stop_fraction), 8)
    try:
        stopped = _fill_price(stop, tick, buying=False)
    except DataUnavailable:
        return None

    def net(price, qty):
        return round((price - buy) * qty - sum(_fees(buy, price, qty).values()), 2)

    budget = round(capital * risk_pct / 100, 2)
    low, high = 0, int(capital * 0.8 / (lot * buy))
    if max_lots is not None:
        high = min(high, max_lots)
    while low < high:
        mid = (low + high + 1) // 2
        qty = mid * lot
        fees = sum(_fees(buy, stopped, qty).values())
        debit_ok = not debit_cap or buy * qty + sum(_fees(buy, buy, qty).values()) <= budget
        if debit_ok and -net(stopped, qty) <= budget and buy * qty + fees <= capital * 0.8:
            low = mid
        else:
            high = mid - 1
    if not low:
        return None
    qty = low * lot
    loss = -net(stopped, qty)
    target = buy + 2 * loss / qty
    for _ in range(12):
        shortfall = 2 * loss - net(_fill_price(target, tick, buying=False), qty)
        if shortfall <= 0:
            return dict(quantity=qty, lots=low, planned_risk=loss, budget=budget,
                        buy=buy, stop=stop, target=target,
                        debit_reserve=round(buy * qty + sum(_fees(buy, buy, qty).values()), 2))
        target = round(target + shortfall / qty + tick, 8)
    raise ValueError("Unable to form a net 2R target")


def simulate(record, expiry, name, signal, capital, risk_pct):
    if signal is None:
        return dict(status="NO_SIGNAL")
    entry = pd.Timestamp(signal["confirmed_at"])
    cutoff = _exit_cutoff(entry)
    if entry >= cutoff:
        return dict(status="NO_FILL")
    strike, side = strike_and_side(signal)
    row = dict(side=side, strike=strike, entry_at=entry.isoformat(), expiry=expiry,
               status="DATA_UNAVAILABLE")
    if not record.get("option"):
        return dict(row, reason="NO_CONTRACT")
    contract = OptionContract.from_dict(record["contract"])
    if (contract.expiry, contract.strike, contract.side) != (date.fromisoformat(expiry), strike, side):
        return dict(row, reason="CONTRACT_MISMATCH")
    return execute(row, _frame(record["option"]), entry, cutoff, name, capital, risk_pct,
                   float(record["tick_size"]), contract.lot_size)


def execute(row, option, entry, cutoff, name, capital, risk_pct, tick, lot, *, weekly_lots=None, debit_cap=False):
    if name == "nifty_premium_breakout":
        prior = option.reindex(pd.date_range(end=entry - BAR_DURATION, periods=6, freq=BAR_DURATION))
        if prior.close.isna().any() or (prior.volume <= 0).any():
            return dict(row, reason="NO_PREMIUM_HISTORY")
        if prior.close.iloc[-1] <= prior.high.iloc[:-1].max():
            return dict(row, status="NO_SIGNAL")
    if entry not in option.index:
        return dict(row, reason="ENTRY_BAR_MISSING")
    raw = float(option.at[entry, "open"])
    order = plan(raw, tick, lot, capital, risk_pct, weekly=weekly_lots is not None, max_lots=weekly_lots, debit_cap=debit_cap)
    if not order:
        return dict(row, status="RISK_REJECTED")
    row.update(order)
    qty = order["quantity"]
    if option.at[entry, "volume"] < qty * 4:
        return dict(row, reason="ENTRY_VOLUME")
    # Missing bars before a trigger may hide a stop. Never bridge the gap.
    requested = cutoff
    trigger = "EOD_CUTOFF"
    for t in pd.date_range(entry, cutoff, freq=BAR_DURATION):
        if t + BAR_DURATION > cutoff:
            break
        if t not in option.index:
            return dict(row, reason="PATH_GAP")
        bar = option.loc[t]
        if bar.volume <= 0:
            continue
        if bar.low <= order["stop"] or bar.high >= order["target"]:
            trigger = "STOP_LOSS" if bar.low <= order["stop"] else "TARGET"
            requested = t + BAR_DURATION
            break
    eligible = option.loc[(option.index >= requested) & (option.volume >= qty * 4)]
    if eligible.empty:
        return dict(row, reason="EXIT_VOLUME_OR_MISSING")
    candle = eligible.index[0]
    raw_sell = float(eligible.close.iloc[0])
    try:
        sell = _fill_price(raw_sell, tick, buying=False)
    except DataUnavailable:
        return dict(row, reason="INVALID_EXIT")
    fees = round(sum(_fees(order["buy"], sell, qty).values()), 2)
    pnl = round((sell - order["buy"]) * qty - fees, 2)
    return dict(row, status="REPLAYED", exit_trigger=trigger, total_fees_inr=fees,
                slippage_inr=round((order["buy"] - raw + raw_sell - sell) * qty, 2),
                exit_at=(candle + BAR_DURATION).isoformat(), sell=sell, net_inr=pnl,
                realized_r=round(pnl / order["planned_risk"], 4), budget_breach=pnl < -order["budget"])


def summarize(rows, capital):
    result = metrics(rows)
    fills = [r for r in rows if r["status"] == "REPLAYED"]
    result.update(filtered=sum(r["status"] == "FILTERED" for r in rows),
                  risk_rejected=sum(r["status"] == "RISK_REJECTED" for r in rows),
                  budget_breaches=sum(r["budget_breach"] for r in fills),
                  net_r=round(sum(r["realized_r"] for r in fills), 3) if fills else None,
                  drawdown_pct_initial=round(100 * result["drawdown"] / capital, 3))
    return result


def compare_risk(datasets, capital, risk_pct=2):
    if not (isfinite(capital) and 0 < capital <= 1e9 and 1 <= risk_pct <= 2):
        raise ValueError("Invalid research capital or risk")
    results = {name: [] for name in STRATEGIES}
    dates = set()
    for data in datasets:
        for record in data["sessions"]:
            day = record["session_date"]
            if day in dates:
                raise ValueError("Overlapping sessions")
            dates.add(day)
            for name, signal in signals(_frame(record["index"])):
                row = simulate(record, data["expiry"], name, signal, capital, risk_pct)
                results[name].append(dict(row, session_date=day))
    return leaderboard(results, dates, capital, risk_pct)


def leaderboard(results, dates, capital, risk_pct, *, shared_control=None):
    missing = {name: {r["session_date"] for r in rows if r["status"] == "DATA_UNAVAILABLE"}
               for name, rows in results.items()}
    excluded = set.union(*missing.values())
    board = []
    for name, rows in results.items():
        rows.sort(key=lambda r: r["session_date"])
        if shared_control is not None:
            control, matched = shared_control, excluded
        else:
            control = name.removesuffix("_filtered")
            if control + "_filtered" not in results:
                control = STRATEGIES[0]
            matched = missing[name] | missing[control] | missing.get(control + "_filtered", set())
        def subset(series, omit):
            return summarize([r for r in series if r["session_date"] not in omit], capital)
        board.append(dict(strategy=name, observations=rows, unresolved=sorted(missing[name]),
                          reasons=dict(Counter(r["reason"] for r in rows if "reason" in r)),
                          common=subset(rows, excluded), covered=subset(rows, missing[name]),
                          paired=subset(rows, matched), baseline=subset(results[control], matched), control=control,
                          period_net=None if missing[name] else subset(rows, set())["net"]))
    return dict(purpose="RESEARCH_ONLY", decision="NO_TRADE", qualification="NO QUALIFIED STRATEGY",
                sessions=len(dates), excluded=sorted(excluded), leaderboard=board,
                risk=dict(capital=capital, risk_pct=risk_pct, stop_pct=20, minimum_net_rr=2,
                          participation_pct=25, utilization_pct=80, sizing="FIXED_DAILY_CAPITAL"))
