"""Immutable point-in-time option observations, separate from the paper ledger."""
import json
import sqlite3
from datetime import date
from hashlib import sha256
from math import isfinite
from pathlib import Path

import pandas as pd

from app.market_time import IST, nse_index_session_bounds
from app.option_contract import OptionContract
from app.option_opening_range import _frame, _session_days
from app.strategy_validation import validate_candles


def checked_bars(rows, day, *, index=False):
    if not rows:
        raise ValueError("Empty candle series")
    if any(pd.Timestamp(row["timestamp"]).tzinfo is None for row in rows):
        raise ValueError("Explicit timezone required")
    frame = validate_candles(_frame(rows))
    expected = pd.date_range(*nse_index_session_bounds(day), freq="3min", inclusive="left")
    local = frame.index.tz_convert(IST)
    if not local.isin(expected).all() or (index and not local.equals(expected)):
        raise ValueError(f"Invalid session coverage on {day}")
    if (frame.low <= 0).any():
        raise ValueError("Nonpositive premium or index price")
    if not index:
        for volume in frame["volume"]:
            if type(volume) not in (int, float) or not isfinite(volume) or volume < 0 or int(volume) != volume:
                raise ValueError("Invalid traded volume")
    return frame


def ingest(connection: sqlite3.Connection, path: Path):
    raw = path.read_bytes()
    dataset = json.loads(raw)
    digest = sha256(raw).hexdigest()
    first, last, before, expiry = (date.fromisoformat(dataset[k]) for k in ("start", "end", "comparison_start", "expiry"))
    days = _session_days(first, last, before, expiry)
    if [r["session_date"] for r in dataset["sessions"]] != [day.isoformat() for day in days]:
        raise ValueError("Archive dates do not match expected sessions")
    connection.execute("""CREATE TABLE IF NOT EXISTS observations(
        day TEXT, symbol TEXT, stamp TEXT, expiry TEXT, strike INTEGER, side TEXT,
        lot INTEGER, token INTEGER, tick REAL, open REAL, high REAL, low REAL, close REAL,
        volume INTEGER, archive TEXT, PRIMARY KEY(day, symbol, stamp))""")
    counts = {"sha256": digest, "sessions": len(days), "contracts": 0, "option_bars": 0,
              "missing_option_bars": 0, "zero_volume_bars": 0, "inserted": 0}
    with connection:
        for day, record in zip(days, dataset["sessions"]):
            index = checked_bars(record["index"], day, index=True)
            series = [("NIFTY", (None,) * 6, index)]
            if record.get("option"):
                contract = OptionContract.from_dict(record["contract"])
                tick = float(record["tick_size"])
                if contract.expiry != expiry or not isfinite(tick) or tick <= 0:
                    raise ValueError("Contract identity or tick mismatch")
                option = checked_bars(record["option"], day)
                counts["contracts"] += 1
                counts["option_bars"] += len(option)
                counts["zero_volume_bars"] += int((option.volume == 0).sum())
                series.append((contract.symbol, (expiry.isoformat(), contract.strike, contract.side,
                                                 contract.lot_size, contract.token, tick), option))
            for symbol, identity, bars in series:
                for stamp, bar in bars.iterrows():
                    key = (day.isoformat(), symbol, stamp.isoformat())
                    values = (*identity, *(float(bar[k]) for k in ("open", "high", "low", "close")),
                              int(bar["volume"]) if symbol != "NIFTY" else None)
                    previous = connection.execute(
                        "SELECT * FROM observations WHERE day=? AND symbol=? AND stamp=?", key
                    ).fetchone()
                    if previous:
                        if tuple(previous[3:-1]) != values:
                            raise ValueError(f"Conflicting observation for {key}")
                        continue
                    connection.execute("INSERT INTO observations VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                                       (*key, *values, digest))
                    counts["inserted"] += 1
    counts["missing_option_bars"] = counts["contracts"] * 125 - counts["option_bars"]
    return dataset, counts


def chain_at(connection, as_of):
    """Return only observed contracts for the last fully closed three-minute bar."""
    now = pd.Timestamp(as_of).tz_convert(IST)
    stamp = now.floor("3min") - pd.Timedelta(minutes=3)
    return connection.execute(
        """SELECT symbol, expiry, strike, side, lot, token, close, volume FROM observations
           WHERE day=? AND stamp=? AND side IS NOT NULL ORDER BY expiry, strike, side""",
        (now.date().isoformat(), stamp.tz_convert("UTC").isoformat()),
    ).fetchall()
