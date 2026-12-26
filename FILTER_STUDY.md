# Weekly NIFTY entry filters, January–May 2026

**NO QUALIFIED STRATEGY.** Educational simulation only, fixed daily capital and one possible entry per rule per day. Rules are competing alternatives. Do not add their P&Ls.

## Method

Use [weekly replay](WEEKLY_REPLAY.md) selection and exits. Reserve the entire long premium and estimated charges within 5% of initial capital each day. The INR 500 and INR 5,000 budgets are per trade and do not constrain cumulative drawdown. No paper or broker settings changed.

The new 10-bar channel strategy follows a close outside the prior ten highs or lows. The EMA pullback follows an 8 EMA recross in the direction of the 8/21 trend and 21 EMA slope. Band reentry buys a call on returning from below a 20-close, two-population-standard-deviation lower band or a put on returning from above its upper band. Only the first completed signal per session is considered.

For each rule compare against its own unfiltered version. Keep the prior selected strike. At the next modeled open, reject a flat-price round trip costing over 3% of raw premium turnover on the buy side, including fees and adverse slippage on both legs. Each of three preceding three-minute bars must show at least 20 times the order quantity. Missing history is unresolved. Volume cannot reveal the actual spread or queue position. The open is assumed executable subject to the original volume checks. Costs are the same modeled schedule across periods, not dated broker invoices. Filter thresholds are experimental choices.

## Results

The INR 10,000 scenario had no filtered fills. Even the minimum modeled round-trip slippage of INR 1 per unit costs INR 65 for one lot, above 3% of the entire INR 500 budget before fees. Every otherwise eligible entry failed on cost. This follows mechanically from assumptions. It is not evidence of strategy quality.

INR 100,000 results on 75 comparable dates. Net amounts in INR after simulated costs.

|Rule|Unfiltered|Filtered|Wins / trades|Cost vetoes|Filtered max drawdown|
|---|---:|---:|---:|---:|---:|
|Opening range|−19,396.04|−13,482.05|15/60|14|14,817.24|
|EMA crossover|−13,798.04|−7,886.48|18/55|19|12,022.46|
|Channel|−18,712.53|−18,476.21|13/57|18|23,251.42|
|EMA pullback|−29,057.93|−20,922.75|15/59|15|23,641.00|
|Band reentry|10,533.75|5,552.88|19/54|20|9,447.88|

No incremental volume vetoes. Filtered band reentry earned 689.16 in January–March and 4,863.72 in April–May. Profit factor 1.168. Double modeled costs give −1,104.49. The seeded 2,000-session-resample 95% net range spans −15,689.46 to 28,884.63. This ignores serial dependence and strategy selection. January–March was a separate earlier sample, not forward validation. Seek an independent later period with observed spreads before considering promotion.

## Coverage and reproduction

Local educational adaptation of [thetrademarkk's one-minute data](https://huggingface.co/datasets/thetrademarkk/india-index-options-1m) under its [CC BY-NC 4.0 label](https://creativecommons.org/licenses/by-nc/4.0/). Use the setup in WEEKLY_REPLAY.md plus the ten expiry files in weekly_replay.EARLY. File hashes are in each report. Removed 19,278 exact duplicate rows in the January 6 file. Conflicting minute keys still abort. Only regular front-weekly windows are included. May 29 lacked index data. Two additional low-capital unfiltered band paths had missing bars and were excluded from that pair. No missing fill was assigned a return.

From backend with the optional PyArrow environment:

~~~powershell
python -B -m app.weekly_replay data/weekly-hf --filtered --risk-pct 5 --period jan-may --prefix data/competition-filter-repeat
~~~

Use jan-mar or apr-may for separate checks. Use a new prefix each run. Strategy Lab → Options backtest comparison accepts the generated files. Select a filtered preset for its summary and inspect sessions for the cost percentage, minimum volume and veto reason.
