# Backtest verification

Ran `python tests/verify_backtest.py` from `backend` on Python 3.11.9 with the pinned dependencies.

| Fixture coverage | Outcome |
| --- | --- |
| Target and stop selection, including a gap past both targets | Passed |
| Realized reward/risk and favorable/adverse excursion | Passed |
| No touch and invalid plan behavior | Passed |
| Excluding skipped records, fixture win rate, and grade grouping | Passed |

The script returned 13 passes and zero failures. Its 50% fixture win rate reflects the chosen synthetic paths.

## Strategy Lab walk-forward replay

Submit chronological OHLC candles, timestamped signals and replay settings to the Strategy Lab. Set `walk_forward.enabled` and specify `train_size`, `test_size` and `step_size` in candles. The result shows the replay summary for each held-out window. Each window starts with the configured initial capital and considers only signals within that window. Entries use the next candle, and positions still open when the window ends close at its final candle price. A stop that gaps at the open fills at the worse opening price with configured slippage. Windows may overlap when the step is smaller than the test size. Their results are reported separately.

The built-in synthetic sample produced one replayed trade in the first test window and no trades in the second. The first trade exited at that window's end even though the full replay later reached its target. This exercises boundary handling. Strategy Lab evaluates supplied signals and does not fit a strategy on the training data. A point-in-time dataset, independently generated signals and realistic execution assumptions are still required for a real strategy comparison or an out-of-sample performance claim.

## Completed Nifty session data

With an existing Kite SDK session, run this from `backend` to export the latest completed regular session into Strategy Lab's input format. Choose a new destination when refreshing the file.

```bash
python -m app.previous_session --env-file .env --strategy-input data/nifty-session.json
```

The exporter requires all 125 three-minute candles in the regular session. It excludes an ongoing session and rejects a gap in the selected day. The JSON contains OHLC candles and an empty signal list. Both the exporter and the decision pipeline use the latest available daily candle strictly earlier than the selected intraday date for the previous close. The pipeline computes the open, high, low and VWAP from the selected session while retaining older intraday candles to warm up other indicators. [Kite Connect historical candles](https://kite.trade/docs/connect/v3/historical/)

The authenticated run on December 26, 2026 exported 125 Nifty 50 candles for Thursday, December 24, from 09:15 through the 15:27 IST candle. Strategy Lab accepted the exported candle data. This verifies historical data coverage. A performance report still requires suitable signals and execution data.

### Opening-range research replay

Set `"strategy": "nifty_opening_range"` in a Strategy Lab input containing complete regular sessions of three-minute Nifty candles. Leave the signal list empty. The preset fixes the first 15 minutes of each session as its opening range and uses the first later candle that closes outside it. Entry is at the next candle's open with 0.5 index points of adverse slippage. The stop uses the opposite edge of the range, and the target is twice the distance from the signal close to the stop. Any position still open at the end of the session exits at the last candle's close with adverse slippage. The model prevents overnight positions and reports each session, including days without a signal or fill. For stop and target exits, the report identifies the candle in which the fill was modeled. OHLC candles do not establish the precise intrabar fill time.

Pass `--sessions 10` to `app.previous_session` to export the ten most recent completed regular sessions. The exporter requires full candle coverage for every requested date and does not substitute older sessions for gaps.

The original December 24 replay used all 125 candles and produced one downside trade. The signal confirmed at 09:45 IST, the modeled entry was 25,413.55, and the session-close exit was 25,264.15. The result was **+149.40 index points** after slippage.

The same preset replayed 1,250 candles from 10 regular trading sessions from December 11 through December 24. It reproduced December 24 and returned **+138.75 index points** overall, with six winning trades, four losing trades and 355.00 points of realized-equity drawdown. The nine earlier sessions returned **−10.65 points**. Both runs assumed one index unit and zero fees. These are retrospective index replays. Option-premium performance and independent out-of-sample performance remain unverified.

### December 1–10 Nifty options holdout

The retrospective holdout uses all eight regular sessions before the December 11–24 comparison window. It keeps the same 15-minute index breakout, first qualifying close, opposite-edge stop and 2R target. The signal close determines the nearest 50-point strike, with halfway ties rounded up. A bullish breakout buys a call and a bearish breakout buys a put. The replay uses one lot of the fixed December 29 expiry across all sessions. The Kite instrument master supplied a 65-unit lot for every selected contract. [NSE monthly expiry circular](https://nsearchives.nseindia.com/content/circulars/FAOP68747.pdf)

Entry is modeled at the next option candle's open. A stop or target observed in an index candle exits at the next option candle's open. If the session ends first, the position exits at the last option candle's close. Both fill bars must report at least one lot of traded volume. The model adds adverse slippage of the greater of 0.50 premium points or 0.25% per side and rounds against the fill to the contract tick. Fees include ₹20 brokerage per side, sell-side STT rounded to the nearest rupee, NSE transaction charges, SEBI fees, IPFT, buy-side stamp duty and GST. These are modeled fees. The candles provide no bid/ask or order-book depth for fill validation. [Zerodha charges](https://zerodha.com/charges/) · [STT and rounding](https://support.zerodha.com/category/account-opening/resident-individual/ri-charges/articles/how-is-the-securities-transaction-tax-stt-calculated) · [IPFT charges](https://support.zerodha.com/category/account-opening/resident-individual/ri-charges/articles/ipft-charges)

Kite provided 1,000 index candles and 1,000 exact option candles. Eight trades replayed, with four wins and four losses. Gross P&L after ₹991.25 of modeled slippage was −₹3,991.00. Estimated fees were ₹829.71, leaving **−₹4,820.71 net** and a ₹12,749.68 peak-to-trough drawdown on realized replay P&L. All eight fills had data. An incomplete option archive is flagged and its covered total is reported separately from full-holdout P&L.

The December loss was already ₹2,999.75 at the raw candle prices, before ₹1,820.96 of combined slippage and fees. The four index-stop exits lost ₹17,221.91 net. The target exit and three time exits recovered ₹12,401.20. The average loss was ₹4,305.48 versus an average win of ₹3,100.30. The underlying index replay also lost 227.95 points under the same signal rules. The archive does not separately identify volatility, time decay or spread effects.

Run the saved archive locally to reproduce the report. This command only reads the archive. Collecting another archive from Kite requires an existing valid session and option contracts that are still active. [Kite historical candle availability](https://kite.trade/docs/connect/v3/historical/#continuous-data)

```bash
python -m app.option_opening_range replay --input data/nifty-options-2026-12-01-to-10-holdout-input.json --output data/nifty-options-holdout-replay.json
```

### November 2–30 Nifty options holdout

The longer retrospective holdout covered all 19 regular NSE sessions from November 2–30, strictly before both December samples. The fixed rules, December 29 expiry, one-lot size, slippage and fee schedule stayed the same. [NSE F&O trading holidays](https://nsearchives.nseindia.com/content/circulars/FAOP71777.pdf) · [Zerodha charges](https://zerodha.com/charges/)

Fifteen trades had both modeled fills, with six winners and nine losers. The covered trades gained **₹1,667.51 net** after ₹2,502.50 in modeled slippage and ₹1,871.74 in estimated fees. Their realized drawdown was ₹28,638.83. One session had no qualifying signal. November 3, 6 and 17 had exact option candles, but the intended exit bars each reported zero volume. The report preserves those unresolved exits and leaves full-period net P&L unavailable. The covered subtotal cannot establish the performance of the full holdout.

### November rerun with queued exits

The opt-in `liquid-bar-close` policy keeps the opening-range signals, strikes, entry-price model, premium slippage, and fees fixed. A confirmed stop or target queues a sell. A position still open at the 15:20 IST paper cutoff queues an end-of-day sell, and new entries stop at that cutoff. The replay models an exit at the close of the first subsequent full candle with the required reported volume. It preserves the original exit trigger while waiting and leaves positions unresolved if no candle qualifies by 15:30. The candle-close price and reported volume are proxies and cannot establish an executable bid or queue position.

| Session | Original zero-volume bar (IST) | Queued exit (IST) | Eligible candle volume | Trade net |
| --- | ---: | ---: | ---: | ---: |
| Nov 3 | 15:27 | 15:27, at the close of the 15:24 candle | 65 | ₹4,226.50 |
| Nov 6 | 15:09 | 15:15, at the close of the 15:12 candle | 195 | ₹19,870.50 |
| Nov 17 | 15:27 | 15:24, at the close of the 15:21 candle | 455 | ₹906.56 |

The one-lot-volume model completed 18 trades in 19 sessions and returned **+₹30,342.75 net** after ₹3,149.25 of modeled slippage and ₹2,339.25 of fees. There were nine winners, nine losers and one session without a signal. The 15 trades also covered by the original replay gained ₹5,339.19 under the queued policy, up from ₹1,667.51. The three newly modeled exits contributed ₹25,003.56 of the new total.

The 25% participation sensitivity requires at least 260 reported units to exit a 65-unit lot. It covers 16 trades for a +₹31,983.84 subtotal and leaves November 3 and November 12 unresolved. The 16 trades matched under both queued policies returned ₹30,101.62 with the one-lot volume floor. These are candle-based scenarios with different exit times. The stricter threshold does not yield a complete holdout total.

```bash
python -m app.option_opening_range replay --input data/nifty-options-2026-11-02-to-30-holdout-input.json --output data/nifty-options-november-queued.json --exit-policy liquid-bar-close
python -m app.option_opening_range replay --input data/nifty-options-2026-11-02-to-30-holdout-input.json --output data/nifty-options-november-25pct.json --exit-policy liquid-bar-close --max-exit-participation 0.25
```

### October 1–30 holdout at 25% participation

The October replay used the unchanged queued-close policy, 15:20 IST cutoff, 25% volume cap, one-lot position, fixed December 29 expiry and prior fee and slippage assumptions. October was selected before observing its results, and it ends before the November and December comparison samples. Holding the expiry fixed gives these October contracts more time to expiry than in the November sample.

The existing Kite session returned 2,500 Nifty index candles and 2,472 exact-contract option candles across 20 regular sessions. No historical bid/ask archive was available in the workspace. The provider's historical endpoint returns trade candles, so all modeled fills use candle prices and reported volume with adverse slippage. [Kite historical candle documentation](https://kite.trade/docs/connect/v3/historical/) · [Kite quote and depth documentation](https://kite.trade/docs/connect/v3/market-quotes/)

Twelve trades had both modeled fills, with five winners and seven losers. They returned **+₹15,102.67** after ₹2,457.00 in modeled slippage and ₹1,725.83 in estimated fees, with ₹16,414.05 in realized drawdown on covered trades. Two intended entries had insufficient trade volume and one lacked an exact candle. Five exits never met the 260-unit volume threshold before the session ended. The archive and reports stay local and Git-ignored. Full-period net P&L remains unavailable.

### Opening-range strategy comparison

Strategy Lab offers four presets for complete three-minute Nifty index sessions. Use **Load candle JSON**, choose a preset, and run the validation. The saved `nifty-2026-12-11-to-24-opening-range-input.json` is an example input. The dropdown presets use one index unit and 0.5 points of slippage per side by default.

| Preset | Signal |
| --- | --- |
| Opening range baseline | First close beyond either boundary of the first 15 minutes. |
| Opening range with direction filter | First breakout only if a bullish breakout follows a positive opening 15-minute open-to-close move or a bearish breakout follows a negative move. A flat move skips the session. |
| Opening range with two-close confirmation | Two consecutive closes beyond the same boundary. An inside close or a change of side resets the sequence. |
| Opening range with retest | After a breakout, a later candle touches the same boundary, stays short of the opposite boundary, and closes outside in the breakout direction. A close inside the range resets the setup. |

All four use the next candle open for entry, the opposite range boundary as the stop, and a target at twice the distance from the confirming close to the stop. The option comparison reused all 47 archived October through December 10 sessions. It used one lot, the same expiry, fees, tick-rounded adverse slippage, the 15:20 IST cutoff, and the queued close with a 25% exit volume cap across presets.

| Period | Preset | Filled trades | Wins | Unresolved entries or exits | Net on covered trades |
| --- | --- | ---: | ---: | ---: | ---: |
| Oct 1–30 | Baseline | 12 | 5 | 8 | +₹15,102.67 |
| Oct 1–30 | Direction filter | 11 | 5 | 4 | +₹17,696.51 |
| Oct 1–30 | Two closes | 8 | 4 | 12 | +₹8,064.74 |
| Nov 2–30 | Baseline | 16 | 8 | 2 | +₹31,983.84 |
| Nov 2–30 | Direction filter | 13 | 6 | 2 | +₹9,237.18 |
| Nov 2–30 | Two closes | 10 | 6 | 8 | +₹24,449.91 |
| Dec 1–10 | Baseline | 8 | 4 | 0 | −₹7,243.49 |
| Dec 1–10 | Direction filter | 6 | 3 | 0 | −₹6,695.24 |
| Dec 1–10 | Two closes | 4 | 4 | 4 | +₹9,571.73 |

Full option P&L is available only for the December baseline and direction filter. The direction filter improved covered P&L in October and December but gave up ₹22,746.66 in November on the same 17 evaluable sessions, counting rule-based skips as zero. Two-close confirmation required a different contract from the archived baseline selection in 16 sessions. In December, its four replayable trades all won. The baseline already gained ₹4,849.31 on those same four dates, and the other four candidate outcomes are unknown. The archive has candle prices and reported volume, with no historical bid/ask.

The separate December 11–24 index sample covered ten regular sessions. The baseline returned +138.75 index points with six wins in ten trades. The direction filter returned +27.00 points with five wins in nine trades. The two-close preset returned +77.20 points with five wins in ten trades. These are retrospective results. Both variants remain in Strategy Lab for research.

Replay a saved options archive using the two-close rule. Use `nifty_opening_range_directional` for the direction filter or omit `--strategy` for the baseline.

```bash
python -m app.option_opening_range replay --input data/nifty-options-2026-12-01-to-10-holdout-input.json --output data/nifty-options-december-two-close.json --strategy nifty_opening_range_two_close --exit-policy liquid-bar-close --max-exit-participation 0.25
```


### V7.9 retest results

The retest rule uses one completed candle to arm the setup and a later completed candle to confirm it. It uses the same opposite-edge stop, 2R target, next-open entry, 15:20 IST paper cutoff, 25% queued exit participation cap and modeled costs as the other opening-range presets.

| Archived options period | Retest fills | Wins | Missing entries or exits | Net on covered trades | Sessions evaluable for both | Baseline net on those sessions | Retest net on those sessions |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Oct 1–30 | 5 | 3 | 11 | +₹6,608.82 | 9 | +₹21,960.70 | +₹6,608.82 |
| Nov 2–30 | 10 | 6 | 3 | +₹17,352.33 | 15 | +₹41,929.13 | +₹17,352.33 |
| Dec 1–10 | 2 | 2 | 3 | +₹8,922.87 | 5 | +₹7,676.40 | +₹8,922.87 |

The paired comparison includes sessions with a rule-based skip and counts those skips as zero. Nine retest signals required a different exact contract from the one in the archive. Other unresolved trades lacked an eligible fill. Full-period options P&L remains unknown in all three retest windows.

In the ten-session December 11–24 index replay, the retest rule returned +195.10 points on nine trades and drew down 237.60 points. The baseline returned +138.75 points on ten trades and drew down 355.00 points. The retest had five winners versus six for the baseline. These are retrospective samples, and the options comparisons favor the baseline in October and November. The retest remains research-only.

The V7.9 checkout replays the saved files offline. Pass the absolute path to the candle archive from the original checkout if the archive is stored there. To reproduce the retest report, run the replay command above with **nifty_opening_range_retest** as the strategy.

[Retest fill and P&L audit](RETEST_FILL_AUDIT.md)
