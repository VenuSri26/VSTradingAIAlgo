"""Local, read-only journal research. Never feeds execution or approvals."""
import csv
import json
import sqlite3
from collections import defaultdict
from contextlib import closing
from datetime import datetime
from pathlib import Path
from statistics import mean

from app.paper_rules import IST


def context(r):
    return tuple(r[k] for k in ("version", "strategy", "direction", "condition"))


def average(rows):
    return round(mean(r["R"] for r in rows), 4) if rows else None


def study(rows, minimum):
    """Expanding-window estimates. Freeze all features before the signal day."""
    history = defaultdict(list)
    baseline = defaultdict(list)
    forecasts = {}
    tests = defaultdict(list)
    signals, exits = defaultdict(list), defaultdict(list)
    for r in rows:
        signals[r["signal_at"][:10]].append(r)
        if r["status"] == "CLOSED":
            exits[r["closed"][:10]].append(r)
    for day in sorted(signals.keys() | exits.keys()):
        for r in signals[day]:
            key = context(r)
            prior = history[key]
            errors = tests[key]
            enough = len(prior) >= minimum
            evidence = dict(
                prior_count=len(prior), prior_wins=sum(x["net"] > 0 for x in prior),
                prior_stops=sum(x["exit_reason"] == "STOP" for x in prior),
                prior_mean_R=average(prior), baseline_R=average(baseline[key[0]]),
                prior_ids=" | ".join(x["id"] for x in prior),
                prior_examples=" | ".join(
                    f"{x['signal_at'][:16]} {x.get('symbol','')} {x['exit_reason']} {x['R']}R"
                    for x in prior[-5:]),
                tests=len(errors), model_mae_R=None, baseline_mae_R=None,
                validation=f"Collect {minimum-len(prior)} more matching closes" if not enough
                else f"Collect {max(0, minimum-len(errors))} more forward outcomes")
            if errors:
                evidence.update(model_mae_R=round(mean(x for x, _ in errors), 4),
                                baseline_mae_R=round(mean(y for _, y in errors), 4))
            if len(errors) >= minimum:
                better = evidence["model_mae_R"] < evidence["baseline_mae_R"]
                evidence["validation"] = ("Lower forecast error · review only" if better
                                          else "No forecast improvement")
            forecasts[r["id"]] = evidence
        for r in exits[day]:
            key = context(r)
            prediction = forecasts[r["id"]]
            if prediction["prior_count"] >= minimum:
                tests[key].append((abs(r["R"] - prediction["prior_mean_R"]),
                                   abs(r["R"] - prediction["baseline_R"])))
            history[key].append(r)
            baseline[key[0]].append(r)
    return forecasts


def lesson(r):
    if r.get("block"):
        return "Check the rejected condition against the journal before counting a fill."
    if r["status"] == "EXPIRED":
        return "Entry expired. Check entry price and depth during signal lifetime."
    if r["status"] != "CLOSED":
        return "Await a recorded exit before evaluating this setup."
    if r["exit_reason"] == "STOP":
        return ("Loss exceeded initial risk. Check bid gaps, slippage and fees."
                if r["R"] < -1 else "Stop reached. Compare entry confirmation with prior stops.")
    if r["net"] <= 0 < r["net"] + r["costs"]:
        return "Fees erased the gross gain. Compare round-trip costs with expected reward."
    return "Compare net R with earlier matches and verify on later sessions."


def sheets(rows, days, minimum):
    evidence = study(rows, minimum)
    daily = defaultdict(list)
    for r in rows:
        day = r["signal_at"][:10]
        daily[day].append(r)
        if r.get("closed") and r["closed"][:10] != day:
            daily[r["closed"][:10]].append(r)
    for day in sorted(days.keys() | daily.keys(), reverse=True):
        reports = days.get(day, set())
        items = []
        for r in daily[day]:
            item = dict(r)
            if item.get("closed") and item["closed"][:10] > day:
                for field in ("closed", "sell", "exit_bid", "net", "costs", "R", "exit_reason"):
                    item.pop(field, None)
                item["status"] = "OPEN"
            items.append(dict(item, **evidence[r["id"]], lesson=lesson(item)))
        closed = [x for x in items if x["status"] == "CLOSED"]
        yield dict(day=day, post="POST" in reports, data_alerts=sum(k.startswith("DATA/") for k in reports),
                   signals=sum(x["signal_at"][:10] == day and x["status"] != "VETO" for x in items),
                   exits=len(closed), net=round(sum(x["net"] for x in closed), 2),
                   fees=round(sum(x["costs"] for x in closed), 2), items=items,
                   summary=("Review recorded outcomes and outstanding setups." if items else
                            "No setups recorded. Verify feed coverage before drawing conclusions."))


def snapshot(db):
    with closing(sqlite3.connect(Path(db).resolve().as_uri()+"?mode=ro", uri=True)) as con:
        con.execute("BEGIN")
        rows = [json.loads(x[0]) for x in con.execute("SELECT body FROM desk_signals ORDER BY id")]
        days = defaultdict(set)
        briefings = {}
        for key, body in con.execute("SELECT id,body FROM desk_alerts"):
            alert = json.loads(body)
            code = alert["code"]
            if code in ("PRE", "PRE_UPDATE", "POST"):
                day = key[:10]
                label = "post" if code == "POST" else "pre"
                if code != "PRE" or label not in briefings.get(day, {}):
                    briefings.setdefault(day, {})[label] = alert["message"]
            if code in ("PRE", "POST"):
                days[key[:10]].add(code)
            elif code == "DATA":
                days[alert["stamp"][:10]].add("DATA/"+key)
    return rows, days, briefings


FIELDS = ("day post data_alerts signals exits net fees summary").split()
DETAIL = ("id version symbol strategy direction condition signal_at score status block reason "
          "entry stop target quantity opened buy closed sell exit_reason costs net R lesson prior_examples "
          "prior_count prior_wins prior_stops prior_mean_R baseline_R tests model_mae_R "
          "baseline_mae_R validation prior_ids").split()


def export(path, sheet):
    temp = path.with_suffix(".tmp")
    with temp.open("w", encoding="utf-8-sig", newline="") as out:
        writer = csv.writer(out)
        writer.writerow(["day_"+k if k in DETAIL else k for k in FIELDS]+DETAIL)
        for item in sheet["items"] or [{}]:
            fields = [sheet[k] for k in FIELDS]+[item.get(k) for k in DETAIL]
            writer.writerow(["'"+x if isinstance(x, str) and x.lstrip().startswith(("=", "+", "-", "@"))
                             else x for x in fields])
    temp.replace(path)


class Learning:
    def __init__(self, desk):
        self.db = desk.db
        self.folder = desk.folder.parent / "learning"
        self.minimum = desk.c["minimum_sample"]
        self.previous = None
        self.published = {}
        self.result = {}
        self.archive = ()

    def refresh(self):
        rows, days, briefings = snapshot(self.db)
        if (rows, days, briefings) != self.previous:
            self.folder.mkdir(parents=True, exist_ok=True)
            reports = list(sheets(rows, days, self.minimum))
            locked = []
            for sheet in reports:
                path = self.folder / (sheet["day"]+".csv")
                if self.previous and self.published.get(sheet["day"]) == sheet and path.exists():
                    continue
                try:
                    export(path, sheet)
                except PermissionError:
                    locked.append(sheet["day"])
                else:
                    self.published[sheet["day"]] = sheet
            # Publish a complete generation, including days whose CSV is locked.
            self.archive = tuple(dict(s, briefings=briefings.get(s["day"], {})) for s in reports)
            self.result = dict(latest=reports[0] if reports else None,
                               days=[s["day"] for s in reports if s["day"] not in locked],
                               locked=locked, minimum=self.minimum,
                               briefings=briefings.get(reports[0]["day"], {}) if reports else {})
            if not locked:
                self.previous = rows, days, briefings
        return dict(self.result, checked=datetime.now(IST).isoformat())
