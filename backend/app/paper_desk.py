"""One serialized transaction per observation, shared by desktop and offline replay."""
import csv
import json
import sqlite3
from contextlib import closing
from datetime import datetime, timedelta
from pathlib import Path
from threading import RLock

from app.market_time import previous_session
from app.paper_learning import breakdown, evaluate, metrics
from app.paper_rules import IST, book, fees, fresh, phase, rank, session, _fill_price


def encode(value):
    return json.dumps(value,allow_nan=False,sort_keys=True)


class PaperDesk:
    initial_version = "weekly-v1"
    limits = None

    def __init__(self, db, folder, config):
        self.db, self.folder, self.c = db, Path(folder), config
        self.lock = RLock()
        self.folder.mkdir(exist_ok=True,parents=True)
        with closing(self.connect()) as conn, conn:
            conn.executescript("""
            CREATE TABLE IF NOT EXISTS desk_state(id INTEGER PRIMARY KEY, body TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS desk_signals(id TEXT PRIMARY KEY, body TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS desk_alerts(id TEXT PRIMARY KEY, stamp TEXT, body TEXT, sent INTEGER, retry TEXT);
            CREATE TABLE IF NOT EXISTS desk_screen_log(stamp TEXT PRIMARY KEY, body TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS desk_evidence(id INTEGER PRIMARY KEY, body TEXT NOT NULL);
            """)
            conn.execute("INSERT OR IGNORE INTO desk_state VALUES (1,?)",(encode(dict(
                paused=False,version=self.initial_version,score=config["min_score"],history=[],message="No qualified trade.")),))
            self.load(conn)
            if not self.rows:
                self.state["score"]=config["min_score"]
                conn.execute("UPDATE desk_state SET body=? WHERE id=1",(encode(self.state),))
            self.export()

    def connect(self):
        return sqlite3.connect(self.db,timeout=5)

    def load(self,conn):
        self.state = json.loads(conn.execute("SELECT body FROM desk_state").fetchone()[0])
        self.rows = {k:json.loads(v) for k,v in conn.execute("SELECT id,body FROM desk_signals")}

    def save(self,conn):
        body = encode(self.state)
        conn.execute("UPDATE desk_state SET body=? WHERE id=1 AND body<>?",(body,body))
        for key in self.dirty:
            conn.execute("INSERT OR REPLACE INTO desk_signals VALUES (?,?)",(key,encode(self.rows[key])))

    def closed(self):
        return sorted((r for r in self.rows.values() if r["status"]=="CLOSED"),key=lambda r:r["closed"])

    def active(self, status):
        return [r for r in self.rows.values() if r["status"]==status]

    def alert(self, key, code, message):
        body = dict(id=key,code=code,message="Paper trade · "+message,stamp=self.now.isoformat())
        self.conn.execute("INSERT OR IGNORE INTO desk_alerts VALUES (?,?,?,?,NULL)",
                          (key,body["stamp"],encode(body),0 if self.c["webhook"] else -1))

    def event(self,r,code,detail):
        self.dirty.add(r["id"])
        self.alert(r["id"]+"/"+code,code,f"{r['symbol']} · {r['strategy']} · {detail}")

    def block(self,r,reason):
        r.update(status="BLOCKED",block=reason)
        self.event(r,"RISK","Entry blocked · "+reason)

    def enter(self,r,q):
        c,now = self.c,self.now
        if self.state["paused"]:
            return self.block(r,"Paused")
        if not book(q,now,c) or q.get("symbol")!=r["symbol"]:
            return self.block(r,"Stale or missing option depth")
        if datetime.fromisoformat(q["stamp"]) <= datetime.fromisoformat(r["observed"]) or q["ask"] > r["entry"]:
            return
        if q["lot"]!=r["quantity"] or min(q["bid_qty"],q["ask_qty"])<r["quantity"]:
            return self.block(r,"Insufficient executable depth")
        if q["bid"] <= r["stop"] or (q["ask"]-q["bid"])*100 > c["spread_pct"]*q["ask"]:
            return self.block(r,"Invalidated or wide spread")
        buy = _fill_price(q["ask"],r["tick"],buying=True)
        qty = r["quantity"]
        if (buy-q["bid"]+.5)*qty+fees(buy,q["bid"],qty) > .03*q["ask"]*qty:
            return self.block(r,"Entry cost above 3%")
        reserve = buy*qty+fees(buy,buy,qty)
        stop = _fill_price(r["stop"],r["tick"],buying=False)
        risk = round((buy-stop)*qty+fees(buy,stop,qty),2)
        if self.limits:
            from app.quant_guard import guard
            sell = _fill_price(r["target"], r["tick"], buying=False)
            rr = ((sell-buy)*qty-fees(buy,sell,qty))/risk if risk>0 else 0
            issue = guard(self.limits,c["capital"],buy,risk,rr,self.rows.values(),now)
            if issue:
                return self.block(r, issue)
        positions = self.active("OPEN")
        loss = sum(x["net"] for x in self.closed() if x["closed"][:10]==self.day)
        capital = c["capital"]
        if len(positions)>=c["max_open"] or any(x["symbol"]==r["symbol"] for x in positions):
            return self.block(r,"Open position limit or duplicate contract")
        if reserve > capital*c["risk_pct"]/100 or not 0 < risk <= capital*c["risk_pct"]/100:
            return self.block(r,"Per-trade budget")
        if reserve+sum(x["reserve"] for x in positions)>capital*c["exposure_pct"]/100:
            return self.block(r,"Exposure limit")
        if risk+sum(x["initial_risk"] for x in positions)-min(0,loss)>capital*c["daily_loss_pct"]/100:
            return self.block(r,"Daily loss budget")
        r.update(status="OPEN",opened=now.isoformat(),buy=buy,initial_risk=risk,reserve=round(reserve,2),
                 entry_ask=q["ask"], entry_bid=q["bid"],fill_stamp=q["stamp"])
        self.event(r,"ENTRY",f"Simulated buy {qty} at ₹{buy}")

    def executable_bid(self, r, q, now):
        return (fresh(q, now, self.c["max_age"]) and q.get("symbol") == r["symbol"]
                and (q.get("bid_qty") or 0) >= r["quantity"]
                and r["tick"] <= (q.get("bid") or 0) <= 100000
                and datetime.fromisoformat(q["stamp"]) > datetime.fromisoformat(r["fill_stamp"]))

    @staticmethod
    def exit_value(r, bid):
        sell = _fill_price(bid, r["tick"], buying=False) if bid > .5 else r["tick"]
        cost = fees(r["buy"], sell, r["quantity"])
        return sell, cost, round((sell - r["buy"]) * r["quantity"] - cost, 2)

    def monitor(self,r,q,end, *, invalidation=None):
        if not self.executable_bid(r, q, self.now):
            self.alert(self.day+r["id"]+"missing","DATA","Open position needs a fresh executable bid · "+r["symbol"])
            return
        bid=q["bid"]
        reason = ("SESSION_END" if self.now >= end-timedelta(minutes=10) or r["opened"][:10]!=self.day
                  else "STOP" if bid<=r["stop"] else "TARGET" if bid>=r["target"] else invalidation)
        if not reason:
            return
        sell, cost, net = self.exit_value(r, bid)
        r.update(status="CLOSED",closed=self.now.isoformat(),exit_reason=reason,sell=sell,exit_bid=bid,
                 costs=cost,net=net,R=round(net/r["initial_risk"],4))
        self.event(r,"EXIT",f"Simulated {reason} at ₹{sell} · net ₹{net} · {r['R']} R")

    def summary(self,day,prior=False,levels=None):
        closed = [r for r in self.closed() if r["closed"][:10]==day]
        triggered = [x for x in self.rows.values() if x.get("opened","")[:10]==day]
        blocked = [x["block"] for x in self.rows.values() if x["status"]=="BLOCKED" and x["signal_at"][:10]==day]
        moves = self.state.get("levels",{}).get(day,{})
        delta = {k:round(v["last"]-v["open"],2) for k,v in moves.items()}
        if levels:
            delta["NIFTY 50"] = round(levels["close"] - levels["open"], 2)
        changes = ", ".join(f"{k} {v:+,.2f}" for k, v in delta.items()) or "unavailable"
        move_label = "open-to-close" if levels else "moves"
        journal = day + ".csv"
        if prior and not (self.folder/journal).is_file():
            journal = "unavailable"
        message = (f"{day} · {move_label} {changes} · triggered {[x['strategy'] for x in triggered] or 'none'} "
                   f"· {len(closed)} closed · {sum(x['net']>0 for x in closed)} wins · simulated net ₹{metrics(closed)['net']} "
                   f"· risk blocks {blocked or 'none'} · journal {journal}")
        if prior:
            return message
        lesson = ("Resolve missing exit liquidity" if self.active("OPEN") else "Review losing setups before changing rules"
                  if any(x["net"]<0 for x in closed) else "Keep the approved rules and collect more observations")
        return message+f" · {len(self.active('OPEN'))} still open · {lesson}"

    def calendar(self,market):
        day,c = self.day,self.c
        today = self.now.date()
        hours = session(c,today)
        previous = self.state.get("session")
        if previous and previous!=day and previous!=self.state.get("reported"):
            self.alert(previous+"/post","POST",self.summary(previous))
            self.state["reported"]=previous
        if not hours or self.now<hours[0]-timedelta(minutes=45):
            return
        self.state["session"]=day
        prepared = self.state.get("prepared") == day
        if not prepared or (market.get("prior") and self.state.get("verified_pre") != day):
            prior = str(previous_session(today, lambda date: session(c, date)) or "unknown")
            levels = market.get("prior")
            if not levels or levels.get("date") != prior:
                levels = None
            events = [e for e in market.get("events",[]) if e.get("date")==day]
            detail = "NIFTY prior levels pending Zerodha history"
            if levels:
                detail = (f"NIFTY open {levels['open']:,.2f} / high {levels['high']:,.2f} / low {levels['low']:,.2f} / "
                          f"close {levels['close']:,.2f} · watch for a breakout beyond the prior range, "
                          "wait for confirmation inside it")
                self.state["verified_pre"] = day
            if not prepared or levels:
                # Append a single dated correction, preserving the original alert on upgrades.
                key, code = ("/pre-levels", "PRE_UPDATE") if prepared else ("/pre", "PRE")
                self.alert(day+key, code, f"{day} · prior {self.summary(prior,True,levels)} · {detail} "
                           f"· events {events or 'none supplied'} · watch {list(c['watchlist'])} and NIFTY options "
                           "· invalid on stop, stale depth, wide spread or signal expiry")
                self.state["prepared"] = day
        if self.now>=hours[1] and self.state.get("reported")!=day:
            self.alert(day+"/post","POST",self.summary(day))
            self.state["reported"]=day

    def ranked(self, market):
        frame = market.get("frame")
        trace = {}
        rows = rank(frame, market.get("quotes", {}), self.now, self.c,
                    self.state["version"], self.state["score"], limits=self.limits, trace=trace)
        if self.limits and frame is not None and len(frame):
            from app.opening_range import BAR_DURATION
            complete = frame.index[frame.index + BAR_DURATION <= self.now]
            if len(complete):
                stamp = (complete[-1]+BAR_DURATION).isoformat()
                # First eligible evaluation per completed bar. Preserve later fills in desk_signals.
                if self.state.get("screen_day") != self.day:
                    self.state.update(screen_day=self.day, screens={})
                if stamp not in self.state["screens"]:
                    event = dict(at=self.now.isoformat(),version=self.state["version"],
                                 reasons=trace,ranked=[r["id"] for r in rows])
                    self.state["screens"][stamp] = event
                    self.conn.execute("INSERT OR IGNORE INTO desk_screen_log VALUES (?,?)",(stamp,encode(event)))
        return rows

    def cycle(self,market):
        now,c = self.now,self.c
        window = phase(c,now)
        day = self.day
        quotes = market.get("quotes",{})
        self.state.update(message="No qualified trade.",phase=window,ready=False)
        self.calendar(market)
        for r in self.active("PENDING"):
            if now >= datetime.fromisoformat(r["expires"]):
                r.update(status="EXPIRED")
                self.event(r,"EXPIRED","Unfilled signal expired")
        if window=="OFF":
            return
        if market.get("event_error"):
            self.alert(day+"/events","DATA","Missing or invalid events source. Check local events files.")
        if market.get("auth_error"):
            self.alert(day+"/auth","LOGIN","Renew the Kite session in Setup")
        if window!="MARKET":
            return
        end = session(c,now.date())[1]
        for r in self.active("OPEN"):
            self.monitor(r,quotes.get(r["token"]),end)
        for name,token in c["watchlist"].items():
            q = quotes.get(str(token))
            if fresh(q,now,c["max_age"]):
                price = q["last"]
                levels = self.state.setdefault("levels",{}).setdefault(day,{})
                level = levels.setdefault(name,dict(open=price,high=price,low=price))
                level.update(last=price,high=max(level["high"],price),low=min(level["low"],price))
            else:
                self.alert(day+"/missing/"+name,"DATA","Missing or stale watchlist quote · "+name)
        healthy = market.get("healthy") and fresh(quotes.get("256265"),now,c["max_age"])
        if healthy and not any(q.get("side") and book(q,now,c) for q in quotes.values()):
            healthy=False
        self.state["ready"]=bool(healthy)
        if not healthy:
            if self.state.get("outage_day")!=day or not self.state.get("outage"):
                self.state["outage_day"]=day
                self.alert(now.isoformat()+"/feed","DATA","Feed unavailable or stale. Entries paused. Check Setup and connectivity.")
            self.state["outage"]=True
        else:
            self.state["outage"]=False
        for r in sorted(self.active("PENDING"),key=lambda r:-r["score"]):
            if not healthy or now>=end-timedelta(minutes=10):
                self.block(r,"Feed or session unavailable")
            else:
                self.enter(r,quotes.get(r["token"]))
        if not healthy or self.state["paused"]:
            return
        try:
            choices = self.ranked(market)
        except (ValueError,TypeError,KeyError,ArithmeticError):
            self.state["ready"]=False
            self.alert(day+"/bars","DATA","Invalid candle or contract data. Verify the feed.")
            return
        for r in choices:
            if r["id"] in self.rows:
                continue
            r.update(observed=quotes[r["token"]]["stamp"],created=now.isoformat())
            self.rows[r["id"]]=r
            self.event(r,"SUGGESTION",f"{r['direction']} · {r['reason']} · score {r['score']} · limit {r['entry']} "
                       f"SL {r['stop']} target {r['target']} qty {r['quantity']} RR {r['rr']} · expires {r['expires']}")
        if self.active("PENDING"):
            self.state["message"]="Waiting for entry condition"

    def step(self,now,market):
        if now.utcoffset() is None:
            raise ValueError("Timezone required")
        with self.lock, closing(self.connect()) as conn:
            self.now=now.astimezone(IST)
            self.day=str(self.now.date())
            self.conn=conn
            self.dirty=set()
            with conn:
                self.load(conn)
                self.cycle(market)
                if self.dirty and any(self.rows[k]["status"]=="CLOSED" for k in self.dirty):
                    self.propose(conn)
                self.save(conn)
            if self.dirty or self.state.get("session")!=getattr(self,"exported",None):
                self.export()

    def propose(self,conn):
        p=evaluate(self.closed(),self.state,self.c["minimum_sample"])
        self.state["proposal"]=p
        conn.execute("INSERT INTO desk_evidence(body) VALUES (?)",(encode(p),))

    def control(self,action,version=None):
        with self.lock, closing(self.connect()) as conn, conn:
            self.load(conn)
            self.dirty=set()
            s=self.state
            if action in ("pause","resume"):
                s["paused"]=action=="pause"
                if s["paused"]:
                    self.now=datetime.now(IST)
                    self.conn=conn
                    for r in self.active("PENDING"):
                        self.block(r,"Paused")
            elif action in ("approve","rollback") and not self.active("PENDING") and not self.active("OPEN"):
                if action=="approve":
                    p=evaluate(self.closed(),s,self.c["minimum_sample"])
                    if not p["validated"] or p!=s.get("proposal") or version!=p["version"]:
                        raise ValueError("Validation required")
                    s["history"].append([s["version"],s["score"]])
                    s.update(version=version,score=p["score"])
                elif s["history"] and version==s["version"]:
                    s["version"],s["score"]=s["history"].pop()
                else:
                    raise ValueError("No previous policy")
                s.pop("proposal",None)
                conn.execute("INSERT INTO desk_evidence(body) VALUES (?)",
                             (encode(dict(action=action,stamp=datetime.now(IST).isoformat(),version=s["version"])),))
            else:
                raise ValueError("Unknown action or active trades")
            self.save(conn)
        self.export()

    def export(self):
        with self.lock:
            days = {r["signal_at"][:10] for r in self.rows.values()}
            current=self.state.get("session")
            if current:
                days.add(current)
            fields = ("id symbol direction strategy version condition reason score signal_at created expires "
                      "contract_expiry status entry planned_fill stop target rr quantity risk reserve opened "
                      "entry_bid entry_ask buy initial_risk closed exit_bid sell costs exit_reason net R block simulated").split()
            for day in days:
                path=self.folder/(day+".csv")
                temp=path.with_suffix(".tmp")
                with temp.open("w",encoding="utf-8-sig",newline="") as f:
                    writer=csv.DictWriter(f,fieldnames=fields,extrasaction="ignore")
                    writer.writeheader()
                    writer.writerows(r for r in self.rows.values() if r["signal_at"][:10]==day)
                try:
                    temp.replace(path)
                except PermissionError:
                    self.exported=False
                    return
            self.exported=current

    def status(self, quotes=None, now=None):
        with self.lock,closing(self.connect()) as conn:
            self.load(conn)
            alerts=[json.loads(x[0]) for x in conn.execute("SELECT body FROM desk_alerts ORDER BY rowid DESC LIMIT 40")]
            # Marks belong to this response only. The journal records fills, never estimates.
            now = now or datetime.now(IST)
            opened, pending = self.active("OPEN"), self.active("PENDING")
            active = []
            for row in opened:
                q = (quotes or {}).get(row["token"])
                mark = None
                if self.executable_bid(row, q, now):
                    sell, cost, net = self.exit_value(row, q["bid"])
                    mark = dict(bid=q["bid"], last=q["last"], stamp=q["stamp"], sell=sell,
                                costs=cost, net=net, valid_until=(datetime.fromisoformat(q["stamp"])
                                + timedelta(seconds=self.c["max_age"])).isoformat())
                active.append(dict(row, mark=mark))
            state = dict(self.state)
            if opened:
                label = "position" if len(opened) == 1 else "positions"
                state["message"] = f"{len(opened)} open paper {label}. " + (
                    "Waiting for fresh bid depth." if any(not x["mark"] for x in active)
                    else "Monitoring exits.")
            elif pending:
                state["message"] = "Waiting for entry condition."
            elif state["paused"]:
                state["message"] = "Paper entries paused."
            elif state.get("phase") != "MARKET":
                state["message"] = "Outside the paper entry session."
            elif not state.get("ready"):
                state["message"] = "Waiting for fresh market data."
            else:
                state["message"] = "No new qualified signal."
            return dict(**state, orders=False,capital=self.c["capital"],risk_pct=self.c["risk_pct"],
                        limits=vars(self.limits) if self.limits else None,
                        active=active + sorted(pending,key=lambda x:-x["score"]),alerts=alerts,
                        webhook=bool(self.c["webhook"]),
                        queued=conn.execute("SELECT COUNT(*) FROM desk_alerts WHERE sent=0").fetchone()[0],
                        closed=self.closed()[-30:][::-1],groups=breakdown(self.closed()),
                        files=sorted([p.name for p in self.folder.glob("????-??-??.csv")],reverse=True))
