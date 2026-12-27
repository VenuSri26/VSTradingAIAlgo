"""Desktop analysis only. The feed exposes market reads and no order interface."""
import asyncio
from datetime import datetime, time
import json
import math

import pandas as pd

from app.market_time import IST, is_regular_nse_fo_day, nse_index_session_bounds
from app.opening_range import BAR_DURATION
from app.option_opening_range import strike_and_side, _fees
from app.research_regime import describe
from app.risk_replay import plan
from app.strategy_choice import candidates


def phase(now):
    local = now.astimezone(IST)
    if not is_regular_nse_fo_day(local.date()) or not time(8, 30) <= local.time() < time(16):
        return "OFF"
    start, end = nse_index_session_bounds(local.date())
    return "PRE_MARKET" if local < start else "MARKET" if local < end else "POST_MARKET"


def observe(signal, chain, now, max_age, capital):
    atm, side = strike_and_side(signal)
    for leg in sorted(chain["chain"][side], key=lambda leg: abs(leg["strike"] - atm)):
        strike = leg["strike"]
        if not 0 <= (strike - atm) * (1 if side == "CE" else -1) <= 1000:
            continue
        bid, ask = leg.get("bid"), leg.get("ask")
        lot, tick = leg.get("lot_size"), leg.get("tick_size")
        if not all(x and math.isfinite(x) and x > 0 for x in (bid, ask, lot, tick)) or bid > ask:
            continue
        if not leg.get("quote_timestamp"):
            continue
        stamp = datetime.fromisoformat(leg["quote_timestamp"])
        if stamp.tzinfo is None or not 0 <= (now - stamp).total_seconds() <= max_age:
            continue
        order = plan(ask, tick, lot, capital, 5, weekly=True, debit_cap=True, max_lots=1)
        if order:
            cost = (order["buy"] - bid + .5) * lot + sum(_fees(order["buy"], bid, lot).values())
            return dict(status="HIGH_COST" if cost > ask * lot * .03 else "OBSERVATION_ONLY",
                        side=side, strike=strike, expiry=chain["expiry"], bid=bid, ask=ask,
                        debit=order["debit_reserve"], cost_pct=round(100 * cost / (ask * lot), 2))
    return dict(status="NO_FRESH_AFFORDABLE_QUOTE")


def analyze(feed, now):
    window = (getattr(feed,"schedule",None) or phase)(now)
    result = dict(phase=window, checked=now.isoformat(), orders=False)
    if window == "OFF":
        return result
    status = feed.status()
    result.update(connected=status["connected"], fresh=status["fresh"], reason=status["reason"])
    if not status["connected"]:
        return result
    result.update(spot=feed.get_spot(), vix=feed.get_vix(), exchange=status["oldest_quote"])
    if window != "MARKET" or not status["fresh"]:
        return result
    frame = feed.get_ohlc("3m", 126)
    start, _ = feed.bounds(now.date()) if hasattr(feed,"bounds") else nse_index_session_bounds(now.date())
    frame = frame.loc[(frame.index >= start) & (frame.index + BAR_DURATION <= now)]
    if frame.empty or now - (frame.index[-1] + BAR_DURATION) >= BAR_DURATION:
        return dict(result, reason="WAITING_FOR_COMPLETED_BAR")
    stamp = frame.index[-1] + BAR_DURATION
    result.update(bar=stamp.isoformat(), regime=describe(frame, stamp))
    choices = candidates(frame, start=start)
    signals = {k:v for k,v in choices.items() if k in ("trend","reentry")
               and pd.Timestamp(v["confirmed_at"]) == stamp}
    if not signals:
        return dict(result, reason="NO_NEW_SETUP")
    chain = feed.get_option_chain(atm_range=20)
    result["signals"] = {name: {str(cap): observe(signal, chain, now, feed.max_age, cap)
                                for cap in (10000,100000)} for name,signal in signals.items()}
    return result


async def watch(feed, folder, state):
    while True:
        now = datetime.now(IST)
        try:
            snapshot = await asyncio.to_thread(analyze, feed, now)
            if feed.schedule(datetime.now(IST)) != snapshot["phase"]:
                continue
            if snapshot["phase"] != "OFF":
                folder.mkdir(exist_ok=True)
                with (folder / f"{now.date()}.jsonl").open("a", encoding="utf-8") as out:
                    out.write(json.dumps(snapshot, allow_nan=False) + "\n")
            state["latest"] = snapshot
        except Exception as exc:
            state["latest"] = dict(phase=feed.schedule(now), checked=now.isoformat(), orders=False,
                                   reason="ANALYSIS_UNAVAILABLE", error=type(exc).__name__)
        await asyncio.sleep(30)
