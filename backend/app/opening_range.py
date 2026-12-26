"""Fixed-rule opening-range research signals for a completed Nifty session."""

from typing import Literal

import pandas as pd

from app.market_time import IST, is_regular_nse_fo_day, nse_index_session_bounds
from app.strategy_validation import ReplayConfig, ReplaySignal, ReplayTrade, replay_signals, validate_candles


PRESET_NAME = "nifty_opening_range"
OpeningRangePreset = Literal[
    "nifty_opening_range", "nifty_opening_range_directional", "nifty_opening_range_two_close",
    "nifty_opening_range_retest",
]
OPENING_RANGE_PRESETS = (
    PRESET_NAME, "nifty_opening_range_directional", "nifty_opening_range_two_close",
    "nifty_opening_range_retest",
)
OPENING_BARS = 5
TARGET_MULTIPLE = 2
BAR_DURATION = pd.Timedelta(minutes=3)


def opening_range_signal(
    frame: pd.DataFrame, strategy: OpeningRangePreset = PRESET_NAME,
) -> tuple[list[ReplaySignal], dict]:
    if strategy not in OPENING_RANGE_PRESETS:
        raise ValueError("Unsupported opening-range strategy")
    candles = validate_candles(frame)
    local = candles.index.tz_convert(IST)
    session = local[0].date()
    start, end = nse_index_session_bounds(session)
    expected = pd.date_range(start, end, freq=BAR_DURATION, inclusive="left")
    if not is_regular_nse_fo_day(session) or not local.equals(expected):
        raise ValueError(f"Opening-range replay requires a complete regular NSE session of three-minute candles on {session}")
    if (candles[["open", "high", "low", "close"]] <= 0).any().any():
        raise ValueError("Opening-range replay requires positive index prices")

    opening = candles.iloc[:OPENING_BARS]
    upper, lower = float(opening["high"].max()), float(opening["low"].min())
    details: dict = {
        "session_date": session.isoformat(), "range_minutes": OPENING_BARS * 3,
        "range_high": upper, "range_low": lower, "target_risk_multiple": TARGET_MULTIPLE,
        "signal": None,
    }
    opening_move = float(opening["close"].iloc[-1] - opening["open"].iloc[0])
    previous_breakout = None
    # A close on the final candle has no next open in this session.
    for timestamp, bar in candles.iloc[OPENING_BARS:-1].iterrows():
        close = bar["close"]
        if close > upper:
            side, stop = "LONG", lower
        elif close < lower:
            side, stop = "SHORT", upper
        else:
            previous_breakout = None
            continue
        if strategy == "nifty_opening_range_directional":
            if (side == "LONG" and opening_move <= 0) or (side == "SHORT" and opening_move >= 0):
                return [], details
        if strategy == "nifty_opening_range_two_close" and previous_breakout != side:
            previous_breakout = side
            continue
        if strategy == "nifty_opening_range_retest":
            touches_boundary = lower < bar["low"] <= upper if side == "LONG" else lower <= bar["high"] < upper
            if previous_breakout != side or not touches_boundary:
                previous_breakout = side
                continue
        reference = float(close)
        target = round(reference + TARGET_MULTIPLE * (reference - stop), 4)
        if target <= 0:
            raise ValueError("Opening-range target is outside the positive index price range")
        details["signal"] = {
            "side": side, "confirmed_at": (timestamp + BAR_DURATION).tz_convert(IST).isoformat(),
            "reference_price": reference, "stop": stop, "target": target,
        }
        return [ReplaySignal(timestamp.isoformat(), side, reference, stop, target, "OPENING_RANGE_BREAKOUT")], details
    return [], details


def replay_opening_range_sessions(
    frame: pd.DataFrame, config: ReplayConfig, strategy: OpeningRangePreset = PRESET_NAME,
) -> tuple[list[ReplayTrade], list[dict]]:
    trades = []
    sessions = []
    session_dates = frame.index.tz_convert(IST).date
    for _, session in frame.groupby(session_dates, sort=True):
        signals, details = opening_range_signal(session, strategy)
        fills = replay_signals(session, signals, config)
        outcome = fills[0].reason if fills else ("NO_FILL" if signals else "NO_SIGNAL")
        details.update(
            candle_count=len(session), trade_count=len(fills), outcome=outcome,
            net_points=round(sum(fill.net_pnl for fill in fills), 2),
        )
        trades.extend(fills)
        sessions.append(details)
    return trades, sessions
