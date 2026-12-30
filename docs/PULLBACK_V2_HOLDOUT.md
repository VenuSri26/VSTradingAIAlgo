# Pullback v2 · historical holdout

Research only. Keep weekly-v1 primary. Neither the current filters nor the available sample establish a trading advantage.

## Reproduction

Use the existing [offline environment](BACKTESTING_GUIDE.md) and run `python -B -m app.pullback_v2 data/weekly-hf` from backend. Use NIFTY.parquet and the expiry files listed in MONTHS and LATER from [TradeMarkk](https://huggingface.co/datasets/thetrademarkk/india-index-options-1m/tree/0f4800e43e6f96cec0794369d78eb4d3c4211ef5/options/NIFTY). Preserve the private pullback-v2.json before re-running. It records file hashes, implementation digest, selected dates, omitted weekdays, strike and signal rejections and simulated fills. No broker session needed.

## Locked specification

Use the existing [recurring EMA pullback](RECURRING_NIFTY_REPLAY.md) and six-minute cooldown. Require signed 20-bar efficiency of at least 0.25 in signal direction and 20-bar ATR strictly between 5 and 15 basis points. The spot feed has zero volume. For each long call or put, require the last completed option close above the same contract's session VWAP, estimated by weighting one-minute typical prices (high + low + close)/3 by volume. Require every minute since 09:15 and at least eight lots in each of the last three minutes. Screen before ranking, without using the entry minute. The first trial exposed a mismatch between equivalent IST timezone labels. Normalizing timestamps fixed it without changing thresholds. All figures below use the corrected replay.

Apply the same one-lot pricing, costs and risk controls to all arms. At most 5% debit, 1% planned loss, 3% daily loss budget, three fills, one position and at least 2R. Spreads modeled at 5, 10 and 20 bps per side with outward tick rounding, slippage of at least 0.50 points or 0.25% per side, INR 20 per order and the project's fixed tax and fee schedule. Next minute limit check, 25% participation and queued stop-first exits. No observed bid/ask or date-specific fee reconstruction.

## Holdout scope

Checked against the calendar and actual 260 dates in quant-10.json. Zero overlap. No unresolved exits. The 64 month-end sessions (March 21 2025 through May 21 2026, 75 then 65 units) were omitted by the prior weekly study but interleave its dates. They use monthly contracts during their final week. Only July 1 and 2 2026 are strictly later weekly sessions (65 units). Earlier weeks are no substitute for forward validation. No claim that these dates were unseen outside this research series. These results consume the holdout.

Excluded 2024 and February 2025 files with ambiguous volume units. Missing or incomplete weekdays including holidays in month-end windows were 2025-04-18, 08-27, 09-26, 10-22, 12-25 and 2026-05-22, 05-25, 05-26. No usable June 9 expiry window. July 3, 6 and 7 lacked coverage. Never fill data gaps with assumed trades.

## Results

INR 10,000 recorded zero fills for all settings. At INR 100,000 all four portfolios recorded no fills at 10 or 20 bps per side. Below are the optimistic 5 bps results in INR.

|Portfolio|Month-end fills|Net|Double cost net|Later weekly fills|Net|Double cost net|
|---|---|---|---|---|---|---|
|weekly-v1|2|-1781.77|-2036.04|0|0|0|
|Pullback v2|0|0|0|0|0|0|
|weekly-v1 plus v2|2|-1781.77|-2036.04|0|0|0|
|Unfiltered recurring pullback|4|350.27|-167.21|1|513.78|384.06|

At 10 bps the 553 recurring candidates lost 379 to trend, 63 to volatility, 16 to option VWAP or liquidity screening and 95 to contract eligibility. At INR 100,000 and 5 bps one of those 95 reached the limit check but did not fill. Zero fills leave per-trade expectancy undefined. Adding v2 did not alter either weekly-v1 loss. Do not retune against this sample.

432 backend tests passed with one warning, including timezone parity, future-data exclusion, liquidity, signed regime checks, overlap rejection and portfolio isolation. Two launcher checks, frontend research render and dependency checks passed. Verified report totals and planned risk, reserve and reward ratio for every fill. Next collect untouched aligned depth and traded volume for a longer forward window.
