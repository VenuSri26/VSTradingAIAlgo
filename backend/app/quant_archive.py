"""Bounded historical candidate study using existing desk costs and queued exits."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import time
import numpy as np
import pandas as pd

from app.quant_guard import Limits, guard, audit_quote
from app.paper_rules import policy, fees, _fill_price
from app.research_regime import describe
from app.weekly_v2 import (MINUTE, BAR_DURATION, ReplayBook, exit_trade, quote,
                           windows, candles, strike_and_side, candidates)
from app.weekly_filters import new_signals

VERSION = "quant-audit-1"


def primary(frame):
    signals = candidates(frame)
    for name, s in list(signals.items()) + list(new_signals(frame)):
        if s and name in ("trend", "reentry", "nifty_channel", "nifty_pullback"):
            yield pd.Timestamp(s["confirmed_at"]), name, s


def observe(history, stamp, name, s, quotes, config, source, strict=False, *, regime=None):
    if regime is None:
        regime = describe(history, stamp)
    atm, side = strike_and_side(s)
    reasons, choices = Counter(), []
    sign = 1 if side == "CE" else -1
    eff = regime.get("efficiency", 0.)
    quality = 1-abs(eff) if name == "reentry" else min(1, abs(eff)/.65)
    result = dict(id=f"{stamp.isoformat()}-{name}", strategy=name, signal_at=stamp.isoformat(),
                  direction="BUY "+side, condition=regime["trend"], source=source,
                  features=regime, rejected=reasons, version=VERSION, status="SCREENED",
                  expires=(stamp+pd.Timedelta(seconds=config["lifetime"])).isoformat())
    if stamp.hour*60+stamp.minute >= 915:
        return dict(result, block="SESSION_CUTOFF")
    stop_fraction = (.10 if strict=="tight" else
                     max(.10,min(.20,regime.get("atr_bps",20)/100)) if strict=="vol" else .20)
    result["stop_fraction"]=stop_fraction
    for token,q in quotes.items():
        if q.get("side") != side or not 0 <= (q["strike"]-atm)*sign <= 50*config["strikes"]:
            continue
        if q["expiry"] < str(stamp.date()):
            reasons["EXPIRY"] += 1
            continue
        issue, d = audit_quote(q, stamp, config, stop_fraction=stop_fraction)
        if issue:
            reasons[issue] += 1
            continue
        if strict and d["planned_risk"] > config["capital"]*.01:
            reasons["PLANNED_LOSS"] += 1
            continue
        sell = _fill_price(d["target"],q["tick"],buying=False)
        qty = d["quantity"]
        rr = ((sell-d["buy"])*qty-fees(d["buy"],sell,qty))/d["planned_risk"]
        score = round(35*quality+20*min(d["depth_lots"]/5,1)+20*(1-d["spread_pct"]/config["spread_pct"])
                      +25*min(rr/2,1),2)
        if score < config["min_score"] or rr < config["min_rr"]:
            reasons["SCORE_OR_RR"] += 1
            continue
        choices.append(dict(token=token, symbol=q["symbol"], strike=q["strike"], tick=q["tick"],
                            quantity=qty, score=score, contract_expiry=q["expiry"], entry=q["ask"],
                            risk=d["planned_risk"], planned_fill=d["buy"], rr=rr, stop=d["stop"],
                            target=d["target"], liquidity=d, observed=stamp.isoformat()))
    if not choices:
        return dict(result, block="NO_ELIGIBLE_CONTRACT" if reasons else "NO_QUOTE")
    return dict(result, **max(choices,key=lambda x:x["score"]), status="PENDING")


def simulate(frame, raw, expiry, lot, day, capital, spread, extra, strict, events):
    cfg = policy(capital=capital, sessions={str(day.date()):["09:15","15:30"]})
    rows = []
    for stamp,name,s,quotes in events:
        if not extra and name.startswith("nifty_"):
            continue
        history = frame[frame.index+BAR_DURATION <= stamp]
        r = observe(history,stamp,name,s,quotes,cfg,"HISTORICAL_MINUTE_PROXY",strict)
        rows.append(r)
    return execute(frame,raw,expiry,lot,day,capital,spread,strict,cfg,rows)


def execute(frame,raw,expiry,lot,day,capital,spread,strict,cfg,rows):
    book = ReplayBook(cfg,day)
    book.limits = Limits() if strict else None
    rows.sort(key=lambda r:(r["signal_at"],-r.get("score",0),r["strategy"]))
    for r in rows:
        if r["status"] != "PENDING":
            continue
        stamp = pd.Timestamp(r["signal_at"])
        if any(x["status"]=="UNRESOLVED" or pd.Timestamp(x["closed"])>stamp for x in book.rows.values()):
            r.update(status="BLOCKED", block="POSITION_LIMIT")
            continue
        if strict:
            issue = guard(Limits(),capital,r["entry"],r["risk"],r["rr"],book.rows.values(),stamp)
            if issue:
                r.update(status="BLOCKED",block=issue)
                continue
        side = r["direction"][-2:]
        option = raw[(raw.option_type==side)&(raw.strike==r["strike"])].set_index("timestamp")
        if stamp not in option.index:
            r.update(status="UNRESOLVED",issue="missing_entry_minute")
            continue
        bar = option.loc[stamp]
        if bar.volume < 4*lot:
            r.update(status="THIN_ENTRY")
            continue
        book.now = stamp+MINUTE
        r["entry_mid"] = float(bar.close)
        book.enter(r,quote(bar,side,r["strike"],expiry,lot,book.now,spread))
        if r["status"]=="PENDING":
            r.update(status="LIMIT_NOT_MET")
        if r["status"]=="OPEN":
            if strict and r["initial_risk"] > capital*.01:
                raise ValueError("Unexpected stop exposure")
            r.update(exit_trade(r,option,frame,book.now,None,spread))
            book.rows[r["id"]] = r
    return rows


def generate(folder, spread=10, sensitivity=False, *, day_runner=None, calendar=None):
    if spread not in (5,10,20) or (sensitivity and spread!=10):
        raise ValueError("Outside experiment budget")
    import pyarrow.parquet as pq
    hashes, missing, days = {}, [], {}
    def load(name, start, end):
        path = folder/(name+".parquet")
        hashes[name] = sha256(path.read_bytes()).hexdigest()
        data = pq.read_table(path).to_pandas()
        return data[data.timestamp.between(start,end)].drop_duplicates()
    calendar = list(windows()) if calendar is None else calendar
    spot = candles(load("NIFTY", calendar[0][2][0],calendar[-1][2][-1]+pd.Timedelta(hours=16)))
    for expiry,lot,dates in calendar:
        data = load(expiry,dates[0],dates[-1]+pd.Timedelta(hours=16))
        if (data.duplicated(["timestamp","strike","option_type"]).any() or not data.symbol.eq("NIFTY").all()
            or not data.expiry.astype(str).eq(expiry).all() or not data.option_type.isin(["CE","PE"]).all()
            or not (data.volume%lot==0).all()):
            raise ValueError("Invalid archive")
        valid = (np.isfinite(data[["open","high","low","close","volume"]]).all(axis=1)
                 & (data.volume>=0)&(data.low>0)&data.open.between(data.low,data.high)
                 & data.close.between(data.low,data.high))
        data = data[valid].sort_values("timestamp")
        for day in dates:
            key = str(day.date())
            if key in days:
                raise ValueError("Duplicate session")
            frame = spot.loc[spot.index.normalize()==day]
            raw = data[data.timestamp.between(day,day+pd.Timedelta(hours=16))]
            if len(frame)!=125 or raw.empty:
                missing.append(key)
                continue
            if day_runner:
                days[key]=day_runner(frame,raw,expiry,lot,day)
                continue
            events=[]
            for stamp,name,s in sorted(primary(frame)):
                atm,side=strike_and_side(s)
                last=raw[(raw.timestamp==stamp-MINUTE)&(raw.option_type==side)]
                by={int(b.strike):b for b in last.itertuples()}
                strikes=[atm+i*(50 if side=="CE" else -50) for i in range(21)]
                quotes={str(k):quote(by[k],side,k,expiry,lot,stamp,spread) for k in strikes if k in by}
                events.append((stamp,name,s,quotes))
            days[key]={str(cap):{label:simulate(frame,raw,expiry,lot,day,cap,spread,extra,strict,events)
                       for label,extra,strict in ((("tight",True,"tight"),("vol",True,"vol")) if sensitivity else
                                                 (("baseline",False,False),("foundation",False,True),("expanded",True,True)))}
                       for cap in (10000,100000)}
    return dict(version=VERSION,half_bps=spread,hashes=hashes,missing=missing,days=days)


if __name__=="__main__":
    import sys
    folder=Path(sys.argv[1])
    start=time.perf_counter()
    sensitivity="--sensitivity" in sys.argv
    output=generate(folder, int(sys.argv[2]) if len(sys.argv)>2 else 10,sensitivity)
    output["seconds"]=round(time.perf_counter()-start,2)
    path=folder/f"{'sensitivity' if sensitivity else 'quant'}-{output['half_bps']}.json"
    path.write_text(json.dumps(output,allow_nan=False,default=str),encoding="utf8")
    print(len(output["days"]),output["seconds"])
