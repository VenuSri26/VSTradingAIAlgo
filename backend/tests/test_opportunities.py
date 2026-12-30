from datetime import datetime,timedelta
from struct import pack,pack_into
import pandas as pd

from app.desk_replay import snapshot
from app.desktop_stream import Runtime
from app.kite_socket import decode
from app.opportunities import Monitor
from app.paper_rules import IST
from app.pullback_v2 import VERSION

NOW=datetime(2026,12,28,9,36,tzinfo=IST)


def runtime(p):
    return Runtime(p,p/"desk.db",type("Feed",(),{})(),None)


def test_atp_depth_and_day_volume():
    body=bytearray(184)
    pack_into(">IIIII",body,0,123,6800,65,6775,6500)
    pack_into(">I",body,60,int(NOW.timestamp()))
    pack_into(">IIH",body,64,130,6795,1)
    pack_into(">IIH",body,124,65,6800,1)
    tick,=decode(pack(">HH",1,184)+body)
    assert tick["average_traded_price"]==67.75 and tick["volume_traded"]==6500
    assert tick["depth"]["buy"][0]["price"]==67.95


def test_rejected_and_followed_after_restart(tmp_path):
    rt=runtime(tmp_path)
    for _ in range(2):
        rt.process(NOW,snapshot(NOW,70,60))
    assert not rt.monitor_error and not rt.desk.rows
    m=Monitor(tmp_path/"opportunities.db")
    def row():
        rows=m.report(NOW)["rows"]
        assert len(rows)==4
        return next(x for x in rows if x["strategy"]=="weekly-v1")
    r=row()
    assert r["rejections"]["SPREAD"]==1 and r["quote"]["spread"]==10
    t=NOW+timedelta(minutes=1)
    m.process(t,snapshot(t,75,74),rt.desk)
    assert row()["moves"]["1"]["change"]==4
    t=NOW+timedelta(minutes=5)
    m.process(t,snapshot(NOW),rt.desk)
    assert "5" not in row()["moves"]
    t=NOW+timedelta(minutes=15)
    market=snapshot(t)
    market["quotes"]["100"]["symbol"]="Different"
    m.process(t,market,rt.desk)
    m.process(t+timedelta(seconds=21),{},rt.desk)
    assert row()["moves"]["5"] is None and row()["moves"]["15"] is None
    assert not rt.desk.rows


def test_pullback_warmup_and_completed_minutes(tmp_path):
    m=Monitor(tmp_path/"m.db")
    q=snapshot(NOW)["quotes"]["100"]
    assert m.liquidity("100",q,NOW)[0]=="VOLUME_WARMUP"
    for i in range(5):
        t=NOW-timedelta(minutes=3-i,seconds=1)
        m.collect({"100":dict(q,stamp=t.isoformat(),volume=i*520,atp=60 if i<4 else 80)},t,10)
    reason,e=m.liquidity("100",q,NOW)
    assert not reason and e["min_volume"]==520 and e["atp"]==60
    assert m.liquidity("100",dict(q,lot=75),NOW)[0]=="LIQUIDITY"


def test_pullback_is_observation_only(tmp_path):
    rt=runtime(tmp_path)
    prices=[24000+i*2 for i in list(range(30))+[24,31]]
    idx=pd.date_range(NOW.replace(minute=15),periods=len(prices),freq="3min")
    t=idx[-1]+timedelta(minutes=3)
    market=snapshot(t)
    c=pd.Series(prices,index=idx)
    market["frame"]=pd.DataFrame(dict(open=c,close=c,low=c-8,high=c+8))
    rt.process(t,market)
    assert not rt.monitor_error
    r=next(r for r in rt.monitor.report(t)["rows"] if r["strategy"]=="Pullback v2")
    assert r["rejections"]["VOLUME_WARMUP"]==1
    assert all(VERSION not in k and "pullback" not in k for k in rt.desk.rows)


def test_all_horizons_keep_original_ask(tmp_path):
    rt=runtime(tmp_path)
    rt.process(NOW,snapshot(NOW,70,60))
    for n in (1,5,15):
        t=NOW+timedelta(minutes=n,seconds=2)
        rt.monitor.process(t,snapshot(t,71+n,70+n),rt.desk)
    rows=Monitor(tmp_path/"opportunities.db").report(NOW)["rows"]
    moves=next(r for r in rows if r["strategy"]=="weekly-v1")["moves"]
    assert {k:v["change"] for k,v in moves.items()}=={"1":1,"5":5,"15":15}


def test_monitor_error_does_not_block_paper(tmp_path):
    rt=runtime(tmp_path)
    rt.monitor=object()
    rt.process(NOW,snapshot(NOW))
    assert rt.monitor_error and rt.desk.active("PENDING") and not rt.desk.status()["orders"]
