"""Frozen research-only NIFTY weekly reentry comparison for Sep–Dec 2025."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import pandas as pd

from app import band_stress
from app.market_time import IST
from app.research_regime import describe
from app.risk_replay import leaderboard
from app.weekly_filters import new_signals, POLICY
from app.weekly_replay import BAR_DURATION, candles, weekly_trade

LOT = 75
EXPIRIES = ("09-02", "09-09", "09-16", "09-23", "10-07", "10-14", "11-04",
            "11-11", "11-18", "12-02", "12-09", "12-16", "12-23")
CONTROL = "nifty_band_reentry"
GATES = {"base": (), "regime": ("trend",), "rsi": ("rsi",), "volatility": ("volatility",),
         "combined": ("trend", "rsi", "volatility")}


def wilder_rsi(close):
    delta = close.diff().dropna()
    if len(delta) < 14:
        raise ValueError("RSI requires 14 changes")
    gains = delta.clip(lower=0)
    losses = -delta.clip(upper=0)
    gain, loss = gains.iloc[:14].mean(), losses.iloc[:14].mean()
    for up, down in zip(gains.iloc[14:], losses.iloc[14:]):
        gain, loss = (13 * gain + up) / 14, (13 * loss + down) / 14
    return float(100 * gain / (gain + loss)) if gain + loss else 50.


def evidence(frame, signal):
    stamp = pd.Timestamp(signal["confirmed_at"])
    closes = frame.loc[frame.index + BAR_DURATION <= stamp, "close"]
    previous, current = wilder_rsi(closes.iloc[:-1]), wilder_rsi(closes)
    regime = describe(frame, stamp)
    checks = dict(trend=regime["trend"] in ("SIDEWAYS", "WEAK_BULLISH", "WEAK_BEARISH"),
                  rsi=(previous <= 40 and current > previous if signal["side"] == "LONG"
                       else previous >= 60 and current < previous),
                  volatility=regime["volatility"] == "NORMAL")
    return dict(regime=regime, prior_rsi=round(previous, 3), rsi=round(current, 3), checks=checks)


def variants(index, chain, expiry, capital):
    if len(index) != 125 or not chain:
        return {k: dict(status="DATA_UNAVAILABLE", reason="INCOMPLETE_SESSION") for k in GATES}
    signal = dict(new_signals(index))[CONTROL]
    if not signal:
        return {k: dict(status="NO_SIGNAL") for k in GATES}
    info = evidence(index, signal)
    # Only the first reentry is eligible. No later signal or strike retry after a veto.
    rows = {}
    for variant, required in GATES.items():
        blocked = [key.upper() for key in required if not info["checks"][key]]
        if blocked:
            row = dict(status="FILTERED", reason="+".join(blocked))
        else:
            row = weekly_trade(chain, expiry, CONTROL, signal, capital, 5, filtered=True, lot=LOT)
        rows[variant] = dict(row, **info, confirmed_at=signal["confirmed_at"])
    return rows


def run(folder, extension=False):
    digests, duplicates = {}, {}

    def load(name, start, end):
        path = folder / (name + ".parquet")
        digests[path.name] = sha256(path.read_bytes()).hexdigest()
        data = pd.read_parquet(path, engine="pyarrow")
        sample = data.loc[(data.timestamp >= start) & (data.timestamp < end + pd.Timedelta(days=1))]
        duplicates[name] = int(sample.duplicated().sum())
        return candles(sample.drop_duplicates(), None if name == "NIFTY" else name, lot=LOT)

    suffixes = band_stress.EXPIRIES if extension else EXPIRIES
    first = pd.Timestamp("2025-01-01" if extension else "2025-09-01", tz=IST)
    gates = {k: GATES[k] for k in ("base", "rsi")} if extension else GATES
    index = load("NIFTY", first, pd.Timestamp("2025-" + suffixes[-1], tz=IST))
    books = {capital: {CONTROL + "_" + key: [] for key in gates} for capital in (10000, 100000)}
    dates = set()
    for suffix in suffixes:
        expiry = "2025-" + suffix
        end = pd.Timestamp(expiry, tz=IST)
        start = max(first, end - pd.Timedelta(days=6))
        # Shifted Wednesday expiries start after the previous Thursday.
        if extension and suffix in ("04-09", "04-30"):
            start += pd.Timedelta(days=1)
        options = load(expiry, start, end)
        for day in pd.bdate_range(start, end):
            key = day.date().isoformat()
            if key in ("2025-10-02", "2025-11-05") or key in band_stress.HOLIDAYS:
                continue
            if key in dates:
                raise ValueError("Overlapping expiries")
            dates.add(key)
            frame = index.loc[index.index.normalize() == day]
            subset = options.loc[options.index.normalize() == day]
            chain = dict(iter(subset.groupby(["option_type", "strike"])))
            for capital, book in books.items():
                for name, row in variants(frame, chain, expiry, capital).items():
                    if name not in gates:
                        continue
                    if extension:
                        row["contract_expiry"] = expiry
                    if row.get("debit_reserve", 0) > .05 * capital or row.get("net_inr", 0) < -.05 * capital:
                        raise ValueError("Budget breach")
                    book[CONTROL + "_" + name].append(dict(row, session_date=key, expiry_day=key == expiry))
    for capital, book in books.items():
        report = leaderboard(book, dates, capital, 5, shared_control=CONTROL + "_base")
        report["risk"].update(weekly=True, debit_cap=True, lot_size=LOT)
        report.update(study="band_2025", screens=POLICY, source_sha256=digests,
                      exact_duplicates_removed=duplicates, gates=gates,
                      source="https://huggingface.co/datasets/thetrademarkk/india-index-options-1m",
                      license="CC BY-NC 4.0, educational use")
        if extension:
            report["study"] = "rsi_early_2025"
            report["diagnostics"] = band_stress.diagnostics(report)
        yield capital, report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--rsi-extension", action="store_true")
    parser.add_argument("--prefix", type=Path, required=True)
    args = parser.parse_args()
    for capital, report in run(args.folder, args.rsi_extension):
        with Path(f"{args.prefix}-{capital}.json").open("x", encoding="utf8") as out:
            json.dump(report, out, indent=2, allow_nan=False)
        print(capital, report["sessions"], report["excluded"], report["exact_duplicates_removed"])
        for item in report["leaderboard"]:
            m = item["paired"]
            print(item["strategy"], *(m.get(k) for k in ("trades", "wins", "net", "drawdown",
                  "double_cost_net", "bootstrap_net_95")), item["reasons"])
