"""Frozen Pullback v2, offline only. No broker or ledger access."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import sys

import pandas as pd

from app.market_time import IST, is_regular_nse_fo_day
from app.paper_rules import policy, strike_and_side
from app.quant_archive import generate, observe, execute
from app.quant_recurring import recurring, BASE, PULLBACK, summarize
from app.research_regime import describe
from app.weekly_v2 import BAR_DURATION, MINUTE, candidates, quote, windows

VERSION = "pullback-v2.0"
MONTHS = ("2025-03-27","2025-04-24","2025-05-29","2025-06-26","2025-07-31",
          "2025-08-28","2025-09-30","2025-10-28","2025-11-25","2025-12-30",
          "2026-01-27","2026-02-24","2026-03-30","2026-04-28","2026-05-26")
LATER = ("2026-06-09","2026-07-07")
ARMS = {"weekly-v1":BASE, "pullback-v2":{VERSION}, "combined":BASE | {VERSION},
        "unfiltered":{PULLBACK}}


def holdout(expiries):
    used = {day for _,_,dates in windows() for day in dates}
    for expiry in expiries:
        end = pd.Timestamp(expiry,tz=IST)
        start = end-pd.Timedelta(days=5 if expiry=="2026-03-30" else 6)
        days = [d for d in pd.bdate_range(start,end)
                if (d.year==2025 or is_regular_nse_fo_day(d.date()))]
        if used.intersection(days):
            raise ValueError("Holdout overlap")
        used.update(days)
        yield expiry,75 if end.year==2025 else 65,days


def index_gate(regime,side):
    sign = 1 if side=="CE" else -1
    if regime.get("bars")!=20 or not sign*regime.get("efficiency",0)>=.25:
        return "TREND"
    if not 5 < regime.get("atr_bps",0) < 15:
        return "VOLATILITY"


def option_gate(bars,stamp,lot):
    # No interpolation of missing trades or use of the signal minute.
    start = stamp.normalize()+pd.Timedelta(hours=9,minutes=15)
    prior = bars.loc[(bars.index>=start)&(bars.index<stamp)]
    expected = pd.date_range(start,stamp,freq=MINUTE,inclusive="left")
    if len(prior)<3 or not prior.index.tz_convert(stamp.tz).equals(expected):
        return "INCOMPLETE_VWAP",{}
    if not (prior.volume.tail(3)>=8*lot).all():
        return "LIQUIDITY",{}
    typical = (prior.high+prior.low+prior.close)/3
    vwap = float((typical*prior.volume).sum()/prior.volume.sum())
    evidence = dict(option_vwap=vwap,last_close=float(prior.close.iloc[-1]),
                    min_lots_3m=int(prior.volume.tail(3).min()//lot))
    return (None if evidence["last_close"]>vwap else "VWAP"),evidence


def replay(frame,raw,expiry,lot,day):
    events = [(t,n,s) for t,n,s in recurring(frame) if n==PULLBACK]
    events += [(pd.Timestamp(s["confirmed_at"]),n,s) for n,s in candidates(frame).items()
               if n in BASE and s]
    configs = {cap:policy(capital=cap,min_rr=2,sessions={str(day.date()):["09:15","15:30"]})
               for cap in (10000,100000)}
    studies = {(spread,cap):[] for spread in (5,10,20) for cap in configs}
    seen = Counter()
    contracts = {(s,k):b.set_index("timestamp") for (s,k),b in raw.groupby(["option_type","strike"])}
    for stamp,name,sig in sorted(events):
        if stamp>=day+pd.Timedelta(hours=15,minutes=15):
            continue
        seen[name]+=1
        atm,side = strike_and_side(sig)
        history = frame[frame.index+BAR_DURATION<=stamp]
        regime = describe(history,stamp)
        block = index_gate(regime,side)
        by = {int(b.strike):b for b in raw[(raw.timestamp==stamp-MINUTE)&(raw.option_type==side)].itertuples()
              if 0 <= (b.strike-atm)*(1 if side=="CE" else -1) <= 1000}
        evidence, rejects = {},Counter()
        if name==PULLBACK and not block:
            for k in by:
                reason,values = option_gate(contracts[side,k],stamp,lot)
                if reason:
                    rejects[reason]+=1
                else:
                    evidence[k]=values
        for (spread,cap),rows in studies.items():
            quotes = {str(k):quote(b,side,k,expiry,lot,stamp,spread) for k,b in by.items()}
            for strategy in ([name,VERSION] if name==PULLBACK else [name]):
                filtered = strategy==VERSION
                if filtered and block:
                    row = dict(status="SCREENED",block=block,rejected={},signal_at=stamp.isoformat(),strategy=strategy)
                else:
                    valid = {str(k):quotes[str(k)] for k in evidence} if filtered else quotes
                    row = observe(history,stamp,strategy,sig,valid,configs[cap],"HISTORICAL_MINUTE_PROXY",True,regime=regime)
                    if filtered:
                        row["rejected"].update(rejects)
                        if by and not valid:
                            row["block"]="OPTION_FILTER"
                        if "strike" in row:
                            row.update(evidence[row["strike"]])
                row.update(occurrence=seen[name],version="weekly-v1" if name in BASE else strategy)
                rows.append(row)
    return {f"{spread}/{cap}":{arm:execute(frame,raw,expiry,lot,day,cap,spread,True,configs[cap],
               [r.copy() for r in rows if r["strategy"] in strategies])
               for arm,strategies in ARMS.items()} for (spread,cap),rows in studies.items()}


def run(folder):
    report = dict(version=VERSION,mode="RESEARCH_ONLY",code=sha256(Path(__file__).read_bytes()).hexdigest())
    for cohort,expiries in (("month_end",MONTHS),("later_weekly",LATER)):
        data = generate(folder,calendar=list(holdout(expiries)),day_runner=replay)
        days = data["days"]
        report[cohort] = dict(hashes=data["hashes"],missing=data["missing"],dates=sorted(days),
                              cases=summarize(days,ARMS) if days else {})
    tmp = folder/"pullback-v2.tmp"
    tmp.write_text(json.dumps(report,allow_nan=False,default=str),encoding="utf8")
    tmp.replace(folder/"pullback-v2.json")
    return report


if __name__=="__main__":
    report=run(Path(sys.argv[1]))
    for key in ("month_end","later_weekly"):
        print(key,len(report[key]["dates"]),report[key]["missing"])
