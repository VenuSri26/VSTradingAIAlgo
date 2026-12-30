import pandas as pd
import pytest

from app.paper_rules import IST, policy
from app.quant_archive import execute, observe
from app.quant_recurring import recurring, select, CHANNEL, PULLBACK, summarize, VARIANTS
from app.weekly_filters import new_signals
from app.weekly_v2 import quote


def candles(prices):
    index = pd.date_range("2026-04-01 09:15", periods=len(prices), freq="3min", tz=IST)
    c = pd.Series(prices,index=index)
    return pd.DataFrame(dict(open=c,close=c,high=c+.1,low=c-.1))


def test_channel_rearms_without_lookahead():
    f = candles([100]*10+[101,102,101,103,99,98,99,97])
    hits = [r for r in recurring(f) if r[1]==CHANNEL]
    assert [s["side"] for _,_,s in hits]==["LONG","LONG","SHORT"]
    assert [t.strftime("%H:%M") for t,_,_ in hits]==["09:48","09:57","10:09"]
    assert dict(new_signals(f))[CHANNEL]==hits[0][2]
    assert list(recurring(f.iloc[:14]))==hits[:2]
    with pytest.raises(ValueError):
        list(recurring(f.drop(f.index[3])))


@pytest.mark.parametrize("direction",[1,-1])
def test_pullback_requires_new_cross(direction):
    f = candles([100+direction*i for i in list(range(30))+[24,31,32,26,33]])
    hits = [s for _,name,s in recurring(f) if name==PULLBACK]
    assert [s["side"] for s in hits]==["LONG" if direction==1 else "SHORT"]*2
    assert dict(new_signals(f))[PULLBACK]==hits[0]


def test_selection_and_paired_exclusion():
    rows = [dict(occurrence=i,strategy=s,status="SCREENED",rejected={})
            for s in [CHANNEL,PULLBACK] for i in [1,2]]
    assert len(select(rows,"first"))==2
    assert len(select(rows,"both"))==4
    assert not select(rows,"weekly-v1")
    assert {r["strategy"] for r in select(rows,"breakouts")}=={CHANNEL}
    variants = {k:select(rows,k) for k in VARIANTS}
    bad = dict(variants,both=[dict(status="UNRESOLVED")])
    case = summarize({"a":{"x":variants},"b":{"x":bad}})["x"]
    assert case["excluded"]==["b"]
    assert all(v["sessions"]==1 for v in case["results"].values())


def test_same_bar_and_open_position_collisions():
    frame = candles(list(range(24980,25000)))
    t = frame.index[-1]+pd.Timedelta(minutes=3)
    cfg = policy(min_rr=2)
    expiry = "2026-04-07"
    raw = pd.DataFrame(dict(timestamp=pd.date_range(t,periods=6,freq="min"),strike=25000,
                       option_type="CE",volume=2600,close=68,open=68,high=68,low=[68]*4+[45,45]))
    sig = dict(side="LONG", reference_price=25000)
    def candidate(at,name):
        q = quote(raw.iloc[0],"CE",25000,expiry,65,at,5)
        return observe(frame,at,name,sig,{"1":q},cfg,"fixture",True,regime={"trend":"BULLISH","efficiency":1})
    rows = [candidate(t,CHANNEL),candidate(t,PULLBACK),candidate(t+pd.Timedelta(minutes=3),PULLBACK)]
    results = execute(frame,raw,expiry,65,t.normalize(),100000,5,True,cfg,rows)
    assert results[0]["status"]=="CLOSED" and results[0]["exit_reason"]=="STOP"
    assert results[0]["initial_risk"]<=1000 and results[0]["reserve"]<=5000
    assert [r["block"] for r in results[1:]]==["POSITION_LIMIT"]*2
