"""Offline comparison of recurring signals against guarded weekly-v1."""
import json
import sys
from collections import Counter
from pathlib import Path
from time import perf_counter

import pandas as pd

from app.paper_rules import policy
from app.quant_archive import generate, observe, execute
from app.quant_validation import measure
from app.weekly_filters import new_signals
from app.weekly_v2 import BAR_DURATION, MINUTE, quote, candidates, strike_and_side

BASE = {"trend","reentry"}
CHANNEL, PULLBACK = "nifty_channel","nifty_pullback"
VARIANTS = {
    "weekly-v1": BASE,
    "first": BASE | {CHANNEL,PULLBACK},
    "breakouts": BASE | {CHANNEL},
    "pullbacks": BASE | {PULLBACK},
    "both": BASE | {CHANNEL,PULLBACK},
}


def recurring(frame):
    """Rearm on a fresh edge, separated by two full bar intervals per family."""
    if (frame.index.tz is None or not frame.index.is_unique or
            not frame.index.to_series().diff().dropna().eq(BAR_DURATION).all()
            or len(frame.index.normalize().unique())!=1):
        raise ValueError("Expected a single contiguous session")
    previous = {}
    for name,s in new_signals(frame, recurring=True):
        if name not in (CHANNEL,PULLBACK) or not s:
            continue
        stamp = pd.Timestamp(s["confirmed_at"])
        if name in previous and stamp-previous[name] < 2*BAR_DURATION:
            continue
        previous[name] = stamp
        yield stamp,name,s


def select(rows, label):
    return [r.copy() for r in rows if r["strategy"] in VARIANTS[label]
            and (label!="first" or r["occurrence"]==1)]


def replay(frame,raw,expiry,lot,day):
    events = list(recurring(frame))
    events.extend((pd.Timestamp(s["confirmed_at"]),name,s)
                  for name,s in candidates(frame).items() if name in BASE and s)
    configs = {str(cap):policy(capital=cap,min_rr=2,sessions={str(day.date()):["09:15","15:30"]})
               for cap in (10000,100000)}
    studies = {(spread,cap):[] for spread in (5,10,20) for cap in configs}
    seen = Counter()
    for stamp,name,s in sorted(events):
        if stamp >= day+pd.Timedelta(hours=15,minutes=15):
            continue
        seen[name]+=1
        atm,side = strike_and_side(s)
        last = raw[(raw.timestamp==stamp-MINUTE)&(raw.option_type==side)]
        by = {int(b.strike):b for b in last.itertuples()}
        strikes = [atm+i*(50 if side=="CE" else -50) for i in range(21)]
        history = frame[frame.index+BAR_DURATION<=stamp]
        from app.research_regime import describe
        regime = describe(history,stamp)
        for spread in (5,10,20):
            quotes = {str(k):quote(by[k],side,k,expiry,lot,stamp,spread) for k in strikes if k in by}
            for cap,cfg in configs.items():
                r = observe(history,stamp,name,s,quotes,cfg,"HISTORICAL_MINUTE_PROXY",True,regime=regime)
                r.update(occurrence=seen[name],version="weekly-v1" if name in BASE else "recurring-1")
                studies[spread,cap].append(r)
    return {f"{spread}/{cap}":{label:execute(frame,raw,expiry,lot,day,int(cap),spread,True,
                    configs[cap],select(rows,label)) for label in VARIANTS}
            for (spread,cap),rows in studies.items()}


def summarize(days, variants=VARIANTS):
    cases = {}
    for key in next(iter(days.values())):
        excluded = [d for d,v in days.items() if any(r["status"]=="UNRESOLVED"
                    for group in v[key].values() for r in group)]
        results = {}
        for label in variants:
            groups = [days[d][key][label] for d in sorted(days) if d not in excluded]
            rows = [r for g in groups for r in g]
            fills = [r for r in rows if r["status"]=="CLOSED"]
            pnl = [sum(r["net"] for r in g if r["status"]=="CLOSED") for g in groups]
            metrics = measure(fills,pnl,trials=15)
            metrics.update(events=len(rows),repeat_events=sum(r["occurrence"]>1 for r in rows),
                repeats=sum(r["occurrence"]>1 for r in fills),
                repeat_net=round(sum(r["net"] for r in fills if r["occurrence"]>1),2),
                blocks=Counter(r.get("block",r["status"]) for r in rows),
                rejects=sum((Counter(r["rejected"]) for r in rows),Counter()),
                by_strategy=Counter(r["strategy"] for r in fills),fills=fills)
            results[label] = metrics
        cases[key] = dict(excluded=excluded,results=results)
    return cases


def run(folder):
    start = perf_counter()
    data = generate(folder,day_runner=replay)
    report = dict(mode="RESEARCH_ONLY",version="recurring-1",hashes=data["hashes"],
                  missing=data["missing"],cases=summarize(data["days"]),seconds=round(perf_counter()-start,2))
    temp = folder/"recurring-report.tmp"
    temp.write_text(json.dumps(report,allow_nan=False,default=str),encoding="utf8")
    temp.replace(folder/"recurring-report.json")
    return report


if __name__=="__main__":
    print(run(Path(sys.argv[1]))["seconds"])
