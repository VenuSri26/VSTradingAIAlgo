from datetime import datetime,timedelta
import csv

import pytest
from app.desk_replay import snapshot,replay
from app.desktop_stream import Stream,deliver
from app.paper_desk import PaperDesk
from app.paper_rules import IST,phase,policy

NOW=datetime(2026,12,28,9,36,tzinfo=IST)


def desk(path,**options):
    return PaperDesk(path/"test.db",path,policy(**options))


def test_full(tmp_path):
    result=replay(tmp_path)
    assert [r["code"] for r in result["alerts"]]==["POST","PRE","POST","EXIT","ENTRY","SUGGESTION","PRE"]
    assert "0 closed" in result["alerts"][0]["message"]
    with (tmp_path/"2026-12-28.csv").open(encoding="utf-8-sig") as f:
        row,=csv.DictReader(f)
        assert row["id"]==result["closed"][0]["id"]
        assert float(row["costs"])>40 and float(row["R"])>0
    assert result["groups"]["strategy / trend"]["n"]==1


@pytest.mark.parametrize("kind",["stale","missing","disconnect","pause","exposure","daily_loss","expiry"])
def test_blocks(tmp_path,kind):
    config={"exposure_pct":1} if kind=="exposure" else {"daily_loss_pct":.1} if kind=="daily_loss" else {}
    d=desk(tmp_path,**config)
    d.step(NOW,snapshot(NOW))
    later=NOW+timedelta(seconds=2)
    m=snapshot(later)
    if kind=="stale":
        m["quotes"]["100"]["stamp"]=(NOW-timedelta(minutes=1)).isoformat()
    elif kind=="missing":
        del m["quotes"]["100"]
    elif kind=="disconnect":
        m["healthy"]=False
    elif kind=="pause":
        d.control("pause")
        d=desk(tmp_path)
        assert d.state["paused"]
    elif kind=="expiry":
        d.step(later,snapshot(later,66,65.95))
        assert d.active("PENDING")
        later+=timedelta(seconds=100)
        m=snapshot(later)
    d.step(later,m)
    assert len(d.active("EXPIRED" if kind=="expiry" else "BLOCKED"))==1
    assert not d.active("OPEN")
    if kind=="pause":
        d.control("resume")
        assert not desk(tmp_path).state["paused"]


def test_stale_and_pause_do_not_fabricate_exit(tmp_path):
    d=desk(tmp_path)
    d.step(NOW,snapshot(NOW))
    t=NOW+timedelta(seconds=1)
    d.step(t,snapshot(t))
    d.control("pause")
    d.step(t+timedelta(seconds=20),snapshot(t,45,44))
    assert d.active("OPEN")
    t+=timedelta(seconds=21)
    d.step(t,snapshot(t,45,44))
    assert d.closed()[0]["exit_reason"]=="STOP"


def test_special_session():
    c=policy(sessions={"2026-12-27":["18:00","19:00"],"2026-12-28":None})
    assert phase(c,NOW)=="OFF"
    assert phase(c,NOW.replace(day=27,hour=18))=="MARKET"
    with pytest.raises(ValueError):
        policy(risk_pct=6)


def test_stream():
    stream=Stream(None,policy())
    ws=object()
    stream.ws=ws
    stream.connected=True
    stream.contracts[100]={"symbol":"TEST"}
    stream.receive(ws,[dict(instrument_token=100,exchange_timestamp=NOW,last_price=65,
                         depth=dict(buy=[dict(price=64,quantity=65)],sell=[dict(price=65,quantity=65)]))])
    assert stream.ticks["100"]["bid"]==64
    stream.disconnected(ws)
    assert not stream.ticks and not stream.connected


def test_outbox(tmp_path):
    d=desk(tmp_path,webhook="https://example.invalid")
    t=NOW.replace(hour=8,minute=45)
    d.step(t,{})
    calls=[]
    class Fake:
        def _send_webhook(self,row):
            calls.append(row["metadata"]["event_id"])
            if len(calls)==1:
                raise TimeoutError()
    deliver(d,Fake(),t)
    d=desk(tmp_path,webhook="https://example.invalid")
    d.step(t,{})
    deliver(d,Fake(),t+timedelta(seconds=61))
    deliver(d,Fake(),t+timedelta(seconds=62))
    assert calls==["2026-12-28/pre"]*2


def test_approval_and_rollback(tmp_path):
    d=desk(tmp_path,minimum_sample=2)
    with pytest.raises(ValueError):
        d.control("approve","weekly-v1-plus5")
    with d.connect() as db:
        import json
        for day in range(1,9):
            t=f"2026-12-{day:02d}"
            r=dict(id=t,status="CLOSED",version="weekly-v1",opened=t,closed=t,signal_at=t,
                   score=74 if day==5 else 90,net=-200 if day==5 else 100)
            db.execute("INSERT INTO desk_signals VALUES (?,?)",(t,json.dumps(r)))
        d.load(db)
        d.propose(db)
        d.dirty=set()
        d.save(db)
    assert d.state["proposal"]["validated"] and d.state["version"]=="weekly-v1"
    d.control("approve","weekly-v1-plus5")
    assert d.state["score"]==77
    d.control("rollback","weekly-v1-plus5")
    assert d.state["score"]==72

def test_stream_to_close_and_zero_day(tmp_path,monkeypatch):
    from app.desktop_stream import Runtime
    class Feed:
        def status(self):
            return dict(connected=True,fresh=True,reason=None)
        def get_option_chain(self,atm_range):
            return {}
        def get_ohlc(self,*args):
            return snapshot(NOW)["frame"]
    runtime=Runtime(tmp_path,tmp_path/"test.db",Feed(),None)
    stream=runtime.stream
    class Socket:
        MODE_FULL="full"
        def subscribe(self,ids):
            assert sorted(ids)==[100,256265]
        def set_mode(self,mode,ids):
            assert mode=="full"
    ws=Socket()
    stream.ws=ws
    stream.contracts={100:dict(symbol="SIM",side="CE",lot=65,tick=.05,strike=24050,expiry="2026-12-29"),
                      256265:dict(symbol="NIFTY 50")}
    monkeypatch.setattr(stream,"sync",lambda *_:None)
    stream.opened(ws,None)
    for when in [NOW,NOW+timedelta(seconds=1),NOW.replace(hour=15,minute=20)]:
        stream.receive(ws,[dict(instrument_token=256265,exchange_timestamp=when,last_price=24066),
                           dict(instrument_token=100,exchange_timestamp=when,last_price=65,
                                depth=dict(buy=[dict(price=64.95,quantity=325)],sell=[dict(price=65,quantity=325)]))])
        runtime.desk.step(when,runtime.sample(when))
    assert runtime.desk.closed()[0]["exit_reason"]=="SESSION_END"
    assert runtime.desk.closed()[0]["net"]<0
    stream.disconnected(ws)
    stream.opened(ws,None)
    assert not stream.ticks


def test_absent_login_and_calendar(tmp_path):
    d=desk(tmp_path)
    t=NOW.replace(hour=8,minute=30)
    for _ in range(2):
        d.step(t,dict(auth_error=True,events=[dict(date="2026-12-28",title="Test event")]))
    d.step(NOW,dict(healthy=False,auth_error=True))
    d.step(NOW.replace(hour=15,minute=30),{})
    alerts=d.status()["alerts"]
    assert sum(a["code"]=="LOGIN" for a in alerts)==1
    assert "Test event" in alerts[-1]["message"]
    assert "0 closed" in alerts[0]["message"]
    assert not d.rows


def test_position_mark_matches_exit_without_changing_journal(tmp_path):
    d = desk(tmp_path)
    d.step(NOW, snapshot(NOW))
    assert "Waiting for entry" in d.status()["message"]
    filled = NOW + timedelta(seconds=2)
    d.step(filled, snapshot(filled))
    journal = tmp_path / "2026-12-28.csv"
    before = journal.read_bytes()
    now = filled + timedelta(seconds=2)
    market = snapshot(now, 110, 109.95)
    quotes = market["quotes"]
    status = d.status(quotes, now)
    assert status["message"] == "1 open paper position. Monitoring exits."
    row = status["active"][0]
    assert row["status"] == "OPEN" and row["buy"] != row["entry"]
    mark = row["mark"]
    assert mark["bid"] == 109.95 and mark["net"] > 0
    assert "mark" not in d.active("OPEN")[0]
    for bad in ({}, {"symbol":"wrong"}, {"bid_qty":0}, {"stamp":filled.isoformat()},
                {"stamp":(now-timedelta(seconds=11)).isoformat()}):
        ticks = {"100":dict(quotes["100"], **bad)} if bad else {}
        result = d.status(ticks, now)
        assert result["active"][0]["mark"] is None
        assert "Waiting for fresh bid" in result["message"]
    assert journal.read_bytes() == before
    d.step(now, market)
    result = d.status(quotes, now)
    assert not result["active"]
    closed = result["closed"][0]
    assert closed["exit_reason"] == "TARGET"
    for key in ("sell", "costs", "net"):
        assert closed[key] == mark[key]
