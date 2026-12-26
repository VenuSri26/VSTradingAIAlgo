"""Compare fixed strategies offline with the same observed contract coverage."""
from argparse import ArgumentParser
from contextlib import closing
import json
from pathlib import Path
import sqlite3

import numpy as np

from app.opening_range import OPENING_RANGE_PRESETS
from app.option_opening_range import LIQUID_BAR_CLOSE, replay
from app.research_archive import ingest
from app.research_models import benchmark
from app.research_regime import describe
from app.option_opening_range import _frame


def drawdown(pnl):
    curve = np.cumsum([0, *pnl])
    return float((np.maximum.accumulate(curve) - curve).max())


def metrics(rows):
    fills = [r for r in rows if r["status"] == "REPLAYED"]
    wins = [r["net_inr"] for r in fills if r["net_inr"] > 0]
    losses = [r["net_inr"] for r in fills if r["net_inr"] < 0]
    pnl = np.array([r.get("net_inr", 0) for r in rows], dtype=float)
    n = len(fills)
    peak_loss = streak = 0
    buckets = {}
    regimes = {}
    for row in fills:
        regime = row.get("regime", {}).get("trend", "UNCERTAIN")
        group = regimes.setdefault(regime, {"trades": 0, "net": 0})
        group["trades"] += 1
        group["net"] = round(group["net"] + row["net_inr"], 2)
        streak = streak + 1 if row["net_inr"] < 0 else 0
        peak_loss = max(peak_loss, streak)
        for label in (row["session_date"][:7], row["side"], row["exit_trigger"]):
            buckets[label] = round(buckets.get(label, 0) + row["net_inr"], 2)
    costs = sum(r["slippage_inr"] + r["total_fees_inr"] for r in fills)
    result = dict(sessions=len(rows), trades=n, wins=len(wins), losses=len(losses),
                  gross_profit=round(sum(wins), 2), gross_loss=round(sum(losses), 2),
                  net=round(float(pnl.sum()), 2), drawdown=round(drawdown(pnl), 2),
                  max_loss_streak=peak_loss, breakdown=buckets, regimes=regimes,
                  double_cost_net=round(float(pnl.sum()) - costs, 2))
    if n:
        probability = len(wins) / n
        z = 1.96
        midpoint = probability + z*z / (2*n)
        radius = z * ((probability * (1-probability) + z*z/(4*n)) / n) ** 0.5
        result["win_rate_ci95_pct"] = [round(100 * (midpoint + sign*radius) / (1+z*z/n), 2)
                                       for sign in (-1, 1)]
        result["win_rate_pct"] = round(probability * 100, 2)
        result["expectancy"] = round(result["net"] / n, 2)
        rng = np.random.default_rng(79)
        samples = rng.choice(pnl, size=(2000, len(pnl)), replace=True)
        result["bootstrap_net_95"] = np.percentile(samples.sum(axis=1), [2.5, 97.5]).round(2).tolist()
        result["stress_drawdown_p95"] = round(float(np.percentile([drawdown(s) for s in samples], 95)), 2)
        result["average_win"] = round(sum(wins)/len(wins), 2) if wins else None
        result["average_loss"] = round(sum(losses)/len(losses), 2) if losses else None
        result["profit_factor"] = round(sum(wins)/-sum(losses), 3) if losses else None
        result["realized_rr"] = round(np.mean(wins)/-np.mean(losses), 3) if wins and losses else None
        result["recovery"] = round(result["net"]/result["drawdown"], 3) if result["drawdown"] else None
        std = pnl.std(ddof=1) if len(pnl) > 1 else 0
        downside = np.mean(np.minimum(pnl, 0)**2)**0.5
        result["session_sharpe"] = round(pnl.mean()/std, 3) if std else None
        result["session_sortino"] = round(pnl.mean()/downside, 3) if downside else None
    return result


def compare(datasets):
    results = {name: [] for name in OPENING_RANGE_PRESETS}
    dates = set()
    for data in sorted(datasets, key=lambda d: d["start"]):
        days = {r["session_date"] for r in data["sessions"]}
        if days & dates:
            raise ValueError("Overlapping research sessions")
        dates.update(days)
        frames = {r["session_date"]: _frame(r["index"]) for r in data["sessions"]}
        for name in results:
            run = replay(data, strategy=name, exit_policy=LIQUID_BAR_CLOSE, max_exit_participation=0.25)
            for row in run["sessions"]:
                if row["status"] == "REPLAYED":
                    row["regime"] = describe(frames[row["session_date"]], row["signal"]["confirmed_at"])
                results[name].append(row)
    missing = {r["session_date"] for rows in results.values() for r in rows if r["status"] == "DATA_UNAVAILABLE"}
    leaderboard = []
    for name, rows in results.items():
        rows.sort(key=lambda r: r["session_date"])
        common = [r for r in rows if r["session_date"] not in missing]
        unavailable = [r["session_date"] for r in rows if r["status"] == "DATA_UNAVAILABLE"]
        leaderboard.append({"strategy": name, "unresolved": unavailable, "common": metrics(common),
                            "observations": [{k: r[k] for k in ("session_date", "status", "regime",
                                              "net_inr", "side", "exit_trigger") if k in r} for r in rows],
                            "period_net": None if unavailable else round(sum(r.get("net_inr", 0) for r in rows), 2)})
    return {"purpose": "RESEARCH_ONLY", "decision": "NO_TRADE", "qualification": "NO QUALIFIED STRATEGY",
            "sessions": len(dates), "excluded": sorted(missing), "leaderboard": leaderboard}


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("archives", nargs="+", type=Path)
    parser.add_argument("--database", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--capital", type=float, help="Run fixed-capital premium risk replay in INR")
    parser.add_argument("--risk-pct", type=float, default=None)
    args = parser.parse_args()
    if args.risk_pct is not None and args.capital is None:
        parser.error("--risk-pct requires --capital")
    if args.output.exists():
        parser.error("Choose a new report filename")
    with closing(sqlite3.connect(args.database)) as connection:
        loaded = [ingest(connection, path) for path in args.archives]
    datasets = [data for data, _ in loaded]
    if args.capital is not None:
        from app.risk_replay import compare_risk
        report = compare_risk(datasets, args.capital, 2 if args.risk_pct is None else args.risk_pct)
    else:
        report = compare(datasets)
        report["models"] = benchmark(datasets)
    report["quality"] = [quality for _, quality in loaded]
    with args.output.open("x", encoding="utf-8") as output:
        json.dump(report, output, indent=2, allow_nan=False)


if __name__ == "__main__":
    main()
