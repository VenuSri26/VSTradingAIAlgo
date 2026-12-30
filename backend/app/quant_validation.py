"""Chronological labels, purged partitions and abstaining option meta-model."""
from itertools import combinations
from math import comb, ceil
import numpy as np
from scipy.optimize import minimize
from scipy.special import softmax
from scipy.stats import t


def split_events(starts, ends, folds=5, held=2, embargo=1, forward=False):
    """Integer session ordinals, inclusive label ends. Never supply final holdout."""
    a,b=np.asarray(starts),np.asarray(ends)
    if (a.ndim!=1 or a.shape!=b.shape or not np.isfinite([a,b]).all() or
        (a>b).any() or (np.diff(a)<0).any() or not 1<=held<folds<=len(np.unique(a))
        or embargo<0 or comb(folds,held)>250):
        raise ValueError("Invalid split or experiment budget")
    groups=np.array_split(np.unique(a),folds)
    for blocks in combinations(groups,held):
        test=np.flatnonzero(np.isin(a,np.concatenate(blocks)))
        mask=np.ones(len(a),dtype=bool)
        for i in test:
            mask &= (b<a[i]-embargo)|(a>b[i]+embargo)
        if forward:
            mask &= b<a[test[0]]-embargo
        if mask.any():
            yield np.flatnonzero(mask),test


def uniqueness(starts, ends):
    if len(starts)==0 or len(starts)!=len(ends) or any(a>b for a,b in zip(starts,ends)):
        raise ValueError("Bad intervals")
    edges=sorted(set(starts)|set(ends))
    spans=np.array([[a<=x<=b for x in edges] for a,b in zip(starts,ends)],float)
    return (spans/spans.sum(axis=0)).sum(axis=1)/spans.sum(axis=1)


def barrier(bars, entry, volatility, horizon, stop_scale=1, target_scale=2):
    """Future bars only, used exclusively for labels. Pessimistic tie rule."""
    if (not np.isfinite([entry,volatility,stop_scale,target_scale]).all() or
        min(entry,volatility,stop_scale,target_scale)<=0 or horizon<1 or len(bars)<horizon):
        raise ValueError("Incomplete event")
    for i,(low,high,close) in enumerate(bars[:horizon],1):
        if not np.isfinite([low,high,close]).all() or not 0<low<=close<=high:
            raise ValueError("Corrupt event")
        if low<=entry-volatility*stop_scale:
            return "STOP",i
        if high>=entry+volatility*target_scale:
            return "TARGET",i
    return "SESSION_END",horizon


def expected(prob, gross, costs, uncertainty=0):
    p,g,c=map(lambda x:np.asarray(x,float),(prob,gross,costs))
    if (p.ndim!=1 or p.shape!=g.shape or p.shape!=c.shape or not np.isfinite([p,g,c]).all()
        or min(p)<0 or min(c)<0 or abs(p.sum()-1)>1e-8 or not np.isfinite(uncertainty) or uncertainty<0):
        raise ValueError("Invalid outcome distribution")
    net=g-c
    return dict(net_ev=float(p@net-uncertainty),downside=float(p@np.minimum(net,0)-uncertainty),
                break_even=float(-min(net)/(max(net)-min(net))) if len(p)==2 and min(net)<0<max(net) else None)


def features(r):
    return [r["score"]/100, r["liquidity"]["spread_pct"], abs(r["features"]["efficiency"]),
            r["features"]["atr_bps"]/10, float(r["direction"]=="BUY PE")]


def predict(history, candidate, minimum=30):
    """Freeze training by completed day. One earliest trade per day avoids shared labels."""
    by_day={}
    for r in sorted(history,key=lambda x:x["signal_at"]):
        if (r["status"]=="CLOSED" and r["closed"][:10]<candidate["signal_at"][:10]
                and r["strategy"]==candidate["strategy"] and r["version"]==candidate["version"]):
            by_day.setdefault(r["signal_at"][:10],r)
    records=list(by_day.values())
    reasons=[]
    result=dict(model="ridge-softmax-temperature-1",n=len(records),decision="NO_TRADE",reasons=reasons)
    if minimum<3:
        raise ValueError("Insufficient calibration minimum")
    if len(records)<3*minimum:
        reasons.append("INSUFFICIENT_INDEPENDENT_SESSIONS")
        return result
    labels=["TARGET","STOP","SESSION_END"]
    x=np.array([features(r) for r in records])
    y=np.array([labels.index(r["exit_reason"]) for r in records])
    net=np.array([r["net"] for r in records])
    train=len(records)-2*minimum
    if any(sum(y[:train]==i)<3 for i in range(3)):
        reasons.append("SPARSE_BARRIER_CLASS")
        return result
    query=np.array(features(candidate))
    if not np.isfinite(query).all() or (query<x[:train].min(0)).any() or (query>x[:train].max(0)).any():
        reasons.append("OUT_OF_DISTRIBUTION")
        return result
    x=np.vstack((x,query))
    z=(x-x[:train].mean(0))/np.maximum(x[:train].std(0),1e-6)
    z=np.column_stack((np.ones(len(x)),z))
    def objective(w):
        prob=softmax(z[:train]@w.reshape(-1,3),axis=1)
        return -np.log(prob[np.arange(train),y[:train]]+1e-15).sum()+.5*(w@w)
    fit=minimize(objective,np.zeros(z.shape[1]*3),method="L-BFGS-B")
    if not fit.success:
        reasons.append("MODEL_FAILURE")
        return result
    logits=z@fit.x.reshape(-1,3)
    cal=slice(train,train+minimum)
    def loss(temp):
        p=softmax(logits[cal]/temp,axis=1)
        return -np.log(p[np.arange(minimum),y[cal]]+1e-15).mean()
    temperature=min((.75,1.,1.5,2.,3.),key=loss)
    prior=(np.bincount(y[:train],minlength=3)+1)/(train+3)
    probs=softmax(logits/temperature,axis=1)
    valid=slice(train+minimum,-1)
    truth=np.eye(3)[y[-minimum:]]
    error=lambda p:float(((truth-p)**2).sum(1).mean())
    # Blend only against a fixed prior baseline. No validation weights are fitted.
    raw=probs.copy()
    probs=.8*probs+.2*prior
    brier=error(probs[valid])
    if brier>=error(prior):
        reasons.append("NO_BRIER_GAIN")
    # Net outcomes already include modeled spread, slippage and charges.
    means=np.array([net[:train][y[:train]==i].mean() for i in range(3)])
    ev=float(probs[-1]@means)
    residual=np.abs(net[-minimum:]-probs[valid]@means)
    width=float(np.sort(residual)[min(minimum,ceil(.9*(minimum+1)))-1])
    if ev<=0:
        reasons.append("NONPOSITIVE_EV")
    if width>=ev:
        reasons.append("UNCERTAINTY")
    result.update(probabilities=dict(zip(labels,probs[-1].tolist())),posterior=prior.tolist(),
                  temperature=temperature,brier=brier,baseline_brier=error(prior),
                  single_model_brier=error(raw[valid]),disagreement=float(abs(raw[-1]-prior).max()),
                  log_loss=float(-np.log(probs[valid][np.arange(minimum),y[-minimum:]]).mean()),net_ev=ev,
                  interval=[ev-width,ev+width], decision="REVIEW" if not reasons else "NO_TRADE")
    return result


def measure(rows, returns, trials=1):
    pnl=np.array(returns,float)
    if trials<1 or len(pnl)==0 or not np.isfinite(pnl).all():
        raise ValueError("No paired sessions")
    net=np.array([r["net"] for r in rows],float)
    equity=np.cumsum(np.r_[0.,pnl])
    n=len(rows)
    sigma=pnl.std(ddof=1) if len(pnl)>1 else 0
    margin=float(t.ppf(1-.025/trials,len(pnl)-1)*sigma/np.sqrt(len(pnl))) if sigma else None
    rng=np.random.default_rng(714)
    paths=rng.choice(pnl,size=(1000,len(pnl))).sum(axis=1)
    return dict(sessions=len(pnl),trades=n,wins=int(sum(net>0)),net=round(float(pnl.sum()),2),
                fees=round(sum(r["fees"] for r in rows),2),cost=round(sum(r["friction"] for r in rows),2),
                double_cost=round(sum(r["net"]-r["friction"] for r in rows),2),
                profit_factor=float(net[net>0].sum()/-net[net<0].sum()) if (net<0).any() else None,
                expectancy=round(float(net.mean()),2) if n else None,
                daily_ci=[float(pnl.mean()-margin),float(pnl.mean()+margin)] if margin is not None else None,
                drawdown=round(float((np.maximum.accumulate(equity)-equity).max()),2),
                sharpe=float(np.sqrt(252)*pnl.mean()/sigma) if sigma else None,
                bootstrap_p05=float(np.quantile(paths,.05)),es95=float(pnl[pnl<=np.quantile(pnl,.05)].mean()))
