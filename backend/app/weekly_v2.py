"""Offline weekly-v1 vs weekly-v2. Never imported by the running desk."""
from argparse import ArgumentParser
from collections import Counter
import csv
from hashlib import sha256
import json
from math import ceil
from pathlib import Path

import numpy as np
import pandas as pd

from app.market_time import IST
from app.paper_desk import PaperDesk
from app.paper_rules import policy, rank, strike_and_side, fees
from app.risk_replay import plan
from app.research_regime import describe
from app.strategy_choice import candidates
from app.strategy_study import windows
from app.weekly_replay import candles, TICK, BAR_DURATION

MINUTE = pd.Timedelta(minutes=1)
CAPITALS = (10_000, 100_000)
VERSIONS = ("weekly-v1", "weekly-v2")


def confirmation(history, side):
    """Only completed Nifty bars up to the signal. Symmetric CE and PE gates."""
    sign = 1 if side == "CE" else -1
    opening = history.iloc[:5]
    edge = float(opening.high.max() if sign == 1 else opening.low.min())
    last = history.iloc[-1]
    regime = describe(history, history.index[-1] + BAR_DURATION)
    quality = sign * regime["efficiency"] / .65
    atr = regime["atr_bps"] * last.close / 10000
    tests = {
        "continuation": sign * (last.close - history.close.iloc[-2]) > 0,
        "candle_direction": sign * (last.close - last.open) > 0,
        "buffer": sign * (last.close - edge) >= .25 * atr,
        "quality": quality >= .60,
    }
    return edge, [key for key, passed in tests.items() if not passed]


def bid_ask(price, half_bps):
    # Concession on each side, rounded outwards to NSE ticks.
    ticks = round(price / TICK)
    width = max(1, ceil(ticks * half_bps / 10000))
    return round(max(1, ticks-width)*TICK, 2), round((ticks+width)*TICK, 2)


def quote(bar, side, strike, expiry, lot, stamp, half_bps):
    bid, ask = bid_ask(bar.close, half_bps)
    depth = int(bar.volume) // (4 * lot) * lot
    return dict(symbol=f"NIFTY-{expiry}-{strike}-{side}", side=side, strike=strike,
                expiry=expiry, tick=TICK, lot=lot, stamp=stamp.isoformat(),
                last=float(bar.close), bid=bid, ask=ask, bid_qty=depth, ask_qty=depth)


class ReplayBook(PaperDesk):
    """In-memory entry checks identical to the desk, without SQLite or delivery."""
    def __init__(self, config, day):
        self.c, self.day = config, str(day.date())
        self.rows, self.state = {}, {"paused": False}

    def event(self, row, code, detail):
        row["last_event"] = code


def exit_trade(row, option, index, start, edge, half_bps):
    """Scan after entry. Execute on the first sufficiently liquid minute after trigger."""
    cutoff = start.normalize() + pd.Timedelta(hours=15, minutes=20)
    end = cutoff + 10 * MINUTE
    closes = dict(zip(index.index + BAR_DURATION, index.close))
    sign = 1 if row["direction"] == "BUY CE" else -1
    reason = None
    for stamp in pd.date_range(start, end, freq=MINUTE, inclusive="left"):
        if reason is None:
            if stamp >= cutoff:
                reason = "SESSION_END"
            elif edge is not None and stamp in closes and sign * (closes[stamp] - edge) <= 0:
                reason = "RANGE_RECLAIM"
        if stamp not in option.index:
            return dict(row, status="UNRESOLVED", issue="missing_exit_minute")
        bar = option.loc[stamp]
        if reason:
            if bar.volume < 4 * row["quantity"]:
                continue
            bid = bid_ask(bar.open, half_bps)[0]
            sell, cost, net = PaperDesk.exit_value(row, bid)
            friction = round(cost + (row["buy"] - row["entry_mid"] + bar.open - sell)
                             * row["quantity"], 2)
            return dict(row, status="CLOSED", exit_reason=reason, closed=stamp.isoformat(),
                        sell=sell, fees=cost, friction=friction, net=net,
                        R=round(net/row["initial_risk"], 4))
        if bar.volume <= 0:
            continue
        # Stop first if both thresholds occur inside the same minute.
        if bid_ask(bar.low, half_bps)[0] <= row["stop"]:
            reason = "STOP"
        elif bid_ask(bar.high, half_bps)[0] >= row["target"]:
            reason = "TARGET"
    return dict(row, status="UNRESOLVED", issue="no_liquid_exit")


def cost_window(lot, capital, half_bps):
    """Necessary, not sufficient, premium bounds before depth and scoring tests."""
    possible = []
    for i in range(1, int(capital * .05 / lot / TICK) + 1):
        bid, ask = bid_ask(i*TICK, half_bps)
        if bid <= .5 or 100*(ask-bid) > ask:
            continue
        order = plan(ask, TICK, lot, capital, 5, weekly=True, max_lots=1, debit_cap=True)
        if order:
            buy = order["buy"]
            if (buy-bid+.5)*lot + fees(buy,bid,lot) <= .03*ask*lot:
                possible.append(ask)
    return dict(ticks=len(possible), low=min(possible, default=None), high=max(possible, default=None))


def opportunities(frame, raw, expiry, lot, half_bps):
    # The candidate generator emits only the first event of each family.
    # Recompute the actual rank from the prefix, never from future candles.
    signals = candidates(frame)
    for name in ("trend", "reentry"):
        if name not in signals:
            continue
        signal = signals[name]
        stamp = pd.Timestamp(signal["confirmed_at"])
        history = frame.loc[frame.index + BAR_DURATION <= stamp]
        atm, side = strike_and_side(signal)
        step = 50 if side == "CE" else -50
        strikes = [atm + step * n for n in range(21)]
        last = raw.loc[(raw.timestamp == stamp-MINUTE) & (raw.option_type == side)]
        by_strike = {int(b.strike): b for b in last.itertuples()}
        quotes = {str(k): quote(by_strike[k], side, k, expiry, lot, stamp, half_bps)
                  for k in strikes if k in by_strike and by_strike[k].volume >= 4*lot}
        edge, failed = confirmation(history, side) if name == "trend" else (None, [])
        yield stamp, name, side, history, quotes, edge, failed


def session_rows(frame, raw, expiry, lot, day, half_bps):
    events = sorted(opportunities(frame, raw, expiry, lot, half_bps), key=lambda e: e[0])
    for capital in CAPITALS:
        cfg = policy(capital=capital, risk_pct=5, sessions={str(day.date()): ["09:15", "15:30"]})
        books = {v: ReplayBook(cfg, day) for v in VERSIONS}
        ranked = []
        for stamp, name, side, history, quotes, edge, failed in events:
            picks = rank(history, quotes, stamp, dict(cfg, strategies=[name]), VERSIONS[0], cfg["min_score"])
            pick = picks[0] if picks else {}
            ranked.append((stamp, -pick.get("score", 0), name, side, pick, edge, failed, bool(quotes)))
        for version, book in books.items():
            records = []
            for stamp, _, name, side, pick, edge, failed, observed in sorted(ranked):
                row = dict(pick, version=version, strategy=name, signal_at=stamp.isoformat())
                records.append(row)
                if not pick:
                    row.update(status="SCREENED" if observed else "NO_LIQUID_QUOTE")
                    continue
                option = raw.loc[(raw.option_type == side) & (raw.strike == int(row["token"]))].set_index("timestamp")
                if version == "weekly-v2" and name == "trend":
                    gates = failed.copy()
                    before = stamp - BAR_DURATION - MINUTE
                    if before not in option.index or option.at[before, "volume"] <= 0:
                        gates.append("missing_momentum")
                    elif option.at[stamp-MINUTE, "close"] <= option.at[before, "close"]:
                        gates.append("premium_momentum")
                    if gates:
                        row.update(status="VETO", gates=gates)
                        continue
                else:
                    edge = None
                fill_time = stamp + MINUTE
                if any(x["status"] == "UNRESOLVED" or pd.Timestamp(x["closed"]) > fill_time
                       for x in book.rows.values()):
                    row.update(status="POSITION_LIMIT")
                    continue
                if stamp not in option.index:
                    row.update(status="UNRESOLVED", issue="missing_entry_minute")
                    continue
                bar = option.loc[stamp]
                if bar.volume < 4*lot:
                    row.update(status="THIN_ENTRY")
                    continue
                row.update(observed=stamp.isoformat(), entry_mid=float(bar.close))
                book.now = fill_time
                book.enter(row, quote(bar, side, int(row["token"]), expiry, lot, fill_time, half_bps))
                if row["status"] == "PENDING":
                    row.update(status="LIMIT_NOT_MET")
                if row["status"] == "OPEN":
                    assert max(row["reserve"], row["initial_risk"]) <= capital*.05
                    row.update(exit_trade(row, option, frame, fill_time, edge, half_bps))
                    book.rows[row["id"]] = row
            yield dict(day=str(day.date()), expiry=expiry, lot=lot, capital=capital, version=version,
                       half_bps=half_bps, events=records)


def stats(days):
    events = [r for d in days for r in d["events"]]
    trades = sorted((r for r in events if r["status"] == "CLOSED"), key=lambda r: r["closed"])
    net = [r["net"] for r in trades]
    equity = np.cumsum([0.] + net)
    total = round(sum(net), 2)
    cost = round(sum(r["friction"] for r in trades), 2)
    return dict(days=len(days), signals=len(events), trades=len(net), wins=sum(x > 0 for x in net),
                net=total, fees=round(sum(r["fees"] for r in trades), 2), costs=cost,
                expectancy=round(total/len(net), 2) if net else None,
                drawdown=round(float(max(np.maximum.accumulate(equity)-equity)), 2),
                double_cost=round(total-cost, 2), exits=Counter(r["exit_reason"] for r in trades),
                outcomes=Counter(r["status"] for r in events),
                vetoes=Counter(g for r in events for g in r.get("gates", [])),
                breaches=sum(r["net"] < -d["capital"]*.05 for d in days
                             for r in d["events"] if r["status"] == "CLOSED"))


def compare(rows):
    summary = []
    for spread in sorted({d["half_bps"] for d in rows}):
        for cap in CAPITALS:
            sample = [d for d in rows if d["capital"] == cap and d["half_bps"] == spread]
            bad = {d["day"] for d in sample if any(r["status"] == "UNRESOLVED" for r in d["events"])}
            for period in ("2025", "2026", "all"):
                paired = [d for d in sample if d["day"] not in bad and
                          (period == "all" or d["day"].startswith(period))]
                for v in VERSIONS:
                    summary.append(dict(version=v, capital=cap, period=period, half_bps=spread,
                                        excluded=sorted(s for s in bad if period=="all" or s.startswith(period)),
                                        **stats([d for d in paired if d["version"] == v])))
    return summary


def run(folder, output):
    import pyarrow.parquet as pq
    hashes = {}

    def load(name, start, end):
        path = folder / (name+".parquet")
        hashes[path.name] = sha256(path.read_bytes()).hexdigest()
        df = pq.read_table(path).to_pandas()
        return df.loc[df.timestamp.between(start, end)].drop_duplicates()

    calendar = list(windows())
    spot = candles(load("NIFTY", calendar[0][2][0], calendar[-1][2][-1]+pd.Timedelta(hours=16)))
    rows, seen, incomplete = [], set(), []
    for expiry, lot, days in calendar:
        raw = load(expiry, days[0], days[-1]+pd.Timedelta(hours=16))
        if not (raw.symbol.eq("NIFTY").all() and raw.expiry.astype(str).eq(expiry).all()
                and raw.option_type.isin(["CE","PE"]).all() and (raw.volume % lot == 0).all()):
            raise ValueError(f"Unexpected contract or lot size {expiry}")
        if raw.duplicated(["timestamp", "strike", "option_type"]).any():
            raise ValueError(f"Conflicting minutes {expiry}")
        valid = (np.isfinite(raw[["open","high","low","close","volume"]]).all(axis=1)
                 & (raw.volume >= 0) & (raw.low > 0) & raw.open.between(raw.low, raw.high)
                 & raw.close.between(raw.low, raw.high))
        raw = raw.loc[valid].sort_values("timestamp")
        for day in days:
            if day in seen:
                raise ValueError("Overlapping sessions")
            seen.add(day)
            frame = spot.loc[spot.index.normalize() == day]
            options = raw.loc[raw.timestamp.between(day,day+pd.Timedelta(hours=16))]
            if len(frame) != 125 or options.empty:
                incomplete.append(str(day.date()))
                continue
            for spread in (10, 20, 5):
                rows.extend(session_rows(frame, options, expiry, lot, day, spread))
    summary = compare(rows)
    output.parent.mkdir(parents=True, exist_ok=True)
    bounds = [dict(capital=c, lot=l, half_bps=b, **cost_window(l,c,b))
              for c in CAPITALS for l in (65,75) for b in (5,10,20)]
    trades = [dict(day=d["day"], capital=d["capital"], half_bps=d["half_bps"], **e)
              for d in rows for e in d["events"] if e["status"] == "CLOSED"]
    with output.with_suffix(".csv").open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(trades[0]) if trades else ["day","net"])
        writer.writeheader()
        writer.writerows(trades)
    output.write_text(json.dumps(dict(sources=hashes, incomplete=incomplete, summary=summary, cost_windows=bounds,
                                      rows=rows), default=str, allow_nan=False), encoding="utf-8")
    print("Scheduled",len(seen),"incomplete",incomplete)
    for r in summary:
        if r["capital"] == 100000 or r["period"] == "all":
            print(*(r[k] for k in ("half_bps", "period", "capital", "version", "days", "signals",
                                  "trades", "wins", "net", "drawdown", "double_cost", "exits")))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    run(args.folder, args.output)
