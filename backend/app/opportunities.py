"""Local, read-only observations. Never call the paper engine or a broker."""
from collections import Counter, deque
from contextlib import closing
from datetime import datetime, timedelta
import json
from math import isfinite
import sqlite3

from app.paper_rules import BAR_DURATION, fresh, rank, session, strike_and_side, candidates, describe
from app.quant_guard import guard

HORIZONS = (1,5,15)


def snapshot(token,q,now,age):
    if not fresh(q,now,age):
        return None
    bid,ask = q.get("bid"),q.get("ask")
    if not (bid and ask and 0<bid<=ask and isfinite(ask)
            and (q.get("bid_qty") or 0)>0 and (q.get("ask_qty") or 0)>0):
        return None
    return dict(token=token,symbol=q["symbol"],stamp=q["stamp"],bid=bid,ask=ask,
                bid_qty=q["bid_qty"],ask_qty=q["ask_qty"],last=q["last"],
                spread=round(ask-bid,4),pct=round(100*(ask-bid)/ask,3))


class Monitor:
    def __init__(self,path):
        self.path=path
        self.volumes={}
        self.last=None
        self.health=dict(state="WAITING")
        with closing(self.connect()) as db,db:
            db.execute("""CREATE TABLE IF NOT EXISTS observations(
                id TEXT PRIMARY KEY, day TEXT NOT NULL, observed TEXT NOT NULL,
                body TEXT NOT NULL, due TEXT)""")
            db.execute("CREATE INDEX IF NOT EXISTS obs_due ON observations(due)")
            db.execute("CREATE INDEX IF NOT EXISTS obs_day ON observations(day,observed)")

    def connect(self):
        return sqlite3.connect(self.path,timeout=.1)

    def report(self,now,day=None):
        day=day or str(now.date())
        with closing(self.connect()) as db:
            days=[x[0] for x in db.execute("SELECT DISTINCT day FROM observations ORDER BY day DESC")]
            rows=[json.loads(x[0]) for x in db.execute(
                "SELECT body FROM observations WHERE day=? ORDER BY observed DESC,id",(day,))]
        return dict(day=day,days=days,rows=rows,health=self.health,mode="OBSERVATION_ONLY")

    def collect(self,quotes,now,age):
        for token,q in quotes.items():
            if not q.get("side") or not fresh(q,now,age):
                continue
            t=datetime.fromisoformat(q["stamp"])
            minute=t.replace(second=0,microsecond=0)
            history=self.volumes.setdefault((token,q["symbol"]),deque(maxlen=5))
            if history and history[-1][0]==minute:
                history.pop()
            history.append((minute,t,q.get("volume"),q.get("atp"),q["last"]))

    def liquidity(self,token,q,stamp):
        bins={x[0]:x[1:] for x in self.volumes.get((token,q["symbol"]),())}
        samples=[]
        for n in (4,3,2,1):
            minute=stamp-timedelta(minutes=n)
            x=bins.get(minute)
            if not x or x[1] is None or (minute+timedelta(minutes=1)-x[0]).total_seconds()>10:
                return "VOLUME_WARMUP",{}
            samples.append(x[1])
        _,_,atp,close=bins[stamp-timedelta(minutes=1)]
        minimum=min(b-a for a,b in zip(samples,samples[1:]))
        evidence=dict(min_volume=minimum,atp=atp,close=close)
        if minimum<0 or not atp or not isfinite(atp) or atp<=0:
            return "INVALID_VOLUME_OR_ATP",{}
        if minimum<8*q["lot"]:
            return "LIQUIDITY",evidence
        return (None if close>atp else "VWAP"),evidence

    def follow(self,db,now,quotes,age):
        for key,body in db.execute("SELECT id,body FROM observations WHERE due<=?",(now.isoformat(),)).fetchall():
            row=json.loads(body)
            base=row["quote"]
            start=datetime.fromisoformat(row["at"])
            due=None
            for n in HORIZONS:
                if str(n) in row["moves"]:
                    continue
                target=start+timedelta(minutes=n)
                if now>target+timedelta(seconds=20):
                    row["moves"][str(n)]=None
                    continue
                due=target.isoformat()
                if now<target:
                    break
                token=base["token"]
                tick=snapshot(token,quotes.get(token),now,age)
                if not tick or tick["symbol"]!=base["symbol"] or datetime.fromisoformat(tick["stamp"])<target:
                    break
                row["moves"][str(n)]=dict(stamp=tick["stamp"],bid=tick["bid"],
                    change=round(tick["bid"]-base["ask"],4))
                due=None
            db.execute("UPDATE observations SET body=?,due=? WHERE id=?",(json.dumps(row),due,key))

    def process(self,now,market,desk):
        from app.pullback_v2 import recurring, PULLBACK, index_gate, observe, VERSION
        c=desk.c
        day=str(now.date())
        age=c["max_age"]
        quotes=market.get("quotes",{})
        opening,closing_time=session(c,now.date()) or (now,now)
        live=opening<=now<closing_time
        ok=live and market.get("healthy") and fresh(quotes.get("256265"),now,age)
        self.health=dict(at=now.isoformat(),state="OFF" if not live else "TRACKING" if ok else "FEED_GAP")
        if getattr(self,"day",None)!=day:
            self.day=day
            self.volumes.clear()
        if not ok:
            self.volumes.clear()
        else:
            self.collect(quotes,now,age)
        with closing(self.connect()) as db,db:
            self.follow(db,now,quotes if ok else {},age)
            frame=market.get("frame")
            if not ok or frame is None or now>=closing_time-timedelta(minutes=15):
                return
            frame=frame[(frame.index>=opening)&(frame.index+BAR_DURATION<=now)]
            if frame.empty:
                return
            stamp=frame.index[-1]+BAR_DURATION
            bar=stamp.isoformat()
            if self.last==bar or (now-stamp).total_seconds()>=c["lifetime"]:
                return
            if db.execute("SELECT 1 FROM observations WHERE id=?",(bar+"/context",)).fetchone():
                self.last=bar
                return
            spot=quotes["256265"]["last"]
            books={t:q for t,q in quotes.items() if q.get("side") and q.get("expiry","")>=day}
            def save(name,strategy,reason,token=None,**extra):
                tick=snapshot(token,books.get(token),now,age)
                row=dict(bar=bar,at=now.isoformat(),strategy=strategy,name=name,reason=reason,
                         quote=tick,spot=spot,moves={},**extra)
                db.execute("INSERT INTO observations VALUES(?,?,?,?,?)",
                    (bar+"/"+name,day,row["at"],json.dumps(row,allow_nan=False),
                     (now+timedelta(minutes=1)).isoformat() if tick else None))
            def nearest(pool,price):
                return min(pool,key=lambda t:abs(pool[t]["strike"]-price),default=None)
            signals=[(name,s) for name,s in candidates(frame).items() if name in ("trend","reentry")
                     and s["confirmed_at"]==bar]
            signals.extend((name,s) for t,name,s in recurring(frame) if t==stamp and name==PULLBACK)
            regime=describe(frame,stamp)
            for name,s in signals:
                atm,side=strike_and_side(s)
                pool={t:q for t,q in books.items() if q["side"]==side and
                      0<=(q["strike"]-atm)*(1 if side=="CE" else -1)<=50*c["strikes"]}
                trace=Counter()
                details={}
                if name==PULLBACK:
                    strategy="Pullback v2"
                    reason=index_gate(regime,side)
                    pick=None
                    if not reason:
                        eligible={}
                        for token,q in pool.items():
                            issue,evidence=self.liquidity(token,q,stamp)
                            details[token]=dict(evidence,gate=issue)
                            if issue:
                                trace[issue]+=1
                            else:
                                eligible[token]=q
                        cfg=dict(c,min_rr=desk.limits.min_rr,min_score=desk.state["score"])
                        plan=observe(frame,now,VERSION,s,eligible,cfg,"KITE_STREAM",True,regime=regime)
                        trace.update(plan["rejected"])
                        if plan["status"]=="PENDING":
                            pick=plan
                        else:
                            reason=plan["block"] if eligible else "OPTION_FILTER" if pool else "NO_QUOTE"
                else:
                    strategy="weekly-v1"
                    choices=rank(frame,pool,now,dict(c,strategies=[name]),strategy,desk.state["score"],
                                 limits=desk.limits,trace=trace)
                    pick=choices[0] if choices else None
                    reason=None if pick else "NO_ELIGIBLE_CONTRACT" if pool else "NO_QUOTE"
                if pick:
                    reason=guard(desk.limits,c["capital"],pick["entry"],pick["risk"],pick["rr"],
                                 desk.rows.values(),now)
                    if desk.state["paused"]:
                        reason="PAUSED"
                token=pick["token"] if pick else nearest(pool,atm)
                save(name,strategy,reason or "SCREEN_PASSED",token,side=side,rejections=trace,
                     reference="Selected" if pick else "Nearest scanned",regime=regime,
                     contracts=[dict(quote=snapshot(t,q,now,age),symbol=q["symbol"],**details.get(t,{}))
                                for t,q in pool.items()])
            for side in ("CE","PE"):
                pool={t:q for t,q in books.items() if q["side"]==side}
                save("atm_"+side,"Market","ATM_REFERENCE",nearest(pool,spot),side=side)
            save("context","Screen","SETUP" if signals else "NO_SETUP",count=len(signals))
        self.last=bar
