"""Read-only KiteTicker subscriptions. No broker client enters the paper engine."""
import asyncio
from contextlib import closing
from datetime import datetime, timedelta
import json
from threading import RLock
from time import monotonic

from app.notification_delivery import NotificationDelivery
from app.paper_rules import IST, phase, session, policy, DEFAULTS
from app.paper_desk import PaperDesk
from app.shadow_desk import ShadowDesk, comparison


class Stream:
    def __init__(self, vault, config):
        self.vault,self.c=vault,config
        self.lock=RLock()
        self.ws=None
        self.connected=False
        self.generation=None
        self.contracts={}
        self.ticks={}
        self.retry=0
        self.last=0

    def opened(self,ws,response):
        with self.lock:
            if ws is not self.ws:
                ws.close()
                return
            self.connected=True
            self.last=monotonic()
            tokens=list(self.contracts)
            ws.subscribe(tokens)
            ws.set_mode(ws.MODE_FULL,tokens)

    def disconnected(self,ws,*args):
        with self.lock:
            if ws is self.ws:
                self.connected=False
                self.ticks.clear()

    def receive(self,ws,ticks):
        with self.lock:
            if self.ws is not ws or not self.connected:
                return
            for t in ticks:
                token=t.get("instrument_token")
                stamp=t.get("exchange_timestamp")
                if token not in self.contracts or not isinstance(stamp,datetime):
                    continue
                stamp=stamp.astimezone(IST).isoformat()
                if self.ticks.get(str(token),{}).get("stamp","")>stamp:
                    continue
                depth=t.get("depth") or {}
                bid=(depth.get("buy") or [{}])[0]
                ask=(depth.get("sell") or [{}])[0]
                self.ticks[str(token)]=dict(self.contracts[token],stamp=stamp,last=t.get("last_price"),
                    volume=t.get("volume_traded"),atp=t.get("average_traded_price"),
                    bid=bid.get("price"),ask=ask.get("price"),bid_qty=bid.get("quantity"),ask_qty=ask.get("quantity"))
                self.last=monotonic()

    def stop(self):
        with self.lock:
            ws,self.ws=self.ws,None
            self.connected=False
            self.ticks.clear()
        if ws:
            ws.close()

    def sync(self,chain,active):
        from app.kite_socket import KiteTicker
        generation=self.vault.path.stat().st_mtime_ns
        atm=chain["atm"]
        contracts={token:dict(symbol=name) for name,token in self.c["watchlist"].items()}
        for side in ("CE","PE"):
            for leg in chain["chain"][side]:
                if abs(leg["strike"]-atm)<=50*self.c["strikes"]:
                    contracts[int(leg["instrument_token"])]=dict(symbol=leg["tradingsymbol"],side=side,
                        strike=leg["strike"],expiry=leg["expiry"],tick=leg["tick_size"],lot=leg["lot_size"])
        for r in active:
            token=int(r["token"])
            if token not in contracts and r["contract_expiry"]>=str(datetime.now(IST).date()):
                contracts[token]=dict(symbol=r["symbol"],tick=r["tick"],lot=r["quantity"])
        if self.ws and (generation!=self.generation or monotonic()-self.last>75):
            self.stop()
        with self.lock:
            old=set(self.contracts)
            self.contracts=contracts
            if self.ws:
                if self.connected and old!=set(contracts):
                    self.ticks={k:v for k,v in self.ticks.items() if int(k) in contracts}
                    ws=self.ws
                    removed=list(old-set(contracts))
                    if removed:
                        ws.unsubscribe(removed)
                    ws.subscribe(list(contracts))
                    ws.set_mode(ws.MODE_FULL,list(contracts))
                return
            if monotonic()<self.retry:
                return
            self.retry=monotonic()+15
            pair=self.vault.session(None)
            if not pair:
                return
            ws=KiteTicker(*pair,reconnect=True)
            ws.on_connect=self.opened
            ws.on_ticks=self.receive
            ws.on_error=ws.on_close=ws.on_noreconnect=self.disconnected
            self.ws=ws
            self.generation=generation
            self.last=monotonic()
            ws.connect(threaded=True)


def deliver(desk,sender,now):
    with closing(desk.connect()) as conn,conn:
        row=conn.execute("SELECT id,body FROM desk_alerts WHERE sent=0 AND (retry IS NULL OR retry<=?) ORDER BY rowid LIMIT 1",
                         (now.isoformat(),)).fetchone()
        if not row:
            return
        key,raw=row
        item=json.loads(raw)
        try:
            sender._send_webhook(dict(code=item["code"],severity="INFO",message=item["message"],
                action="Paper only",metadata=dict(event_id=key,stamp=item["stamp"])))
        except Exception:
            conn.execute("UPDATE desk_alerts SET retry=? WHERE id=?",((now+timedelta(minutes=1)).isoformat(),key))
        else:
            conn.execute("UPDATE desk_alerts SET sent=1 WHERE id=?",(key,))


class Runtime:
    def __init__(self,home,db,feed,vault):
        path=home/"paper.json"
        if not path.exists():
            path.write_text(json.dumps(DEFAULTS,indent=2),encoding="utf-8")
        self.c=policy(**json.loads(path.read_text(encoding="utf-8-sig")))
        self.home,self.feed=home,feed
        feed.bounds=lambda day: session(self.c,day)
        from app.quant_guard import Limits
        limits=Limits(planned_pct=self.c["planned_loss_pct"],loss_pct=min(3,self.c["daily_loss_pct"]),
                      count=self.c["max_daily_trades"],min_rr=max(2,self.c["min_rr"]))
        self.desk=PaperDesk(db,home/"journal",self.c)
        self.desk.limits=limits
        self.shadow = None
        self.shadow_error = None
        try:
            self.shadow = ShadowDesk(home, self.c)
            self.shadow.limits=limits
        except Exception as exc:
            self.shadow_error = type(exc).__name__
        self.stream=Stream(vault,self.c)
        self.monitor=None
        self.monitor_error=None
        self.info={}
        self.cache={}
        self.sender=NotificationDelivery(str(home/"paper-outbox.jsonl"),webhook_url=self.c["webhook"])

    def window(self,now):
        return phase(self.c,now)

    def sample(self,now):
        window=self.window(now)
        result=dict(healthy=False,quotes={})
        if window=="OFF":
            self.stream.stop()
            return result
        state=self.feed.status()
        result["auth_error"]=state["reason"] in ("SESSION_REJECTED","SESSION_MISSING","SESSION_UNAVAILABLE","SESSION_ACCESS_ERROR")
        if self.cache.get("day")!=now.date():
            self.cache=dict(day=now.date(),events=[])
            for source in self.c["events"]:
                path=(self.home/"events"/source).resolve()
                try:
                    if path.parent!=(self.home/"events").resolve() or path.suffix!=".json":
                        raise ValueError("Invalid event source")
                    events=json.loads(path.read_text(encoding="utf-8-sig"))
                    if not isinstance(events,list) or not all(isinstance(e,dict) and "date" in e for e in events):
                        raise ValueError("Invalid events")
                    self.cache["events"].extend(events)
                except (OSError,ValueError):
                    self.cache["event_error"]=True
        result["event_error"]=self.cache.get("event_error",False)
        result["events"]=self.cache["events"]
        # A late login or transient history failure must not freeze a partial PRE.
        if (state["connected"] and not self.cache.get("prior")
                and monotonic() >= self.cache.get("prior_retry", 0)):
            self.cache["prior_retry"] = monotonic() + 60
            try:
                self.cache["prior"] = self.feed.prior_levels(now)
            except Exception:
                self.cache["prior"] = None
        result["prior"] = self.cache.get("prior")
        if window!="MARKET":
            self.stream.stop()
            return result
        if not state["connected"]:
            self.stream.stop()
            return result
        if monotonic()>=self.cache.get("sync",0):
            self.cache["sync"]=monotonic()+10
            with self.desk.lock:
                active=self.desk.active("OPEN")+self.desk.active("PENDING")
            if getattr(self, "shadow", None) is not None:
                with self.shadow.lock:
                    active += self.shadow.active("OPEN") + self.shadow.active("PENDING")
            self.stream.sync(self.feed.get_option_chain(atm_range=20),active)
        with self.stream.lock:
            result.update(quotes=dict(self.stream.ticks),healthy=self.stream.connected and state["fresh"])
        if result["healthy"]:
            try:
                frame=self.feed.get_ohlc("3m",126)
                start,_=session(self.c,now.date())
                frame=frame.loc[frame.index>=start]
                if len(frame) and (frame.index[0]!=start or not frame.index.to_series().diff().dropna().eq(timedelta(minutes=3)).all()):
                    raise ValueError("Gap")
                result["frame"]=frame
                if now>=start+timedelta(minutes=4) and (frame.empty or now-frame.index[-1]>=timedelta(minutes=7)):
                    result["healthy"]=False
            except Exception:
                result["healthy"]=False
        return result

    def status(self):
        with self.stream.lock:
            quotes = dict(self.stream.ticks) if self.stream.connected else {}
        now = datetime.now(IST)
        result = dict(self.desk.status(quotes, now), stream=self.info)
        try:
            if self.shadow is not None and not self.shadow_error:
                result["comparison"] = comparison(self.desk, self.shadow, result, quotes, now)
            else:
                result["shadow_error"] = self.shadow_error or "Unavailable"
        except Exception as exc:
            result["shadow_error"] = type(exc).__name__
        return result

    def tick(self):
        try:
            market=self.sample(datetime.now(IST))
        except Exception as exc:
            market=dict(healthy=False,quotes={},error=type(exc).__name__)
        now=datetime.now(IST)
        if self.window(now)=="PRE_MARKET" and not self.feed.status()["checked_at"] and not market.get("auth_error"):
            if now < session(self.c,now.date())[0]-timedelta(minutes=44):
                return
        self.process(now, market)

    def process(self, now, market):
        self.desk.step(now,market)
        if self.shadow is not None:
            try:
                self.shadow.observe(now, market, self.desk.state["paused"])
                self.shadow_error = None
            except Exception as exc:
                self.shadow_error = type(exc).__name__
        self.info=dict(checked=now.isoformat(),connected=self.stream.connected,healthy=self.desk.state.get("ready",False),
                       instruments=len(self.stream.contracts),error=market.get("error"),
                       quotes={name:market["quotes"].get(str(token),{}).get("last")
                               for name,token in self.c["watchlist"].items()})

        # Observation failures cannot veto, enter or close a paper trade.
        try:
            if self.monitor is None:
                from app.opportunities import Monitor
                self.monitor=Monitor(self.home/"opportunities.db")
            self.monitor.process(now,market,self.desk)
            self.monitor_error=None
        except Exception as exc:
            self.monitor_error=type(exc).__name__

    async def dispatch(self):
        while self.c["webhook"]:
            try:
                await asyncio.to_thread(deliver,self.desk,self.sender,datetime.now(IST))
            except Exception:
                await asyncio.sleep(10)
            await asyncio.sleep(2)

    async def run(self):
        delivery=asyncio.create_task(self.dispatch())
        try:
            while True:
                try:
                    await asyncio.to_thread(self.tick)
                except Exception as exc:
                    self.info=dict(error=type(exc).__name__,healthy=False)
                await asyncio.sleep(1 if self.window(datetime.now(IST))=="MARKET" else 15)
        finally:
            delivery.cancel()
            self.stream.stop()
