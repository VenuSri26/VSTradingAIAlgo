"""Finite, offline diagnostics. Recorded fills cannot identify unchosen actions."""
from collections import defaultdict
from math import sqrt
import numpy as np
from scipy.stats import beta


def adaptive(rows,minimum=30):
    """Prior-only, same-regime lower bounds on distinct completed session outcomes."""
    memory=defaultdict(list)
    latest={}
    for day, group in sorted(rows.items()):
        for r in group:
            key=(r["strategy"],r["condition"])
            values=np.array(memory[key][-90:])
            n=len(values)
            wins=int(sum(values>0))
            lower=float(values.mean()-1.96*values.std(ddof=1)/sqrt(n)) if n>=minimum else None
            latest[key]=dict(strategy=key[0],regime=key[1],asof=day,n=n,
                posterior=(wins+1)/(n+2),interval=beta.ppf([.025,.975],wins+1,n-wins+1).tolist(),
                lower=lower,state="ABSTAIN" if lower is None else "REVIEW" if lower>0 else "SUSPEND")
        realized=defaultdict(float)
        for r in group:
            if r["status"]=="CLOSED" and r["closed"][:10]==day:
                realized[r["strategy"],r["condition"]]+=r["net"]
        for key,value in realized.items():
            memory[key].append(value)
    return sorted(latest.values(),key=lambda v:v["lower"] if v["lower"] is not None else -np.inf,reverse=True)


def offline_actions(development, evaluation, minimum=30):
    """One-step contextual bandit on recorded accept/skip outcomes, no exploration."""
    memory=defaultdict(list)
    def key(r):
        return r["strategy"],r["condition"]
    for r in development:
        memory[key(r)].append(r["net"]-.1*r["friction"]-.05*max(0,-r["net"]))
    selected=[r for r in evaluation if len(memory[key(r)])>=minimum and np.mean(memory[key(r)])>0]
    return dict(state="EXPERIMENTAL" if selected else "ABSTAIN",accepted=len(selected),
                net=round(sum(r["net"] for r in selected),2),support={str(k):len(v) for k,v in memory.items()})


def optimize(development,minimum=30):
    """Two generations of bounded threshold mutation. Never accepts evaluation outcomes."""
    if len(development)<2*minimum:
        return dict(state="ABSTAIN",reason="SPARSE_DEVELOPMENT",trials=[])
    split=development[len(development)//2]["signal_at"][:10]
    train=[r for r in development if r["closed"][:10]<split]
    validation=[r for r in development if r["signal_at"][:10]>=split]
    trials=[]
    def fitness(rows,floor):
        v=np.array([r["net"] for r in rows if r["score"]>=floor])
        if len(v)<minimum:
            return None
        equity=np.cumsum(np.r_[0.,v])
        return float(v.sum()-(np.maximum.accumulate(equity)-equity).max()-abs(floor-72))
    for population in ([72,77,82],None):
        if population is None:
            viable=[t for t in trials if t["fitness"] is not None]
            if not viable:
                break
            best=max(viable,key=lambda x:x["fitness"])["floor"]
            population=[best+i for i in (-2,2) if best+i>=72]
        for floor in population:
            trials.append(dict(floor=floor,fitness=fitness(train,floor),later=fitness(validation,floor)))
    return dict(state="EXPERIMENTAL",split=split,trials=trials)


def matched_effect(rows):
    """Observed matched contrasts, never a causal claim. Exact stratum and treatment flags."""
    groups=defaultdict(lambda:{True:[],False:[]})
    for r in rows:
        if type(r["treated"]) is not bool or not np.isfinite(r["outcome"]):
            raise ValueError("Invalid event panel")
        groups[r["stratum"]][r["treated"]].append(r["outcome"])
    pairs=[np.mean(v[True])-np.mean(v[False]) for v in groups.values() if all(v.values())]
    return dict(strata=len(pairs),association=float(np.mean(pairs)) if pairs else None,
                causal=False)


def stress(rows):
    """Conditional sensitivity on fixed fills, including gaps and friction shocks."""
    out=[]
    for extra_cost,gap in ((0,0),(1,0),(2,0),(0,.05),(1,.15)):
        net=[r["net"]-r["friction"]*extra_cost-
             (r["buy"]*gap*r["quantity"] if r["exit_reason"]=="STOP" else 0) for r in rows]
        curve=np.cumsum([0]+net)
        out.append(dict(cost_multiple=1+extra_cost,stop_gap_pct=gap*100,
                        net=round(sum(net),2),worst=round(min(net),2) if net else None,
                        drawdown=round(float(max(np.maximum.accumulate(curve)-curve)),2)))
    return out
