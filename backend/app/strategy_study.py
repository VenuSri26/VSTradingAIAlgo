"""Offline research, one lot, paired comparison with queued exit fills."""
from collections import Counter
import json
import pandas as pd
from app.market_time import IST, is_regular_nse_fo_day
from app.research_regime import describe
from app.strategy_choice import candidates
from app.weekly_replay import EARLY, WINDOWS, candles, weekly_trade


def stats(rows):
    trades = [r for r in rows if r["status"] == "REPLAYED"]
    return dict(days=len(rows), trades=len(trades), wins=sum(r["net_inr"] > 0 for r in trades),
                losses=sum(r["net_inr"] < 0 for r in trades), stops=sum(r["exit_trigger"] == "STOP_LOSS" for r in trades),
                net=round(sum(r["net_inr"] for r in trades), 2),
                breaches=sum(r["budget_breach"] for r in trades),
                missing=sum(r["status"] == "DATA_UNAVAILABLE" for r in rows))


def windows():
    from app import band_stress, band_holdout
    for suffix in band_stress.EXPIRIES + band_holdout.EXPIRIES:
        expiry = "2025-" + suffix
        end = pd.Timestamp(expiry, tz=IST)
        start = max(pd.Timestamp("2025-01-01" if suffix < "09" else "2025-09-01", tz=IST),
                    end - pd.Timedelta(days=5 if suffix in ("04-09","04-30") else 6))
        yield expiry, 75, [d for d in pd.bdate_range(start, end)
                           if str(d.date()) not in band_stress.HOLIDAYS | {"2025-10-02","2025-11-05"}]
    for start, end in EARLY + WINDOWS:
        expiry = "2026-" + end
        yield expiry, 65, [d for d in pd.date_range("2026-"+start, min(expiry,"2026-05-29"), tz=IST)
                           if is_regular_nse_fo_day(d.date())]


def study(folder, output):
    def load(name):
        df = pd.read_parquet(folder / (name + ".parquet"), engine="pyarrow")
        return df.loc[df.timestamp.between("2025-01-01", "2026-05-29 15:30")].drop_duplicates()

    spot = candles(load("NIFTY"))
    rows = []
    seen = set()
    for expiry, lot, dates in windows():
        raw = load(expiry)
        options = candles(raw.loc[raw.timestamp.between(dates[0], dates[-1]+pd.Timedelta(hours=16))], expiry, lot=lot)
        for day in dates:
            if day in seen:
                raise ValueError("Overlapping dates")
            seen.add(day)
            frame = spot.loc[spot.index.normalize() == day]
            bars = options.loc[options.index.normalize() == day]
            chain = {k:g for k,g in bars.groupby(["option_type","strike"])}
            complete = len(frame) == 125 and bool(chain)
            signals = candidates(frame) if complete else {}
            for name in ("breakout", "confirmed", "trend", "reentry", "selector", "screened", "reentry_screened"):
                signal = signals.get("selector" if name == "screened" else name.removesuffix("_screened"))
                regime = describe(frame, signal["confirmed_at"]) if signal else {}
                for capital in (10000, 100000):
                    row = weekly_trade(chain, expiry, name, signal, capital, 5, filtered=name.endswith("screened"), lot=lot,
                                       max_lots=1) if complete else dict(status="DATA_UNAVAILABLE", reason="INCOMPLETE")
                    rows.append(dict(row, lot=lot, day=str(day.date()), capital=capital, name=name, regime=regime,
                                     strategy=(signal or {}).get("strategy", name)))
    summary = []
    for cap in (10000,100000):
        account = [r for r in rows if r["capital"] == cap]
        for name in dict.fromkeys(r["name"] for r in account):
            sample = [r for r in account if r["name"] == name]
            base = [r for r in account if r["name"] == "breakout"]
            excluded = {r["day"] for r in sample + base if r["status"] == "DATA_UNAVAILABLE"}
            paired = [r for r in sample if r["day"] not in excluded]
            control = [r for r in base if r["day"] not in excluded]
            summary.append(dict(capital=cap, name=name, **stats(sample), paired=stats(paired),
                                baseline=stats(control), reasons=Counter(r.get("reason",r["status"]) for r in sample),
                                regimes={k:stats([r for r in sample if r["regime"].get("trend")==k])
                                         for k in sorted({r["regime"]["trend"] for r in sample if r["regime"]})}))
    output.write_text(json.dumps(dict(summary=summary, rows=rows), allow_nan=False, default=str), encoding="utf-8")
    for s in summary:
        print(s["capital"], s["name"], s["paired"], s["baseline"]["net"])
