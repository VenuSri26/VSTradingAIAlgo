"""Offline-only research. Never read a vault or write the operational ledger."""
import json
from app.quant_context import assess
from collections import Counter
from contextlib import closing
from datetime import datetime, timezone
from hashlib import sha256
from functools import lru_cache
from pathlib import Path
import sqlite3
import numpy as np
from app.quant_lab import adaptive, offline_actions, optimize, stress
from app.quant_validation import measure, predict, split_events
from app.quant_context import shift
from app.weekly_v2 import bid_ask, TICK
from app.paper_rules import fees
from app.risk_replay import plan


def encode(data):
    return json.dumps(data, sort_keys=True, allow_nan=False, separators=(",",":"), default=datetime.isoformat)


@lru_cache(maxsize=16)
def feasible(lot, capital, spread):
    risks=[]
    for i in range(1,int(capital*.05/lot/TICK)+1):
        b,a=bid_ask(i*TICK,spread)
        if b<=.5 or 100*(a-b)>a:
            continue
        p=plan(a,TICK,lot,capital,5,weekly=True,max_lots=1,debit_cap=True)
        if p and (p["buy"]-b+.5)*lot+fees(p["buy"],b,lot)<=.03*a*lot:
            risks.append(p["planned_risk"])
    return dict(lot=lot,minimum=min(risks,default=None),eligible=sum(x<=capital*.01 for x in risks))


def summarize(series, trials=11):
    rows=[x for group in series for x in group if x["status"]=="CLOSED"]
    daily=[sum(x["net"] for x in group if x["status"]=="CLOSED") for group in series]
    times=np.arange(len(daily))
    result=measure(rows,daily,trials)
    result.update(gross=round(result["net"]+result["cost"],2),
                  triggers=sum(map(len,series)),outcomes=Counter(x["status"] for g in series for x in g),
                  reasons=sum((Counter(x["rejected"]) for g in series for x in g),Counter()),
                  by_strategy={k:dict(n=sum(x["strategy"]==k for x in rows),
                                     net=round(sum(x["net"] for x in rows if x["strategy"]==k),2))
                               for k in sorted({x["strategy"] for x in rows})},
                  equity=np.cumsum(daily).round(2).tolist(),
                  stop_overruns=sum(x["net"] < -x["initial_risk"] for x in rows),
                  drift=shift(daily) if len(daily)>20 else None)
    if len(times)>=10:
        for name,count,forward in (("purged",1,False),("cpcv",2,False),("forward",1,True)):
            result[name]=[dict(train=len(a),test=len(b),net=round(sum(daily[i] for i in b),2))
                          for a,b in split_events(times,times,5,count,1,forward)]
    return result


def review(rows):
    history=[]
    for row in rows:
        model=predict(history,row) if row.get("symbol") else {"reasons":["NO_CONTRACT"]}
        yield model
        if row["status"]=="CLOSED":
            history.append(row)


def run(folder):
    folder=Path(folder)
    cases=[json.loads((folder/f"quant-{b}.json").read_text()) for b in (5,10,20)]
    sensitivity=json.loads((folder/"sensitivity-10.json").read_text())
    if [d.get("half_bps") for d in cases+[sensitivity]] != [5,10,20,10]:
        raise ValueError("Wrong scenario")
    if any(d["hashes"]!=cases[0]["hashes"] or d["days"].keys()!=cases[0]["days"].keys()
           for d in cases+[sensitivity]):
        raise ValueError("Unmatched datasets")
    for day,cols in sensitivity["days"].items():
        for cap,values in cols.items():
            cases[1]["days"][day][cap].update(values)
    source=sha256(encode(cases[0]["hashes"]).encode()).hexdigest()
    code=sha256(b"".join(p.read_bytes() for p in sorted(Path(__file__).parent.glob("*.py")))).hexdigest()
    identity=sha256(encode([source,code,[c["days"] for c in cases]]).encode()).hexdigest()
    report=dict(id=identity,source=source,code=code,model="ridge-softmax-temperature-1",
                feature="completed-3m-v1",status="EXPERIMENTAL",mode="RESEARCH_ONLY",
                hypothesis="Do channel and pullback entries add net returns under the tighter stop-risk cap?",
                seconds=sum(d["seconds"] for d in cases+[sensitivity]),cases=[],missing=cases[0]["missing"])
    with closing(sqlite3.connect(folder/"quant-research.db")) as db,db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS trials(id TEXT PRIMARY KEY, created TEXT, body TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS observations(trial TEXT, scenario TEXT, stamp TEXT, signal TEXT,
            features TEXT NOT NULL, outcome TEXT NOT NULL, PRIMARY KEY(trial,scenario,signal));
        CREATE INDEX IF NOT EXISTS feature_time ON observations(trial,stamp);
        """)
        for case in cases:
            spread=case["half_bps"]
            for cap in ("10000","100000"):
                dates=sorted(case["days"])
                bad=[k for k in dates if any(r["status"]=="UNRESOLVED"
                     for rs in case["days"][k][cap].values() for r in rs)]
                good=[k for k in dates if k not in bad]
                series=[case["days"][k][cap] for k in good]
                if not series:
                    raise ValueError("No complete sessions")
                summary=dict(capital=int(cap),spread=spread,excluded=bad,dates=good,
                             limits=[feasible(l,int(cap),spread) for l in (65,75)],results={})
                for name in series[0]:
                    scenario=f"{cap}/{spread}/{name}"
                    groups=[x[name] for x in series]
                    result=summarize(groups)
                    result["periods"]={year:summarize([g for g,day in zip(groups,good) if day.startswith(year)])["net"]
                                       for year in ("2025","2026") if any(day.startswith(year) for day in good)}
                    summary["results"][name]=result
                    records=[r for group in groups for r in group]
                    filled=[r for r in records if r["status"]=="CLOSED"]
                    train=[r for r in filled if r["closed"][:10] < "2026-01-01"]
                    test=[r for r in filled if r["signal_at"][:10] >= "2026-01-01"]
                    result.update(stress=stress(filled),adaptive=adaptive(dict(zip(good,groups))),
                                  optimization=optimize(train),bandit=offline_actions(train,test),
                                  fills_by_exit=Counter(r["exit_reason"] for r in filled),
                                  latency_seconds=[(datetime.fromisoformat(r["opened"])-
                                      datetime.fromisoformat(r["signal_at"])).total_seconds() for r in filled])
                    for row,model in zip(records,review(records)):
                        features={k:row[k] for k in ("signal_at","strategy","direction","features","source",
                                  "version","score","liquidity","strike","entry","contract_expiry") if k in row}
                        verdict=assess(row,model)
                        result.setdefault("decisions",Counter())[verdict["decision"]]+=1
                        result.setdefault("model_reasons",Counter()).update(model["reasons"])
                        features["research_gates"]=verdict["reasons"]
                        db.execute("INSERT OR IGNORE INTO observations VALUES(?,?,?,?,?,?)",
                                   (identity,scenario,row["signal_at"],row["id"],encode(features),
                                    encode(dict(row,meta=model,assessment=verdict))))
                report["cases"].append(summary)
        db.execute("INSERT OR IGNORE INTO trials VALUES(?,?,?)",
                   (identity,datetime.now(timezone.utc).isoformat(),encode(report)))
    temp=folder/"quant-report.tmp"
    temp.write_text(encode(report),encoding="utf8")
    temp.replace(folder/"quant-report.json")
    return report


if __name__=="__main__":
    import sys
    report=run(sys.argv[1])
    for c in report["cases"]:
        print(c["capital"],c["spread"],c["limits"])
        for name,r in c["results"].items():
            print(name,*(r[k] for k in ("trades","wins","net","expectancy","drawdown","cost","double_cost","periods")))
