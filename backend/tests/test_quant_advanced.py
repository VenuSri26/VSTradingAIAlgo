from datetime import datetime,timedelta
import numpy as np
import pytest

from app.paper_rules import IST, policy
from app.quant_guard import guard, Limits, audit_quote
from app.quant_validation import split_events, uniqueness, barrier, expected, predict, measure
from app.quant_context import decision, REQUIRED, WEIGHTS, internals, shift, pair_stats, budget, surface
from app.quant_study import feasible
from app.desk_replay import snapshot
from app.desktop_stream import Runtime
from app.greeks import _bs_price

NOW=datetime(2026,12,28,9,36,tzinfo=IST)


def test_budget():
    def check(loss=999,rr=2,rows=()):
        return guard(Limits(),100000,65,loss,rr,rows,NOW)
    assert not check()
    assert check(1001)=="PLANNED_LOSS"
    assert check(rr=1.99)=="REWARD_RISK"
    closed=dict(opened=NOW.isoformat(),closed=NOW.isoformat(),status="CLOSED",net=-2500)
    assert check(rows=[closed])=="DAILY_LOSS"
    assert check(rows=[closed]*3)=="DAILY_COUNT"
    assert check(rows=[dict(closed,status="OPEN")])=="POSITION_LIMIT"
    with pytest.raises(ValueError):
        policy(planned_loss_pct=1.01)
    with pytest.raises(ValueError):
        policy(max_daily_trades=4)
    assert feasible(65,100000,10)==dict(lot=65,minimum=1004.79,eligible=0)
    assert budget(100000,[-.02]*20,2,.05,.5)["limit"]<100


def test_live_path_no_orders_or_duplicate(tmp_path):
    class Feed:
        pass
    def boot():
        return Runtime(tmp_path,tmp_path/"db",Feed(),None)
    rt=boot()
    for sec in (0,2,3):
        t=NOW+timedelta(seconds=sec)
        rt.process(t,snapshot(t))
    rt=boot()
    assert len(rt.desk.active("OPEN"))==1
    assert len(rt.desk.state["screens"])==1
    for sec in (5,7):
        t=NOW+timedelta(seconds=sec)
        m=snapshot(t,40,39.95)
        if sec==5:
            m["quotes"]["100"]["bid_qty"]=30
        rt.process(t,m)
        assert len(rt.desk.active("OPEN"))==int(sec==5)
    assert rt.desk.closed()[0]["R"] < -1
    assert not rt.desk.status()["orders"]


def test_quote_checks():
    q=snapshot(NOW)["quotes"]["100"]
    assert audit_quote(q,NOW,policy())[0] is None
    assert audit_quote(q,NOW+timedelta(seconds=30),policy())[0]=="STALE"
    assert audit_quote(dict(q,bid_qty=1),NOW,policy())[0]=="DEPTH"
    assert audit_quote(dict(q,bid=50),NOW,policy())[0]=="SPREAD"
    assert audit_quote(dict(q,bid=float("nan")),NOW,policy())[0]=="DEPTH"


def test_purging():
    x=np.arange(30)
    for train,test in split_events(x,x+2):
        assert all(abs(i-j)>3 for i in train for j in test)
    assert len(list(split_events(x,x)))==10
    for train,test in split_events(x,x+2,held=1,forward=True):
        assert train.max()+3<test.min()
    assert list(uniqueness([1,1],[2,2]))==[.5,.5]
    with pytest.raises(ValueError):
        list(split_events(x,x,folds=20,held=10))


def test_target_stop_timeout():
    assert barrier([(95,111,100)],100,5,1)==("STOP",1)
    assert barrier([(99,111,100)],100,5,1)==("TARGET",1)
    assert barrier([(99,101,100)],100,5,1)==("SESSION_END",1)
    with pytest.raises(ValueError):
        barrier([],100,5,1)
    assert expected([.95,.05],[1,-25],[1,1])["net_ev"]<0
    with pytest.raises(ValueError):
        expected([1.1,-.1],[1,1],[1,1])


def test_forecast_abstention():
    def event(i):
        stamp=(NOW+timedelta(days=i)).isoformat()
        return dict(signal_at=stamp,closed=stamp,status="CLOSED",strategy="trend",version="a",
            score=80+i%3,liquidity={"spread_pct":.3},direction="BUY PE",
            features=dict(atr_bps=8,efficiency=.4),exit_reason=["TARGET","STOP","SESSION_END"][i%3],
            net=[30,-10,-3][i%3])
    rows=[event(i) for i in range(100)]
    assert predict(rows,event(5))["n"]==5
    result=predict(rows,event(100))
    assert result["decision"]=="NO_TRADE"
    assert sum(result["probabilities"].values())==pytest.approx(1)
    assert "OUT_OF_DISTRIBUTION" in predict(rows,dict(event(100),score=100))["reasons"]
    assert measure([], [0]*20)["expectancy"] is None


def test_vetoes():
    e=dict(symbol="NIFTY",direction="BUY CE",signal_at=NOW.isoformat(),expires=(NOW+timedelta(minutes=1)).isoformat())
    a=[dict(component=k,at=NOW,expires=NOW+timedelta(seconds=5),instrument=e["symbol"],
            quality="OK",value=1,family=k,abstain=False) for k in WEIGHTS]
    g=dict.fromkeys(REQUIRED,True)
    g["kill_switch"]=False
    for k in REQUIRED:
        out=decision(e,a,dict(g,**{k:False},llm_override=True),NOW)
        assert out["score_v2"]==100 and out["decision"]=="NO_TRADE"
    assert decision(e,a,{},NOW)["decision"]=="HALT_TRADING"
    assert decision(e,a+a,g,NOW)["decision"]=="NO_TRADE"
    assert decision(e,a,g,NOW+timedelta(seconds=10))["decision"]=="NO_TRADE"


def test_fixture_surface():
    rows=[dict(strike=k,side="CE",expiry=NOW+timedelta(days=12),at=NOW,lot=65,oi=12,
               bid=_bs_price("c",25000,k,12/365,.06,.2)-.1,
               ask=_bs_price("c",25000,k,12/365,.06,.2)+.1) for k in (24950,25000,25050)]
    data=surface(rows,25000,NOW,.06)
    assert data["gamma_range"][0]<0<data["gamma_range"][1]
    assert data["walls"]["PE"] is None
    with pytest.raises(ValueError):
        surface([dict(rows[0],bid=30000,ask=30000)],25000,NOW,.06)
    with pytest.raises(ValueError):
        surface(rows,25000,NOW+timedelta(minutes=1),.06)


def test_fixture_context():
    rows=[{"from":NOW.date(),"until":(NOW+timedelta(days=1)).date(),"at":NOW,"price":p,"prior":10,
           "vwap":10,"ma":10,"weight":.5,"symbol":s} for s,p in [("X",12),("Y",9)]]
    assert internals(rows,NOW,["X","Y"])["advances"]==1
    with pytest.raises(ValueError):
        internals(rows,NOW,["X","Z"])
    assert shift([1]*20+[10])["detected"]
    x=np.arange(1,30)
    assert pair_stats(2*x+np.sin(x),x)["correlation"]>.99

def test_limits_across_sessions_and_restart(tmp_path):
    class Feed:
        pass
    def boot():
        return Runtime(tmp_path,tmp_path/"book.db",Feed(),None)
    rt=boot()
    rt.process(NOW,snapshot(NOW,74,73.95))
    assert not rt.desk.active("PENDING")
    assert next(iter(rt.desk.state["screens"].values()))["reasons"]["PLANNED_LOSS"]
    assert boot().desk.state["screens"]==rt.desk.state["screens"]
    closed=dict(opened=NOW.isoformat(),closed=NOW.isoformat(),status="CLOSED",net=100)
    assert guard(Limits(),100000,50,600,2,[closed]*3,NOW+timedelta(days=1)) is None


def test_trigger_then_disconnect(tmp_path):
    class Feed:
        pass
    rt=Runtime(tmp_path,tmp_path/"book.db",Feed(),None)
    rt.process(NOW,snapshot(NOW))
    assert rt.desk.active("PENDING")
    rt.process(NOW+timedelta(seconds=1),dict(healthy=False,quotes={}))
    assert not rt.desk.active("OPEN")
    assert rt.desk.active("BLOCKED")[0]["block"]=="Feed or session unavailable"


def test_agents_and_missing_data():
    from app.quant_context import assess
    e=dict(id="test",signal_at=NOW.isoformat(),expires=(NOW+timedelta(seconds=60)).isoformat(),
           direction="BUY PE",strategy="trend",condition="STRONG_BEARISH",features={"volatility":"NORMAL"},
           version="test",source="SIMULATED")
    result=assess(e,dict(reasons=["SPARSE"]))
    assert result["mode"]=="RESEARCH_ONLY" and result["decision"]=="NO_TRADE"
    assert not result["risk_approved"] and len(result["evidence"])==10


def test_finite_lab():
    from app.quant_lab import adaptive,offline_actions,optimize,stress,matched_effect
    rows=[dict(net=5,friction=1,buy=20,quantity=10,exit_reason="STOP",score=82,strategy="S",
               condition="A",status="CLOSED",signal_at=(NOW+timedelta(days=i)).isoformat(),
               closed=(NOW+timedelta(days=i)).isoformat()) for i in range(80)]
    assert adaptive({r["closed"][:10]:[r] for r in rows})[0]["n"]==79
    assert len(optimize(rows)["trials"])<=5
    assert offline_actions(rows[:60],rows[60:])["accepted"]==20
    assert stress(rows)[-1]["net"]<0
    assert matched_effect([dict(stratum="A",treated=True,outcome=2),
        dict(stratum="A",treated=False,outcome=1)])==dict(strata=1,association=1,causal=False)


def test_registry_and_invalid_inputs(tmp_path):
    import json,sqlite3
    from contextlib import closing
    from app.quant_study import run
    for name,spread in [("quant",5),("quant",10),("quant",20),("sensitivity",10)]:
        days={str(NOW.date()):{cap:{name:[]} for cap in ("10000","100000")}}
        (tmp_path/f"{name}-{spread}.json").write_text(json.dumps(dict(hashes={"one":"hash"},
                            days=days,half_bps=spread,seconds=0,missing=[])))
    result=run(tmp_path)
    assert result["mode"]=="RESEARCH_ONLY" and len(result["cases"])==6
    assert run(tmp_path)["id"]==result["id"]
    with closing(sqlite3.connect(tmp_path/"quant-research.db")) as db:
        assert db.execute("select count(*) from trials").fetchone()[0]==1
    (tmp_path/"quant-10.json").write_text('{"hashes":{}}')
    with pytest.raises(ValueError):
        run(tmp_path)
