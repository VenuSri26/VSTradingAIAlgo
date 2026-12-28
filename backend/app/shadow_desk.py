"""Read-only stream consumer. Own ledger, no order adapter or notification sender."""
from collections import deque
from datetime import datetime, timedelta

from app.opening_range import BAR_DURATION
from app.paper_desk import PaperDesk
from app.paper_rules import fresh, phase
from app.weekly_confirmation import confirmation


class ShadowDesk(PaperDesk):
    initial_version = "weekly-v2"

    def __init__(self, home, config):
        root = home / "shadow" / self.initial_version
        self.samples = {}
        self.checked = None
        self.observations = 0
        super().__init__(root / "paper.db", root / "journal", dict(config, webhook=""))

    def observe(self, now, market, paused):
        # Keep only pre-boundary ticks. Never substitute the post-signal premium.
        if market.get("healthy") and phase(self.c, now) == "MARKET":
            for token, q in market.get("quotes", {}).items():
                if not q.get("side") or not fresh(q, now, self.c["max_age"]):
                    continue
                key = (token, q["symbol"])
                samples = self.samples.setdefault(key, deque(maxlen=600))
                stamp = datetime.fromisoformat(q["stamp"])
                if not samples or stamp > samples[-1][0]:
                    samples.append((stamp, q["last"]))
            cutoff = now - timedelta(minutes=6)
            self.samples = {k: v for k, v in self.samples.items() if v[-1][0] >= cutoff}
        self.step(now, dict(market, entries_paused=paused))
        self.checked = now.isoformat()
        if self.state.get("ready"):
            self.observations += 1

    def premium(self, row, boundary):
        for stamp, price in reversed(self.samples.get((row["token"], row["symbol"]), ())):
            if stamp < boundary:
                if (boundary-stamp).total_seconds() <= self.c["max_age"]:
                    return price
                break
        return None

    def cycle(self, market):
        self.state["paused"] = market["entries_paused"]
        if self.state["paused"]:
            for row in self.active("PENDING"):
                self.block(row, "Paused")
        self.frame = market.get("frame")
        super().cycle(market)
        if self.state.get("ready") and self.state.get("comparison_day") != self.day:
            self.state.update(comparison_day=self.day, started=self.now.isoformat())

    def ranked(self, market):
        accepted = []
        for row in super().ranked(market):
            if row["id"] in self.rows:
                continue
            if row["strategy"] == "trend":
                stamp = datetime.fromisoformat(row["signal_at"])
                history = self.frame.loc[self.frame.index + BAR_DURATION <= stamp]
                side = "CE" if row["direction"] == "BUY CE" else "PE"
                edge, gates = confirmation(history, side)
                previous = self.premium(row, stamp - BAR_DURATION)
                last = self.premium(row, stamp)
                row.update(edge=edge, premium_previous=previous, premium_close=last)
                if previous is None or last is None:
                    gates.append("missing_momentum")
                elif last <= previous:
                    gates.append("premium_momentum")
                if gates:
                    row.update(status="VETO", created=self.now.isoformat(), simulated=True,
                               block=", ".join(gates))
                    self.rows[row["id"]] = row
                    self.event(row, "VETO", row["block"])
                    continue
            accepted.append(row)
        return accepted

    def monitor(self, r, q, end):
        if "edge" in r and self.frame is not None and not r.get("reclaimed"):
            completed = self.frame.index + BAR_DURATION
            since = datetime.fromisoformat(r["opened"])
            closes = self.frame.loc[(completed > since) & (completed <= self.now), "close"]
            sign = 1 if r["direction"] == "BUY CE" else -1
            if ((closes - r["edge"]) * sign <= 0).any():
                r["reclaimed"] = True
                self.dirty.add(r["id"])
        super().monitor(r, q, end, invalidation="RANGE_RECLAIM" if r.get("reclaimed") else None)


def comparison(desk, shadow, active_status, quotes, now):
    """Pair today's opportunities by signal ID from the first shared sample."""
    day = now.date().isoformat()
    with shadow.lock:
        other = shadow.status(quotes, now)
        started = other.get("started") if other.get("comparison_day") == day else None
        checked, observations = shadow.checked, shadow.observations

    def collect(book, status):
        with book.lock:
            rows = [dict(r) for r in book.rows.values() if r["created"][:10] == day]
        marks = {r["id"]: r.get("mark") for r in status["active"]}
        shared = {r["id"]: dict(r, mark=marks.get(r["id"])) for r in rows
                  if started and r["created"] >= started}
        daily = round(sum(r.get("net", 0) for r in rows), 2)
        return daily, shared

    daily, baseline = collect(desk, active_status)
    _, candidate = collect(shadow, other)
    return dict(checked=checked, samples=observations, started=started, day=day,
                ready=other.get("ready", False), version=other["version"],
                daily_active_net=daily, file=day+".csv" in other["files"],
                pairs=[dict(id=k, active=baseline.get(k), shadow=candidate.get(k))
                       for k in sorted(baseline.keys() | candidate.keys(), reverse=True)])
