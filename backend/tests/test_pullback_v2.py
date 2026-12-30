import pandas as pd
import pytest

from app.market_time import IST
from app.pullback_v2 import MONTHS, LATER, holdout, index_gate, option_gate, replay, VERSION
from app.weekly_v2 import windows


def test_calendar_rejects_previously_used_sessions():
    fresh = {d for _,_,days in holdout(MONTHS+LATER) for d in days}
    assert not fresh.intersection(d for _,_,days in windows() for d in days)
    with pytest.raises(ValueError):
        list(holdout(("2026-04-07",)))
    with pytest.raises(ValueError):
        list(holdout(MONTHS+MONTHS))


def test_signed_trend_and_normal_volatility_only():
    bull = dict(bars=20,efficiency=.25,atr_bps=10)
    assert index_gate(bull,"CE") is None
    assert index_gate(bull,"PE")=="TREND"
    assert index_gate(dict(bull,efficiency=-.5),"PE") is None
    assert index_gate(dict(bull,bars=19),"CE")=="TREND"
    for atr in (5,15):
        assert index_gate(dict(bull,atr_bps=atr),"CE")=="VOLATILITY"


def test_option_vwap_excludes_current_and_future():
    idx = pd.date_range("2026-04-01 09:15",periods=5,freq="min",tz=IST)
    bars = pd.DataFrame(dict(close=[10,10,12,100,1],high=[11,11,13,101,2],
                             low=[9,9,11,99,1],volume=[520,520,1040,100000,100000]),index=idx)
    reason,e = option_gate(bars,idx[3],65)
    assert option_gate(bars.tz_convert("Asia/Kolkata"),idx[3],65)==(reason,e)
    assert reason is None and e["option_vwap"]==11 and e["min_lots_3m"]==8
    assert option_gate(bars.drop(idx[1]),idx[3],65)[0]=="INCOMPLETE_VWAP"
    assert option_gate(bars.assign(volume=455),idx[3],65)[0]=="LIQUIDITY"
    assert option_gate(bars.assign(close=10,high=11,low=9),idx[3],65)[0]=="VWAP"


def test_replay_v2_isolation():
    prices = [25000+i*2 for i in list(range(30))+[24,31,32,26,33]]
    idx = pd.date_range("2026-04-01 09:15",periods=len(prices),freq="3min",tz=IST)
    c = pd.Series(prices,index=idx)
    spot = pd.DataFrame(dict(open=c,close=c,high=c+8,low=c-8))
    raw = pd.DataFrame(columns=["timestamp","option_type","strike"])
    cases = replay(spot,raw,"2026-04-07",65,idx[0].normalize())
    for arms in cases.values():
        assert len(arms["pullback-v2"])==2
        assert all(r["strategy"]==VERSION and r["status"]=="SCREENED" for r in arms["pullback-v2"])
        assert all(r["strategy"]!=VERSION for r in arms["weekly-v1"])
        assert len(arms["combined"])==len(arms["weekly-v1"])+2
