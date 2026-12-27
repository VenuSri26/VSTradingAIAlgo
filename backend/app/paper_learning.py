"""Chronological journal diagnostics and an approval-only score challenger."""
from collections import defaultdict
from statistics import mean


def metrics(rows):
    pnl = [r["net"] for r in rows]
    curve = peak = drawdown = 0
    for x in pnl:
        curve += x
        peak = max(peak,curve)
        drawdown = max(drawdown,peak-curve)
    def avg(values):
        return round(mean(values),2) if values else None
    return dict(n=len(rows), net=round(sum(pnl),2), expectancy=avg(pnl),
                drawdown=round(drawdown,2), avg_win=avg([x for x in pnl if x>0]),
                avg_loss=avg([x for x in pnl if x<0]))


def breakdown(rows):
    groups = defaultdict(list)
    for row in sorted(rows,key=lambda r:r["closed"]):
        for field in ("strategy","symbol","condition","version"):
            groups[field+" / "+row[field]].append(row)
        groups["hour / "+row["opened"][11:13]+":00"].append(row)
    return {k:metrics(v) for k,v in groups.items()}


def evaluate(rows, state, minimum):
    # A fixed threshold increase is evaluated only on later trading dates.
    baseline = state["version"]
    threshold = state["score"]+5
    records = sorted([r for r in rows if r["version"]==baseline],key=lambda r:r["closed"])
    days = sorted({r["opened"][:10] for r in records})
    boundary = days[len(days)//2] if len(days)>1 else "9999"
    train = [r for r in records if r["closed"][:10] < boundary]
    test = [r for r in records if r["opened"][:10] >= boundary]
    kept = [r for r in test if r["score"] >= threshold]
    control, challenger = metrics(test), metrics(kept)
    valid = (min(len(train),len(kept)) >= minimum and threshold <= 100 and
             challenger["net"] > max(0,control["net"]) and
             challenger["expectancy"] > control["expectancy"] and
             challenger["drawdown"] <= control["drawdown"])
    return dict(version=baseline+"-plus5",parent=baseline,score=threshold,minimum=minimum,
                train=metrics(train),test_from=boundary,baseline=control,candidate=challenger,
                through=records[-1]["closed"] if records else None, validated=valid,
                reason="Test a stricter score floor to remove low-conviction entries. Fixed recorded fills and costs.")
