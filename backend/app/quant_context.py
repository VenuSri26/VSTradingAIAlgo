"""Bounded research diagnostics. No execution, credential or policy imports."""
from datetime import datetime
from math import isfinite, sqrt, exp
from time import perf_counter
import numpy as np
from app.greeks import compute_greeks, implied_volatility


def validate_series(values, minimum=2):
    v=np.asarray(values,float)
    if v.ndim!=1 or len(v)<minimum or not np.isfinite(v).all():
        raise ValueError("Incomplete panel")
    return v


def shift(values, window=20, threshold=5.0):
    """One-sided CUSUMs against the preceding window. A score, not a probability."""
    x=validate_series(values,window+1)
    pos=neg=0.
    last=None
    for i in range(window,len(x)):
        past=x[i-window:i]
        z=(x[i]-past.mean())/max(1e-8,past.std())
        pos=max(0.,pos+z-.5)
        neg=max(0.,neg-z-.5)
        if max(pos,neg)>=threshold:
            last=i
            pos=neg=0.
    return dict(detected=last is not None, last=last, bars_since=None if last is None else len(x)-1-last)


def internals(rows, asof, members):
    if not rows or len(rows)!=len(members) or {x["symbol"] for x in rows}!=set(members):
        raise ValueError("Incomplete point-in-time universe")
    for x in rows:
        if not x["from"]<=asof.date()<x["until"] or not 0<=(asof-x["at"]).total_seconds()<=10:
            raise ValueError("Stale constituent or membership")
    price,prior,vwap,ma,w=[validate_series([x[k] for x in rows]) for k in ("price","prior","vwap","ma","weight")]
    if min(price.min(),prior.min(),vwap.min(),ma.min(),w.min())<=0 or abs(w.sum()-1)>1e-5:
        raise ValueError("Invalid prices or weights")
    change=price/prior-1
    return dict(advances=int(sum(change>0)),declines=int(sum(change<0)),
                above_vwap=float(np.mean(price>vwap)),above_ma=float(np.mean(price>ma)),
                weighted_move=float(w@change),contributions={x["symbol"]:float(v) for x,v in zip(rows,w*change)})


def surface(rows, spot, now, rate):
    """Synchronous European zero-dividend scenario. OI in contracts, not underlying units."""
    if not rows or not isfinite(spot) or spot<=0 or not isfinite(rate):
        raise ValueError("Invalid surface")
    chain, groups=[],{}
    for q in rows:
        k,side=q["strike"],q["side"]
        years=(q["expiry"]-now).total_seconds()/31536000
        if not (side in ("CE","PE") and years>0 and 0<=(now-q["at"]).total_seconds()<=10
                and 0<q["bid"]<=q["ask"] and q["lot"]>0 and k>0 and q["oi"]>=0
                and all(isfinite(v) for v in (q["bid"],q["ask"],q["lot"],k,q["oi"]))):
            raise ValueError("Unreliable chain")
        group=groups.setdefault((years,side),{})
        if k in group:
            raise ValueError("Duplicate strike")
        price=group[k]=(q["bid"]+q["ask"])/2
        flag=side[0].lower()
        iv=implied_volatility(price,flag,spot,k,years,rate)
        if iv is None or not isfinite(iv) or iv<=0:
            raise ValueError("No valid implied volatility")
        g=compute_greeks(flag,spot,k,years,rate,iv)
        if not all(isfinite(g[key]) for key in ("gamma","delta","vega","theta")):
            raise ValueError("Missing Greeks")
        size=q["oi"]*q["lot"]
        chain.append(dict(strike=k,side=side,oi=q["oi"],years=years,iv=iv,**g,
                          gamma_per_pct=g["gamma"]*size*spot**2*.01,
                          delta_units=g["delta"]*size,expected_move=spot*iv*sqrt(years)))
    for (years,side),prices in groups.items():
        strikes=sorted(prices)
        slopes=[(prices[b]-prices[a])/(b-a) for a,b in zip(strikes,strikes[1:])]
        if any((1 if side=="CE" else -1)*v>1e-8 or abs(v)>exp(-rate*years)+1e-6 for v in slopes
               ) or any(a>b+1e-6 for a,b in zip(slopes,slopes[1:])):
            raise ValueError("Inconsistent vertical or butterfly prices")
    gross=sum(r["gamma_per_pct"] for r in chain)
    return dict(chain=chain,assumption="Dealer signs unknown. Opposite aggregate scenarios only.",
                gamma_range=[-gross,gross],walls={side:max((r for r in chain if r["side"]==side and r["oi"]),
                key=lambda r:r["oi"],default=None) for side in ("CE","PE")})


def pair_stats(left,right):
    y,x=validate_series(left,20),validate_series(right,20)
    if len(x)!=len(y) or min(x.min(),y.min(),x.std(),y.std())<=0:
        raise ValueError("Unaligned pair")
    slope,constant=np.polyfit(x[:-1],y[:-1],1)
    residual=y-slope*x-constant
    prior=residual[:-1]
    if prior.std()<1e-9:
        raise ValueError("Degenerate pair")
    phi=np.polyfit(prior[:-1],prior[1:],1)[0]
    return dict(correlation=float(np.corrcoef(x[:-1],y[:-1])[0,1]),beta=float(slope),
                z=float((residual[-1]-prior.mean())/prior.std()),
                half_life=float(-np.log(2)/np.log(phi)) if 0<phi<1 else None)


WEIGHTS=dict(ev=20,meta=15,regime=10,internals=10,options=10,structure=10,liquidity=10,
             ensemble=5,history=5,reliability=5)
REQUIRED=("fresh","contract","regime","validated","ev","certainty","liquidity","spread",
          "rr","capital","lot","daily_loss","count","connected","agreement","strategy",
          "model","session","restrictions","risk")


def decision(event, agents, gates, now):
    """Research coordinator. No promotion, order routes or LLM overrides."""
    start=perf_counter()
    failed=[k for k in REQUIRED if gates.get(k) is not True]
    seen=set()
    parts={}
    for a in agents:
        name=a["component"]
        if name not in WEIGHTS or a["abstain"]:
            continue
        if not (a["at"]<=now<a["expires"] and a["instrument"]==event["symbol"]
                and a["quality"]=="OK" and 0<=a["value"]<=1):
            failed.append("EVIDENCE")
            continue
        if a["family"] in seen or name in parts:
            failed.append("CORRELATED")
            continue
        seen.add(a["family"])
        parts[name]=WEIGHTS[name]*a["value"]
    score=round(sum(parts.values()),2)
    if set(parts)!=set(WEIGHTS):
        failed.append("MISSING_EVIDENCE")
    if score<70:
        failed.append("SCORE")
    if event["direction"] not in ("BUY CE","BUY PE") or not (
            datetime.fromisoformat(event["signal_at"])<=now<datetime.fromisoformat(event["expires"])):
        failed.append("INVALID_SIGNAL")
    halt=gates.get("kill_switch") is not False
    if halt:
        failed.append("KILL_SWITCH")
    return dict(event,decision="HALT_TRADING" if halt else "NO_TRADE" if failed else
                event["direction"].replace(" ","_"), reasons=failed, score_v2=score, components=parts,
                classification="premium" if score>=90 else "strong" if score>=80 else
                "moderate" if score>=70 else "watchlist" if score>=60 else "NO_TRADE",
                timestamp=now.isoformat(), risk_approved=gates.get("risk") is True,
                evidence=agents,latency_ms=(perf_counter()-start)*1000,mode="RESEARCH_ONLY")


def budget(capital, returns, volatility_ratio, drawdown, uncertainty):
    if not all(isfinite(x) for x in (capital,volatility_ratio,drawdown,uncertainty)) or not (
        capital>0 and volatility_ratio>0 and 0<=drawdown<=1 and 0<=uncertainty<=1):
        raise ValueError("Invalid budget")
    r=validate_series(returns,20)
    var=max(0.,-np.quantile(r,.05))
    es=max(0.,-r[r<=np.quantile(r,.05)].mean())
    streak=0
    for v in reversed(r):
        if v>=0:
            break
        streak+=1
    amount=capital*.01*max(0,1-drawdown/.1)*(1-uncertainty)*(.75**streak)/max(1,volatility_ratio,es/.01)
    return dict(limit=float(amount),var=float(var),es=float(es),loss_streak=streak)

def assess(row, model):
    """Compile evidence for a historical signal. No ex-post fill or return used."""
    now=datetime.fromisoformat(row["signal_at"])
    until=datetime.fromisoformat(row["expires"])
    instrument=row.get("symbol","NIFTY")
    name=row["strategy"]
    regime=row["condition"]
    ok=(row["features"]["volatility"]=="NORMAL" and
        (regime.endswith("BULLISH" if row["direction"]=="BUY CE" else "BEARISH")
         if name!="reentry" else not regime.startswith("STRONG")))
    agents=[]
    def record(component,family,value,info):
        t=perf_counter()
        missing=value is None
        agents.append(dict(component=component,agent_id=component,version="research-1",at=now,
                           expires=until,instrument=instrument,family=family,value=value,
                           quality="UNAVAILABLE" if missing else "OK",abstain=missing,
                           signal="ABSTAIN" if missing else "SUPPORT" if value>.5 else "CONTRADICT",
                           evidence=info,contradictions=[] if missing or value>.5 else [component],
                           confidence=None,uncertainty=model.get("interval"),source=row["source"],
                           reasons=["MISSING_INPUT"] if missing else [],latency_ms=(perf_counter()-t)*1000))
    record("regime","spot",float(ok),regime)
    liquidity=row.get("liquidity",{})
    record("liquidity","proxy",max(0,1-liquidity["cost_pct"]/3) if liquidity else None,
           {"proxy_cost_pct":liquidity.get("cost_pct")})
    record("meta","classifier",model.get("probabilities",{}).get("TARGET"),model.get("reasons",[]))
    ev=model.get("net_ev")
    record("ev","classifier",float(ev>0) if ev is not None else None,ev)
    for component in ("internals","options","structure","ensemble","history","reliability"):
        record(component,component,None,None)
    gates=dict(kill_switch=False,contract=bool(row.get("symbol")),validated=False,
               model=not model.get("reasons"),regime=ok,ev=ev is not None and ev>0,
               certainty=bool(model.get("interval")) and "UNCERTAINTY" not in model.get("reasons",[]),
               liquidity=bool(liquidity),spread=bool(liquidity) and liquidity["spread_pct"]<=1,
               rr=row.get("rr",0)>=2,session=now.hour*60+now.minute<915)
    fields=("id","signal_at","expires","strategy","direction","condition","version","entry","stop",
            "target","strike","contract_expiry","quantity","risk","rr")
    event={key:row.get(key) for key in fields}
    return decision(dict(event,symbol=instrument,model=model.get("model"),net_ev=ev,
                         probabilities=model.get("probabilities"),uncertainty=model.get("interval")),
                    agents,gates,now)
