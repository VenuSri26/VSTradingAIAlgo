"""Replay saved Nifty opening-range holdouts using exact archived option contracts."""

from argparse import ArgumentParser
from dataclasses import asdict, dataclass
from datetime import date, datetime, time, timedelta
from hashlib import sha256
from decimal import Decimal, ROUND_CEILING, ROUND_FLOOR, ROUND_HALF_UP
import json
from math import floor, isfinite
from pathlib import Path

import pandas as pd

from app.data_sources.base import DataUnavailable
from app.market_time import IST, NSE_THREE_MINUTE_BARS, is_regular_nse_fo_day, nse_index_session_bounds
from app.opening_range import (
    BAR_DURATION, OPENING_RANGE_PRESETS, PRESET_NAME, OpeningRangePreset, opening_range_signal,
)
from app.option_contract import OptionContract
from app.strategy_validation import ReplayConfig, ReplayTrade, replay_signals


INDEX_CONFIG = ReplayConfig(slippage_points=0.5, max_holding_bars=NSE_THREE_MINUTE_BARS)
CHARGES = {
    "brokerage_per_order_inr": 20.0, "sell_stt": 0.0015, "nse_transaction": 0.0003553,
    "sebi": 0.000001, "ipft": 0.000000001, "buy_stamp": 0.00003, "gst": 0.18,
}
MIN_PREMIUM_SLIPPAGE = 0.5
PREMIUM_SLIPPAGE_RATE = 0.0025
EXACT_BAR = "exact-bar"
LIQUID_BAR_CLOSE = "liquid-bar-close"
EOD_CUTOFF = time(15, 20)


class FillUnavailable(DataUnavailable):
    def __init__(self, issues: list[dict]):
        super().__init__("Exact option candles or sufficient volume were unavailable at modeled fill times")
        self.issues = issues


@dataclass(frozen=True)
class ExitFill:
    candle: pd.Timestamp
    filled_at: pd.Timestamp
    requested_at: pd.Timestamp
    price_field: str
    trigger: str
    method: str
    skipped_bars: int = 0


def _session_days(first: date, last: date, before: date, expiry: date) -> list[date]:
    if not first <= last < before or expiry <= last:
        raise ValueError("The holdout must end before the comparison period and before option expiry")
    days = [first + timedelta(days=n) for n in range((last - first).days + 1)]
    sessions = [day for day in days if is_regular_nse_fo_day(day)]
    if not sessions:
        raise ValueError("The holdout has no regular NSE session")
    return sessions


def _frame(rows: list[dict]) -> pd.DataFrame:
    frame = pd.DataFrame(rows)
    frame["timestamp"] = pd.to_datetime(frame["timestamp"], utc=True)
    timestamps = frame["timestamp"]
    if timestamps.isna().any() or timestamps.duplicated().any():
        raise DataUnavailable("Historical instrument candles require unique, valid timestamps")
    return frame.set_index("timestamp").sort_index()


def _index_trade(
    frame: pd.DataFrame, strategy: OpeningRangePreset = PRESET_NAME,
) -> tuple[ReplayTrade | None, dict | None]:
    signals, details = opening_range_signal(frame, strategy)
    trades = replay_signals(frame, signals, INDEX_CONFIG)
    return trades[0] if trades else None, details["signal"]


def strike_and_side(signal: dict) -> tuple[int, str]:
    strike = 50 * floor(signal["reference_price"] / 50 + 0.5)
    return strike, "CE" if signal["side"] == "LONG" else "PE"


def _fees(buy: float, sell: float, lot: int) -> dict:
    turnover = (buy + sell) * lot
    brokerage = 2 * CHARGES["brokerage_per_order_inr"]
    transaction = turnover * CHARGES["nse_transaction"]
    sebi = turnover * CHARGES["sebi"]
    ipft = turnover * CHARGES["ipft"]
    stt = float(Decimal(str(sell * lot * CHARGES["sell_stt"])).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    components = {
        "brokerage": brokerage, "stt": stt, "transaction": transaction, "sebi": sebi, "ipft": ipft,
        "stamp": buy * lot * CHARGES["buy_stamp"],
        "gst": (brokerage + transaction + sebi + ipft) * CHARGES["gst"],
    }
    return {name: round(value, 2) for name, value in components.items()}


def _fill_price(raw: float, tick: float, *, buying: bool) -> float:
    if not isfinite(raw) or raw <= 0 or not isfinite(tick) or tick <= 0:
        raise DataUnavailable("Option fill price or tick size is invalid")
    step = Decimal(str(tick))
    slippage = max(Decimal(str(MIN_PREMIUM_SLIPPAGE)), Decimal(str(raw)) * Decimal(str(PREMIUM_SLIPPAGE_RATE)))
    price = Decimal(str(raw)) + slippage if buying else Decimal(str(raw)) - slippage
    units = (price / step).to_integral_value(rounding=ROUND_CEILING if buying else ROUND_FLOOR)
    if units <= 0:
        raise DataUnavailable("Modeled option exit price is below the minimum tick")
    return float(units * step)


def _volume_issue(frame: pd.DataFrame, stamp: pd.Timestamp, lot: int, side: str) -> dict | None:
    issue = {"fill": side, "candle_start": stamp.tz_convert(IST).isoformat(), "required_volume": lot}
    if stamp not in frame.index:
        return {**issue, "reason": "MISSING_CANDLE", "reported_volume": None}
    try:
        size = float(frame.at[stamp, "volume"])
    except (KeyError, TypeError, ValueError):
        size = float("nan")
    if not isfinite(size):
        return {**issue, "reason": "VOLUME_UNAVAILABLE", "reported_volume": None}
    if size < lot:
        return {**issue, "reason": "INSUFFICIENT_VOLUME", "reported_volume": size}
    return None


def _exit_cutoff(entry_at: pd.Timestamp) -> pd.Timestamp:
    return pd.Timestamp(datetime.combine(entry_at.tz_convert(IST).date(), EOD_CUTOFF, IST))


def _queued_exit(option: pd.DataFrame, index: pd.DataFrame, trade: ReplayTrade, required_volume: int) -> ExitFill:
    entry_at = pd.Timestamp(trade.entry_time)
    cutoff = _exit_cutoff(entry_at)
    confirmed = pd.Timestamp(trade.exit_time) + BAR_DURATION
    uses_trigger = trade.reason != "TIME_EXIT" and confirmed < cutoff
    requested_at = confirmed if uses_trigger else cutoff
    trigger = trade.reason if uses_trigger else "EOD_CUTOFF"
    issues = []
    for candle in index.index[(index.index >= requested_at) & (index.index > entry_at)]:
        issue = _volume_issue(option, candle, required_volume, "exit")
        if issue is None:
            return ExitFill(candle, candle + BAR_DURATION, requested_at, "close", trigger,
                            "FIRST_LIQUID_BAR_CLOSE", len(issues))
        issues.append(issue)
    raise FillUnavailable(issues)


def _option_fill(
    record: dict, index: pd.DataFrame, trade: ReplayTrade, signal: dict, expiry: date, exit_policy: str,
    max_exit_participation: float,
) -> dict:
    strike, side = strike_and_side(signal)
    contract = OptionContract.from_dict(record["contract"])
    if (contract.expiry, contract.strike, contract.side) != (expiry, strike, side):
        raise DataUnavailable("Archived option does not match the fixed expiry, side and strike")
    option = _frame(record["option"])
    entry_at = pd.Timestamp(trade.entry_time)
    lot = contract.lot_size
    entry_issue = _volume_issue(option, entry_at, lot, "entry")
    required_exit_volume = int((Decimal(lot) / Decimal(str(max_exit_participation))).to_integral_value(rounding=ROUND_CEILING))
    if exit_policy == LIQUID_BAR_CLOSE:
        if entry_issue is not None:
            raise FillUnavailable([entry_issue])
        exit_fill = _queued_exit(option, index, trade, required_exit_volume)
    else:
        trigger_at = pd.Timestamp(trade.exit_time)
        trigger_pos = index.index.get_loc(trigger_at)
        at_close = trade.reason == "TIME_EXIT" or trigger_pos + 1 == len(index)
        candle = trigger_at if at_close else index.index[trigger_pos + 1]
        filled_at = candle + BAR_DURATION if at_close else candle
        issues = [issue for issue in (entry_issue, _volume_issue(option, candle, lot, "exit")) if issue is not None]
        if issues:
            raise FillUnavailable(issues)
        exit_fill = ExitFill(candle, filled_at, filled_at, "close" if at_close else "open", trade.reason,
                             "SESSION_CLOSE" if at_close else "NEXT_OPTION_OPEN")
    raw_buy = float(option.at[entry_at, "open"])
    raw_sell = float(option.at[exit_fill.candle, exit_fill.price_field])
    tick = float(record["tick_size"])
    buy = _fill_price(raw_buy, tick, buying=True)
    sell = _fill_price(raw_sell, tick, buying=False)
    fees = _fees(buy, sell, lot)
    gross = round((sell - buy) * lot, 2)
    return {
        "symbol": contract.symbol, "side": contract.side, "strike": strike, "lot_size": lot,
        "entry_at": entry_at.tz_convert(IST).isoformat(), "exit_at": exit_fill.filled_at.tz_convert(IST).isoformat(),
        "index_exit_reason": trade.reason, "exit_trigger": exit_fill.trigger, "exit_fill": exit_fill.method,
        "exit_requested_at": exit_fill.requested_at.tz_convert(IST).isoformat(),
        "exit_candle_start": exit_fill.candle.tz_convert(IST).isoformat(), "skipped_exit_bars": exit_fill.skipped_bars,
        "exit_candle_volume": float(option.at[exit_fill.candle, "volume"]), "required_exit_volume": required_exit_volume,
        "raw_buy_premium": raw_buy, "raw_sell_premium": raw_sell, "buy_premium": buy, "sell_premium": sell,
        "gross_after_slippage_inr": gross, "slippage_inr": round(((raw_sell - raw_buy) * lot) - gross, 2),
        "fees_inr": fees, "total_fees_inr": round(sum(fees.values()), 2),
        "net_inr": round(gross - sum(fees.values()), 2),
    }


def _pnl_attribution(fills: list[dict]) -> dict:
    winners = [fill["net_inr"] for fill in fills if fill["net_inr"] > 0]
    losers = [fill["net_inr"] for fill in fills if fill["net_inr"] < 0]

    def breakdown(field: str) -> dict:
        buckets = {}
        for fill in fills:
            bucket = buckets.setdefault(fill[field], {"trades": 0, "net_inr": 0.0})
            bucket["trades"] += 1
            bucket["net_inr"] += fill["net_inr"]
        for bucket in buckets.values():
            bucket["net_inr"] = round(bucket["net_inr"], 2)
        return buckets

    return {
        "scope": "REPLAYED_TRADES",
        "pnl_before_slippage_and_fees_inr": round(sum(
            fill["gross_after_slippage_inr"] + fill["slippage_inr"] for fill in fills
        ), 2),
        "average_win_inr": round(sum(winners) / len(winners), 2) if winners else None,
        "average_loss_inr": round(sum(losers) / len(losers), 2) if losers else None,
        "profit_factor_after_costs": round(sum(winners) / -sum(losers), 3) if losers else None,
        "by_index_exit_reason": breakdown("index_exit_reason"),
        "by_exit_trigger": breakdown("exit_trigger"),
        "by_option_side": breakdown("side"),
    }


def replay(
    dataset: dict, *, exit_policy: str = EXACT_BAR, max_exit_participation: float = 1.0,
    strategy: OpeningRangePreset = PRESET_NAME,
) -> dict:
    if exit_policy not in (EXACT_BAR, LIQUID_BAR_CLOSE):
        raise ValueError("Unknown option exit policy")
    if not isfinite(max_exit_participation) or not 0 < max_exit_participation <= 1:
        raise ValueError("Maximum exit participation must be greater than zero and at most one")
    if exit_policy == EXACT_BAR and max_exit_participation != 1:
        raise ValueError("Exit participation can only be changed for the queued exit policy")
    first, last, before, expiry = (date.fromisoformat(dataset[key]) for key in ("start", "end", "comparison_start", "expiry"))
    days = _session_days(first, last, before, expiry)
    records = dataset["sessions"]
    if [record["session_date"] for record in records] != [day.isoformat() for day in days]:
        raise ValueError("Archived sessions do not cover the fixed holdout dates")
    results = []
    for record in records:
        index = _frame(record["index"])
        if index.index[0].tz_convert(IST).date().isoformat() != record["session_date"]:
            raise ValueError("Archived Nifty candles do not match the holdout session date")
        trade, signal = _index_trade(index, strategy)
        result = {"session_date": record["session_date"], "signal": signal}
        if trade is not None:
            result["index_net_points"] = trade.net_pnl
        if trade is None:
            result["status"] = "NO_FILL" if signal else "NO_SIGNAL"
        elif exit_policy == LIQUID_BAR_CLOSE and pd.Timestamp(trade.entry_time) >= _exit_cutoff(pd.Timestamp(trade.entry_time)):
            result.update(status="NO_FILL", detail="The next entry candle begins at or after the paper exit cutoff")
        elif "data_unavailable" in record:
            result.update(status="DATA_UNAVAILABLE", detail=record["data_unavailable"])
        else:
            try:
                result.update(status="REPLAYED", **_option_fill(
                    record, index, trade, signal, expiry, exit_policy, max_exit_participation,
                ))
            except FillUnavailable as exc:
                result.update(status="DATA_UNAVAILABLE", detail=str(exc), fill_issues=exc.issues)
            except (DataUnavailable, KeyError, TypeError, ValueError) as exc:
                result.update(status="DATA_UNAVAILABLE", detail=str(exc))
        results.append(result)
    fills = [row for row in results if row["status"] == "REPLAYED"]
    unavailable = sum(row["status"] == "DATA_UNAVAILABLE" for row in results)
    equity = peak = drawdown = 0.0
    for fill in fills:
        equity += fill["net_inr"]
        peak = max(peak, equity)
        drawdown = max(drawdown, peak - equity)
    return {
        "holdout": {key: dataset[key] for key in ("source", "start", "end", "comparison_start", "expiry")},
        "purpose": "RESEARCH_ONLY", "strategy": strategy, "charges": CHARGES,
        "exit_policy": exit_policy, "eod_exit_cutoff_ist": EOD_CUTOFF.isoformat() if exit_policy == LIQUID_BAR_CLOSE else None,
        "max_exit_participation": max_exit_participation,
        "index_config": asdict(INDEX_CONFIG),
        "contract_selection": "One lot at the nearest 50-point strike to the index signal close, with the fixed expiry",
        "slippage": {"minimum_premium_points": MIN_PREMIUM_SLIPPAGE, "premium_rate": PREMIUM_SLIPPAGE_RATE},
        "summary": {
            "sessions": len(days), "replayed": len(fills), "unavailable_sessions": unavailable,
            "wins": sum(row["net_inr"] > 0 for row in fills), "losses": sum(row["net_inr"] < 0 for row in fills),
            "gross_after_slippage_inr": round(sum(row["gross_after_slippage_inr"] for row in fills), 2),
            "modeled_slippage_inr": round(sum(row["slippage_inr"] for row in fills), 2),
            "total_fees_inr": round(sum(row["total_fees_inr"] for row in fills), 2),
            "index_net_points": round(sum(row.get("index_net_points", 0) for row in results), 2),
            "net_inr": round(equity, 2) if not unavailable else None,
            "covered_net_inr": round(equity, 2), "realized_drawdown_inr": round(drawdown, 2),
        },
        "attribution": _pnl_attribution(fills),
        "sessions": results,
    }


def main() -> None:
    parser = ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    offline = commands.add_parser("replay", help="Replay a local archive without Kite authentication")
    offline.add_argument("--input", type=Path, required=True)
    offline.add_argument("--output", type=Path, required=True)
    offline.add_argument("--strategy", choices=OPENING_RANGE_PRESETS, default=PRESET_NAME)
    offline.add_argument("--exit-policy", choices=(EXACT_BAR, LIQUID_BAR_CLOSE), default=EXACT_BAR)
    offline.add_argument("--max-exit-participation", type=float, default=1.0, help="Maximum share of a queued exit candle's volume")
    args = parser.parse_args()
    try:
        archive = args.input.read_bytes()
        result = replay(
            json.loads(archive), exit_policy=args.exit_policy, max_exit_participation=args.max_exit_participation,
            strategy=args.strategy,
        )
        result["archive_sha256"] = sha256(archive).hexdigest()
        with args.output.open("x", encoding="utf-8") as target:
            json.dump(result, target, default=str, indent=2, allow_nan=False)
            target.write("\n")
    except (DataUnavailable, ValueError, KeyError) as exc:
        parser.exit(1, f"{exc}\n")
    except OSError:
        parser.exit(1, "Could not read the archive or create a new output file\n")
    print(json.dumps(result["summary"]))


if __name__ == "__main__":
    main()
