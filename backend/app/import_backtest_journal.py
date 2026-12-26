"""Import a saved opening-range options replay into the local backtest journal."""

from argparse import ArgumentParser
from datetime import date, datetime, timedelta
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path

import pandas as pd

from app import store
from app.data_sources.base import DataUnavailable
from app.market_time import IST, NSE_INDEX_CLOSE, is_regular_nse_fo_day, nse_index_session_bounds
from app.opening_range import OPENING_BARS, OPENING_RANGE_PRESETS, PRESET_NAME
from app.option_opening_range import strike_and_side
from app.paper_journal import journal_market_fields
from app.strategy_validation import validate_candles


def _session_frame(record: dict, day: date) -> pd.DataFrame:
    frame = pd.DataFrame(record["index"])
    frame["timestamp"] = pd.to_datetime(frame["timestamp"], utc=True)
    prices = validate_candles(frame.set_index("timestamp"))
    expected = pd.date_range(*nse_index_session_bounds(day), freq="3min", inclusive="left")
    if not is_regular_nse_fo_day(day) or not prices.index.tz_convert(IST).equals(expected):
        raise ValueError(f"Journal archive does not contain a complete regular session on {day}")
    return prices


def _prior_session(day: date) -> date:
    for elapsed in range(1, 15):
        previous = day - timedelta(days=elapsed)
        if is_regular_nse_fo_day(previous):
            return previous
    raise ValueError(f"Previous regular session is unavailable for {day}")


def _journal_row(result: dict, archive_by_day: dict, run_key: str, strategy: str, expiry: str | None) -> dict:
    day = date.fromisoformat(result["session_date"])
    archive_session = archive_by_day[day.isoformat()]
    prices = _session_frame(archive_session, day)
    prior_day = _prior_session(day)
    levels = {"today_open": float(prices["open"].iloc[0])}
    if prior_day.isoformat() in archive_by_day:
        prior = _session_frame(archive_by_day[prior_day.isoformat()], prior_day)
        levels.update(pdh=float(prior["high"].max()), pdl=float(prior["low"].min()), pdc=float(prior["close"].iloc[-1]))
    signal = result.get("signal")
    contract = archive_session.get("contract") or {}
    strike = contract.get("strike")
    contract_expiry = contract.get("expiry") or expiry
    if signal is None:
        strike = contract_expiry = None
        decision, trigger, invalidation = "NO_TRADE", "No opening-range breakout", None
        event = datetime.combine(day, NSE_INDEX_CLOSE, IST)
    else:
        side = signal["side"]
        if side not in ("LONG", "SHORT"):
            raise ValueError("Replay signal has an unsupported side")
        event = datetime.fromisoformat(signal["confirmed_at"])
        if event.utcoffset() is None or event.astimezone(IST).date() != day:
            raise ValueError("Replay event time does not match its session")
        event = event.astimezone(IST)
        if "reference_price" in signal:
            strike, _ = strike_and_side(signal)
        opening = prices.iloc[:OPENING_BARS]
        stop = float(signal["stop"])
        if side == "LONG":
            decision, trigger = "CE", f"3m close above 15-minute range high {opening['high'].max():,.2f}"
            invalidation = f"Nifty at or below {stop:,.2f}"
        else:
            decision, trigger = "PE", f"3m close below 15-minute range low {opening['low'].min():,.2f}"
            invalidation = f"Nifty at or above {stop:,.2f}"
    if strategy != PRESET_NAME:
        confirmation = {
            "nifty_opening_range_directional": "Direction filter",
            "nifty_opening_range_two_close": "Two-close confirmation",
            "nifty_opening_range_retest": "Boundary retest",
        }[strategy]
        trigger = f"{confirmation} · {trigger}"
    pnl = result.get("net_inr") if result["status"] == "REPLAYED" else None
    if result["status"] == "REPLAYED" and (type(pnl) not in (int, float) or not isfinite(pnl)):
        raise ValueError("A replayed journal entry requires finite simulated P&L")
    return {
        "id": f"backtest-{run_key}-{day}", "source": "backtest", "date": day.isoformat(),
        "event_time": event.isoformat(), **journal_market_fields(levels, day.isoformat()),
        "decision": decision, "trigger": trigger, "strike": strike, "expiry": contract_expiry,
        "bid": None, "ask": None, "iv_pct": None, "invalidation": invalidation,
        "planned_loss_rupees": None, "net_pnl_rupees": None, "simulated_pnl_rupees": pnl,
    }


def import_backtest(report_path: Path, archive_path: Path, prior_archive_path: Path | None = None) -> dict:
    report = json.loads(report_path.read_text(encoding="utf-8"))
    raw_archive = archive_path.read_bytes()
    archive_hash = sha256(raw_archive).hexdigest()
    if report.get("purpose") != "RESEARCH_ONLY" or report.get("archive_sha256") != archive_hash:
        raise ValueError("The research report does not match the saved candle archive")
    archive = json.loads(raw_archive)
    records = archive["sessions"]
    results = report["sessions"]
    dates = [row["session_date"] for row in records]
    if dates != [row["session_date"] for row in results] or len(set(dates)) != len(dates) or not dates:
        raise ValueError("Research report sessions do not match the saved candle archive")
    by_day = {}
    if prior_archive_path is not None:
        prior = json.loads(prior_archive_path.read_text(encoding="utf-8"))
        by_day.update((row["session_date"], row) for row in prior["sessions"])
    by_day.update((row["session_date"], row) for row in records)
    policy = f"{report['exit_policy']}:{report['max_exit_participation']}"
    strategy = report.get("strategy", PRESET_NAME)
    if strategy not in OPENING_RANGE_PRESETS:
        raise ValueError("Research report has an unsupported strategy")
    if strategy != PRESET_NAME:
        policy = f"{policy}:{strategy}"
    run_key = sha256(f"{archive_hash}:{policy}".encode()).hexdigest()[:16]
    rows = [_journal_row(result, by_day, run_key, strategy, archive.get("expiry")) for result in results]
    store.save_backtest_journal(run_key, rows)
    return {"rows": len(rows), "simulated_trades": sum(row["simulated_pnl_rupees"] is not None for row in rows),
            "start": dates[0], "end": dates[-1]}


def main() -> None:
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--prior-archive", type=Path, help="Earlier saved sessions for the first opening gap")
    args = parser.parse_args()
    try:
        summary = import_backtest(args.report, args.archive, args.prior_archive)
    except (ValueError, KeyError, TypeError, DataUnavailable) as exc:
        parser.exit(1, f"Could not import replay: {exc}\n")
    except OSError:
        parser.exit(1, "Could not read the saved replay files\n")
    print(json.dumps(summary))


if __name__ == "__main__":
    main()
