"""Desktop paper policy. Values are estimates for research, never broker instructions."""
from datetime import datetime, time, timedelta
from math import isfinite
import pandas as pd

from app.market_time import IST, is_regular_nse_fo_day
from app.option_opening_range import _fees, _fill_price, strike_and_side
from app.risk_replay import plan
from app.research_regime import describe
from app.strategy_choice import candidates
from app.opening_range import BAR_DURATION

DEFAULTS = dict(capital=100000, risk_pct=5, daily_loss_pct=3, exposure_pct=10, max_open=1,
                min_score=72, min_rr=1.5, spread_pct=1, max_age=10, lifetime=90,
                planned_loss_pct=1, max_daily_trades=3,
                minimum_sample=30, strategies=["reentry","trend"], strikes=20,
                watchlist={"NIFTY 50":256265}, sessions={}, events=[], webhook="")


def policy(**changes):
    c = {**DEFAULTS, **changes}
    if set(c) != set(DEFAULTS):
        raise ValueError("Unknown paper setting")
    limits = dict(planned_loss_pct=(.01,1),max_daily_trades=(1,3),capital=(100,1e9),risk_pct=(1,5),daily_loss_pct=(.01,5),exposure_pct=(.1,100),
                  max_open=(1,10), min_score=(0,100),min_rr=(1,10),spread_pct=(.01,10),
                  max_age=(1,60),lifetime=(5,180),minimum_sample=(2,10000),strikes=(1,20))
    for key,(lo,hi) in limits.items():
        if type(c[key]) not in (int,float) or not lo <= c[key] <= hi or (key in ("max_daily_trades","max_open","minimum_sample","strikes") and type(c[key]) != int):
            raise ValueError("Invalid " + key)
    if not c["strategies"] or set(c["strategies"]) - {"trend","reentry"}:
        raise ValueError("Unsupported strategy")
    if (c["watchlist"].get("NIFTY 50") != 256265 or len(c["watchlist"]) > 200
            or any(type(i) != int or i <= 0 for i in c["watchlist"].values())):
        raise ValueError("Invalid instrument tokens")
    for day,hours in c["sessions"].items():
        if hours is not None:
            a,b = session(c,datetime.fromisoformat(day).date())
            if a >= b or b-a < timedelta(minutes=20):
                raise ValueError("Invalid session")
    if c["webhook"] and not c["webhook"].startswith("https://"):
        raise ValueError("HTTPS webhook required")
    return c


def session(c, day):
    hours = c["sessions"].get(str(day), ["09:15","15:30"] if is_regular_nse_fo_day(day) else None)
    if not hours:
        return None
    return tuple(datetime.combine(day,time.fromisoformat(h),IST) for h in hours)


def phase(c, now):
    now = now.astimezone(IST)
    hours = session(c,now.date())
    if hours:
        start,end = hours
        if start-timedelta(minutes=45) <= now < end+timedelta(minutes=30):
            return "PRE_MARKET" if now < start else "MARKET" if now < end else "POST_MARKET"
    return "OFF"


def fresh(q, now, age):
    try:
        stamp = datetime.fromisoformat(q["stamp"])
        return (stamp.tzinfo is not None and 0 <= (now-stamp).total_seconds() <= age
                and isfinite(q["last"]) and q["last"] > 0)
    except (KeyError, TypeError, ValueError):
        return False


def book(q, now, c):
    if not fresh(q,now,c["max_age"]):
        return False
    try:
        return (0 < q["bid"] <= q["ask"] and isfinite(q["ask"])
                and all(isfinite(q[k]) for k in ("bid_qty","ask_qty","lot","tick"))
                and min(q["bid_qty"],q["ask_qty"]) >= q["lot"] > 0 and q["tick"] > 0)
    except (KeyError,TypeError):
        return False


def fees(buy,sell,qty):
    return round(sum(_fees(buy,sell,qty).values()),2)


def rank(frame, quotes, now, c, version, threshold, *, limits=None, trace=None):
    def reject(reason):
        if trace is not None:
            trace[reason] = trace.get(reason, 0) + 1
    if frame is None or len(frame) < 6:
        reject("WARMUP")
        return []
    opening,closing = session(c,now.date())
    frame = frame.loc[(frame.index >= opening) & (frame.index + BAR_DURATION <= now)]
    if len(frame) < 6 or now >= closing-timedelta(minutes=15):
        reject("WARMUP_OR_CUTOFF")
        return []
    stamp = frame.index[-1]+BAR_DURATION
    if now-stamp >= timedelta(seconds=c["lifetime"]):
        reject("SIGNAL_WINDOW_CLOSED")
        return []
    signals = candidates(frame, start=opening)
    regime = describe(frame,stamp)
    ranked = []
    for name in c["strategies"]:
        sig = signals.get(name)
        if not sig or pd.Timestamp(sig["confirmed_at"]) != stamp:
            reject(name + ("_FIRST_EVENT_PASSED" if sig else "_NO_SETUP"))
            continue
        atm,side = strike_and_side(sig)
        quality = (min(1,abs(regime["efficiency"])/.65) if name=="trend"
                   else 1-min(1,abs(regime["efficiency"])))
        choices = []
        for token,q in quotes.items():
            if q.get("side") != side:
                continue
            if not book(q,now,c):
                reject("DEPTH_OR_AGE")
                continue
            distance = (q["strike"]-atm)*(1 if side=="CE" else -1)
            if not 0 <= distance <= 50*c["strikes"] or q["expiry"] < str(now.date()):
                continue
            bid,ask,lot,tick = (q[k] for k in ("bid","ask","lot","tick"))
            spread = 100*(ask-bid)/ask
            if spread > c["spread_pct"] or bid <= .5:
                reject("SPREAD")
                continue
            levels = plan(ask,tick,lot,c["capital"],c["risk_pct"],weekly=True,debit_cap=True,max_lots=1)
            if not levels:
                reject("LOT_BUDGET")
                continue
            buy = levels["buy"]
            cost = (buy-bid+.5)*lot+fees(buy,bid,lot)
            if cost > ask*lot*.03:
                reject("ROUND_TRIP_COST")
                continue
            if limits and levels["planned_risk"] > c["capital"]*limits.planned_pct/100:
                reject("PLANNED_LOSS")
                continue
            target = _fill_price(levels["target"],tick,buying=False)
            rr = ((target-buy)*lot-fees(buy,target,lot))/levels["planned_risk"]
            depth = min(q["ask_qty"],q["bid_qty"])/lot
            score = round(35*quality+20*min(depth/5,1)+20*(1-spread/c["spread_pct"])+25*min(rr/2,1),2)
            if score < threshold or rr < (limits.min_rr if limits else c["min_rr"]):
                reject("SCORE_OR_RR")
                continue
            choices.append(dict(id=f"{stamp.isoformat()}-{name}", symbol=q["symbol"],token=str(token),
                direction="BUY "+side,strategy=name,version=version,score=score,condition=regime["trend"],
                reason=("Two aligned closes" if name=="trend" else "Band reentry and RSI reversal")
                       +f", {regime['trend']}, normal volatility, {depth:g} lots, {spread:.2f}% spread",
                entry=ask,planned_fill=buy,stop=levels["stop"],target=round(levels["target"],6),
                quantity=lot,rr=round(rr,3),risk=levels["planned_risk"],reserve=levels["debit_reserve"],
                signal_at=stamp.isoformat(),expires=(stamp+timedelta(seconds=c["lifetime"])).isoformat(),
                contract_expiry=q["expiry"],tick=tick,status="PENDING",simulated=True))
        if choices:
            ranked.append(max(choices,key=lambda x:x["score"]))
        else:
            reject(name+"_NO_CONTRACT")
    return sorted(ranked,key=lambda x:-x["score"])
