"""Educational replay of TradeMarkk's 2026 weekly NIFTY expiry files."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
import pandas as pd

from app.weekly_filters import NEW, POLICY, new_signals, screen
from app.market_time import IST, is_regular_nse_fo_day
from app.risk_replay import (STRATEGIES, BAR_DURATION, _exit_cutoff, execute, leaderboard,
                             plan, signals, strike_and_side)

# Front weekly only, excluding monthly expiry weeks. April 14 was a holiday.
WINDOWS = (("04-01", "04-07"), ("04-08", "04-13"), ("04-15", "04-21"),
           ("04-29", "05-05"), ("05-06", "05-12"), ("05-13", "05-19"),
           ("05-27", "06-02"))
EARLY = (("01-01", "01-06"), ("01-07", "01-13"), ("01-14", "01-20"),
         ("01-28", "02-03"), ("02-04", "02-10"), ("02-11", "02-17"),
         ("02-25", "03-02"), ("03-04", "03-10"), ("03-11", "03-17"), ("03-18", "03-24"))
LOT, TICK = 65, .05


def candles(raw, expiry=None, *, lot=LOT):
    keys = ["option_type", "strike"] if expiry else []
    if raw.timestamp.dt.tz is None or not raw.symbol.eq("NIFTY").all():
        raise ValueError("Require timestamped NIFTY data")
    if expiry and (not raw.expiry.astype(str).eq(expiry).all()
                   or not raw.option_type.isin(["CE", "PE"]).all()
                   or (raw.volume % lot != 0).any()):
        raise ValueError("Unexpected expiry, option side or volume units")
    df = raw.copy()
    df["timestamp"] = df.timestamp.dt.tz_convert(IST)
    df = df.set_index("timestamp").sort_index().between_time("09:15", "15:30", inclusive="left").reset_index()
    if df.duplicated(keys + ["timestamp"]).any() or not df.timestamp.eq(df.timestamp.dt.floor("min")).all():
        raise ValueError("Duplicate or misaligned minute")
    valid = (np.isfinite(df[["open", "high", "low", "close", "volume"]]).all(axis=1)
             & (df.low > 0) & (df.volume >= 0) & (df.low <= df[["open", "close"]].min(axis=1))
             & (df.high >= df[["open", "close"]].max(axis=1)))
    df = df.loc[valid].copy()
    df["bar"] = df.timestamp.dt.floor("3min")
    bars = df.groupby(keys + ["bar"], sort=False).agg(
        open=("open", "first"), high=("high", "max"), low=("low", "min"),
        close=("close", "last"), volume=("volume", "sum"), minutes=("timestamp", "size"))
    return bars[bars.minutes == 3].drop(columns="minutes").reset_index().set_index("bar").sort_index()


def weekly_trade(chain, expiry, name, signal, capital, risk, debit_cap=True, filtered=False, *, lot=LOT, max_lots=None):
    if signal is None:
        return dict(status="NO_SIGNAL")
    entry = pd.Timestamp(signal["confirmed_at"]).tz_convert(IST)
    cutoff = _exit_cutoff(entry)
    if entry >= cutoff:
        return dict(status="NO_FILL")
    atm, side = strike_and_side(signal)
    prior = entry - BAR_DURATION
    row = dict(status="DATA_UNAVAILABLE", side=side, expiry=expiry, atm=atm, entry_at=entry.isoformat())
    incomplete = False
    for step in range(21):
        strike = atm + (50 if side == "CE" else -50) * step
        option = chain.get((side, strike))
        if option is None or prior not in option.index or option.at[prior, "volume"] < lot * 4:
            incomplete = True
            continue
        premium = float(option.at[prior, "close"])
        order = plan(premium, TICK, lot, capital, risk, weekly=True, debit_cap=debit_cap, max_lots=max_lots)
        if not order:
            continue
        # Freeze the strike and upper size before observing the next open.
        row.update(strike=strike, reference_premium=premium, otm_steps=step)
        lots = min(order["lots"], int(option.at[prior, "volume"]) // (lot * 4))
        if filtered:
            # An order can be vetoed at the next opening print, never rerouted.
            if entry not in option.index:
                return dict(row, reason="ENTRY_BAR_MISSING")
            raw = float(option.at[entry, "open"])
            actual = plan(raw, TICK, lot, capital, risk, weekly=True, debit_cap=True, max_lots=lots)
            if not actual:
                return dict(row, status="RISK_REJECTED")
            checks = screen(option, entry, raw, TICK, actual["quantity"])
            row.update(checks)
            if "status" in checks:
                return row
        return execute(row, option, entry, cutoff, name, capital, risk, TICK, lot,
                       debit_cap=debit_cap, weekly_lots=lots)
    if incomplete:
        return dict(row, reason="NO_ELIGIBLE_OBSERVED_STRIKE")
    return dict(row, status="RISK_REJECTED")


def run(folder, risk, debit_cap=True, filtered=False, period="apr-may"):
    if filtered and not debit_cap:
        raise ValueError("Filtered studies require the full debit cap")
    windows = {"apr-may": WINDOWS, "jan-mar": EARLY, "jan-may": EARLY + WINDOWS}[period]
    if not 1 <= risk <= 5:
        raise ValueError("Weekly research risk must be 1–5%")
    sources = {}
    duplicates = {}

    def load(name):
        path = folder / (name + ".parquet")
        sources[path.name] = sha256(path.read_bytes()).hexdigest()
        df = pd.read_parquet(path, engine="pyarrow")
        end = "2026-05-29" if period != "jan-mar" else "2026-03-24"
        df = df.loc[df.timestamp.between("2026-" + windows[0][0], end + " 15:30")]
        duplicates[name] = int(df.duplicated().sum())
        # Identical source rows are redundant. candles still rejects conflicting keys.
        return df.drop_duplicates()

    spot = candles(load("NIFTY"))
    variants = (STRATEGIES[0], "nifty_ema_cross", *NEW)
    names = (*variants, *(s + "_filtered" for s in variants)) if filtered else STRATEGIES
    results = {c: {s: [] for s in names} for c in (10000, 100000)}
    dates = set()
    for start, end in windows:
        expiry = "2026-" + end
        bars = candles(load(expiry), expiry)
        for day in pd.date_range("2026-" + start, min(expiry, "2026-05-29"), tz=IST):
            if not is_regular_nse_fo_day(day.date()):
                continue
            key = day.date().isoformat()
            if key in dates:
                raise ValueError("Overlapping windows")
            dates.add(key)
            index = spot.loc[spot.index.normalize() == day]
            options = bars.loc[bars.index.normalize() == day]
            chain = {k: g for k, g in options.groupby(["option_type", "strike"])}
            entries = dict(signals(index)) if len(index) == 125 else {}
            if entries and filtered:
                entries.update(new_signals(index))
            for capital, strategies in results.items():
                for name in strategies:
                    if not entries or not chain:
                        row = dict(status="DATA_UNAVAILABLE", reason="SESSION_INCOMPLETE")
                    else:
                        base = name.removesuffix("_filtered")
                        row = weekly_trade(chain, expiry, base, entries[base], capital, risk, debit_cap,
                                           filtered=name != base)
                    strategies[name].append(dict(row, session_date=key, expiry_day=key == expiry))
    for capital, strategies in results.items():
        report = leaderboard(strategies, dates, capital, risk)
        report["risk"].update(weekly=True, debit_cap=debit_cap)
        if filtered:
            report["filters"] = dict(POLICY, period=period)
        report.update(source="https://huggingface.co/datasets/thetrademarkk/india-index-options-1m",
                      license="CC BY-NC 4.0, educational use", source_sha256=sources, exact_duplicates_removed=duplicates)
        yield capital, report


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--risk-pct", type=float, default=5)
    parser.add_argument("--stop-only", action="store_true", help="Diagnostic only, can exceed the risk budget")
    parser.add_argument("--filtered", action="store_true")
    parser.add_argument("--period", choices=["apr-may", "jan-mar", "jan-may"], default="apr-may")
    parser.add_argument("--prefix", type=Path, required=True)
    args = parser.parse_args()
    for amount, data in run(args.folder, args.risk_pct, not args.stop_only, args.filtered, args.period):
        with Path(f"{args.prefix}-{amount}.json").open("x", encoding="utf8") as output:
            json.dump(data, output, indent=2, allow_nan=False)
        print(amount, data["sessions"], "sessions", len(data["excluded"]), "excluded")
        for s in data["leaderboard"]:
            m = s["covered"]
            print(s["strategy"], m["trades"], m["wins"], m["net"], m["drawdown"],
                  m["budget_breaches"], m["risk_rejected"], s["reasons"])
