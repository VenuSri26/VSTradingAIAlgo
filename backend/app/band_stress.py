"""Descriptive matched-session diagnostics for the frozen RSI rule."""
from collections import Counter, defaultdict
from datetime import date

import numpy as np

EXPIRIES = ("01-02", "01-09", "01-16", "01-23", "02-06", "02-13", "02-20",
            "03-06", "03-13", "03-20", "04-03", "04-09", "04-17", "04-30",
            "05-08", "05-15", "05-22", "06-05", "06-12", "06-19", "07-03",
            "07-10", "07-17", "07-24", "08-07", "08-14", "08-21")
HOLIDAYS = {"2025-" + day for day in ("02-26", "03-14", "03-31", "04-10", "04-14",
                                       "04-18", "05-01", "08-15", "08-27")}


def totals(rows):
    fills = [r for r in rows if r["status"] == "REPLAYED"]
    pnl = sum(r["net_inr"] for r in fills)
    costs = sum(r["slippage_inr"] + r["total_fees_inr"] for r in fills)
    return dict(sessions=len(rows), trades=len(fills), wins=sum(r["net_inr"] > 0 for r in fills),
                net=round(pnl, 2), costs=round(costs, 2), stress_150=round(pnl - costs / 2, 2),
                stress_200=round(pnl - costs, 2))


def diagnostics(report):
    by_name = {row["strategy"]: row for row in report["leaderboard"]}
    control = by_name["nifty_band_reentry_base"]["observations"]
    rsi = by_name["nifty_band_reentry_rsi"]["observations"]
    baseline = {r["session_date"]: r.get("net_inr", 0) for r in control}
    groups = defaultdict(lambda: defaultdict(list))
    weeks = defaultdict(lambda: np.zeros(2))
    statuses = Counter()
    for row in rsi:
        day = row["session_date"]
        if day in report["excluded"]:
            continue
        statuses[row.get("reason", row["status"])] += 1
        expiry = row["contract_expiry"]
        dte = (date.fromisoformat(expiry) - date.fromisoformat(day)).days
        regime = row.get("regime", {})
        for group, key in (("trend", regime.get("trend", "UNKNOWN")),
                           ("volatility", regime.get("volatility", "UNKNOWN")),
                           ("expiry", expiry), ("month", day[:7]),
                           ("days_to_expiry", "0" if not dte else "1" if dte == 1 else "2+")):
            groups[group][key].append(row)
        pnl = row.get("net_inr", 0)
        weeks[expiry] += (pnl, pnl - baseline[day])
    result = {group: {k: totals(v) for k, v in sorted(parts.items())} for group, parts in groups.items()}
    result["decisions"] = dict(statuses)
    if weeks:
        # Resample expiry clusters together, preserving both strategies on the same dates.
        pairs = np.array(list(weeks.values()))
        idx = np.random.default_rng(79).integers(len(pairs), size=(10000, len(pairs)))
        ranges = np.percentile(pairs[idx].sum(axis=1), [2.5, 97.5], axis=0)
        result.update(net_interval=ranges[:, 0].round(2).tolist(),
                      delta_interval=ranges[:, 1].round(2).tolist())
    return result
