from __future__ import annotations

from bisect import bisect_left, bisect_right
from dataclasses import asdict
from datetime import datetime, timezone
from typing import Any

import pandas as pd
import numpy as np

from app.market_time import IST, NSE_THREE_MINUTE_BARS
from app.opening_range import BAR_DURATION, OPENING_RANGE_PRESETS, replay_opening_range_sessions
from app.strategy_validation import (
    ReplayConfig, ReplaySignal, certify_research_trials, purged_walk_forward_splits,
    replay_signals, summarize_trades, walk_forward_splits,
)


def _json_safe(value):
    if isinstance(value, np.generic):
        return value.item()
    if isinstance(value, pd.Timestamp):
        return value.isoformat()
    if isinstance(value, dict):
        return {str(k): _json_safe(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(v) for v in value]
    return value


def _walk_forward_results(
    frame: pd.DataFrame, signals: list[ReplaySignal], config: ReplayConfig, splits: list[dict[str, int]],
) -> list[dict]:
    timed_signals = sorted(
        ((pd.Timestamp(signal.signal_time), signal) for signal in signals), key=lambda item: item[0],
    )
    signal_times = [timestamp for timestamp, _ in timed_signals]
    results = []
    for split in splits:
        test_candles = frame.iloc[split["test_start"]:split["test_end"]]
        start, end = test_candles.index[0], test_candles.index[-1]
        first = bisect_left(signal_times, start)
        last = bisect_right(signal_times, end)
        test_signals = [signal for _, signal in timed_signals[first:last]]
        trades = replay_signals(test_candles, test_signals, config)
        results.append({
            "test_start_at": start.isoformat(), "test_end_at": end.isoformat(),
            "signal_count": len(test_signals),
            "summary": summarize_trades(trades, initial_capital=config.initial_capital),
        })
    return results


def validate_strategy(payload: dict[str, Any]) -> dict:
    candles = payload.get("candles") or []
    signals = payload.get("signals") or []
    strategy = payload.get("strategy", "provided_signals")
    preset = strategy in OPENING_RANGE_PRESETS
    if not preset and strategy != "provided_signals":
        raise ValueError("Unsupported Strategy Lab strategy")
    if preset and (signals or (payload.get("walk_forward") or {}).get("enabled")
                   or (payload.get("advanced_validation") or {}).get("enabled") or payload.get("research_trials")):
        raise ValueError("Opening-range presets generate their own signals and replay whole sessions")
    if len(candles) < 2:
        raise ValueError("At least two candles are required")
    required = {"timestamp", "open", "high", "low", "close"}
    if any(not required.issubset(c) for c in candles):
        raise ValueError("Every candle requires timestamp, open, high, low and close")
    frame = pd.DataFrame(candles)
    frame["timestamp"] = pd.to_datetime(frame["timestamp"], utc=True)
    if frame["timestamp"].isna().any():
        raise ValueError("Every candle requires a valid timestamp")
    frame = frame.set_index("timestamp").sort_index()
    signal_times = [pd.to_datetime(s["signal_time"], utc=True) for s in signals]
    if any(pd.isna(timestamp) for timestamp in signal_times):
        raise ValueError("Every signal requires a valid timestamp")
    replay_signals_input = [
        ReplaySignal(
            signal_time=timestamp.isoformat(), side=str(s["side"]),
            entry=float(s.get("entry", 0)), stop_loss=float(s["stop_loss"]), target=float(s["target"]),
            regime=str(s.get("regime", "UNKNOWN")), grade=str(s.get("grade", "UNRATED")),
        ) for timestamp, s in zip(signal_times, signals)
    ]
    config_data = payload.get("config") or {}
    config = ReplayConfig(
        quantity=int(config_data.get("quantity", 1)),
        slippage_points=float(config_data.get("slippage_points", 0.5 if preset else 0)),
        cost_rate=float(config_data.get("cost_rate", 0)),
        initial_capital=float(config_data.get("initial_capital", 100000)),
        max_holding_bars=int(config_data.get("max_holding_bars", NSE_THREE_MINUTE_BARS if preset else 30)),
    )
    if preset and config.quantity != 1:
        raise ValueError("Opening-range results use one Nifty index unit")
    if preset:
        trades, preset_sessions = replay_opening_range_sessions(frame, config, strategy)
    else:
        trades = replay_signals(frame, replay_signals_input, config)
    summary = summarize_trades(trades, initial_capital=config.initial_capital)
    wf = payload.get("walk_forward") or {}
    splits = walk_forward_splits(
        len(frame), int(wf.get("train_size", max(1, len(frame) // 2))),
        int(wf.get("test_size", max(1, len(frame) // 4))),
        int(wf.get("step_size", max(1, len(frame) // 4))),
    ) if wf.get("enabled") and len(frame) >= 4 else []
    fold_results = _walk_forward_results(frame, replay_signals_input, config, splits) if splits else []
    advanced = payload.get("advanced_validation") or {}
    purged_splits = purged_walk_forward_splits(
        len(frame), int(advanced.get("train_size", max(1, len(frame) // 2))),
        int(advanced.get("test_size", max(1, len(frame) // 4))),
        int(advanced.get("step_size", max(1, len(frame) // 4))),
        int(advanced.get("purge_size", 0)), int(advanced.get("embargo_size", 0)),
    ) if advanced.get("enabled") and len(frame) >= 4 else []
    research_trials = payload.get("research_trials") or []
    trial_certification = certify_research_trials(
        research_trials,
        str(advanced.get("selected_trial") or ""),
        int(advanced.get("min_observations", 30)),
        float(advanced.get("min_probability", 0.95)),
    ) if research_trials else {"status": "NOT_REQUESTED", "blockers": []}
    result = {
        "run_at": datetime.now(timezone.utc).isoformat(),
        "name": str(payload.get("name") or "Unnamed Strategy"),
        "summary": summary,
        "trades": _json_safe([asdict(t) for t in trades]),
        "walk_forward_splits": _json_safe(splits),
        "walk_forward_results": fold_results,
        "purged_walk_forward_splits": _json_safe(purged_splits),
        "research_trial_certification": _json_safe(trial_certification),
        "config": asdict(config),
        "promotion_status": "RESEARCH_ONLY",
        "note": "Results are descriptive. Production weights and execution are never changed automatically.",
    }
    if preset:
        result.update(strategy=strategy, result_unit="index_points", opening_range_sessions=preset_sessions)
        if len(preset_sessions) == 1:
            result["opening_range"] = preset_sessions[0]
        for trade in result["trades"]:
            candle_close = pd.Timestamp(trade["exit_time"]).tz_convert(IST) + BAR_DURATION
            trade["exit_candle_closes_at"] = candle_close.isoformat()
    return result


def sample_payload() -> dict:
    times = pd.date_range("2026-01-05 09:15", periods=12, freq="3min", tz="Asia/Kolkata")
    prices = [100, 101, 103, 102, 104, 106, 108, 107, 109, 111, 110, 112]
    candles = []
    for ts, close in zip(times, prices):
        candles.append({"timestamp": ts.isoformat(), "open": close - 0.5, "high": close + 1.5, "low": close - 1.5, "close": close})
    return {
        "name": "Sample Momentum Validation",
        "candles": candles,
        "signals": [{"signal_time": times[1].isoformat(), "side": "LONG", "entry": 101, "stop_loss": 99, "target": 107, "regime": "TREND", "grade": "A"}],
        "config": {"quantity": 75, "slippage_points": 0.25, "cost_rate": 0.0015, "initial_capital": 100000, "max_holding_bars": 8},
        "walk_forward": {"enabled": True, "train_size": 6, "test_size": 3, "step_size": 3},
        "advanced_validation": {"enabled": True, "train_size": 6, "test_size": 3, "step_size": 3, "purge_size": 1, "embargo_size": 1},
    }
