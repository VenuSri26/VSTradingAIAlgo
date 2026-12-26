# Risk-normalized NIFTY options research

**NO QUALIFIED STRATEGY.** Offline replay only. No change to account capital, paper execution, broker sessions or strategy activation.

## Reproduce

From backend use the input list in QUANT_REPORT.md and a new local output filename.

```powershell
python -m app.competition @inputs --database data/observations.db --capital 500000 --risk-pct 2 --output data/competition-review-risk.json
```

Omit both flags to reproduce the earlier index-exit, single-lot report. In Strategy Lab → Options backtest comparison select the generated file. Each risk row has a different comparison sample. Inspect session details for exact exclusions. The summary CSV and filtered session JSON are local exports.

## Protocol

Three existing archives, 47 sessions from October 1 through December 10, 2026. Only the December 29 expiry is present. No proxy prices or substituted strikes. Inputs have already been examined. No forward or holdout claims.

Each session starts with the same hypothetical capital. One opportunity per strategy, no compounding. A confirmed index signal selects the nearest 50-point strike and CE for up or PE for down. Model a purchase at the next three-minute open with adverse slippage and tick rounding. Quantity depends on the opening print, before any subsequent high, low or exit. This assumes the opening price is executable with modeled slippage. Whole-bar volume is an after-the-fact feasibility check. Reject unsupported fills without using future volume to resize.

Whole lots must fit 80% cash utilization including round-trip stop fees and a planned loss budget of 1–2% of initial capital. The stop is 20% below modeled buy. The target accounts for adverse sale slippage and the historical fee schedule to reach at least 2R net at trigger prices. R measures actual after-cost P&L divided by planned stop loss. The research fee model differs from paper settings. These simulations change the original index exits to premium barriers, so their results cannot isolate sizing effects alone.

Stop wins ties within a positive-volume candle. Missing pre-trigger bars invalidate the path. Zero-volume bars cannot trigger. Queue after confirmation or at 15:20 IST and take the first eligible later bar close. Both sides require four times the order quantity in reported units. A delayed fill can exceed planned loss or miss the target. No observed spread, queue priority or partial fills. This is a fixed-budget daily experiment. Full-period risk, peak-equity drawdown and sequential account viability remain unknown where outcomes are missing.

## Entry rules

* S01 retains the four existing opening-range signal rules.
* S03 buys on the first 5/13 EMA cross after 13 completed three-minute bars.
* S19 fades the first close back inside the initial 15-minute range after an outside close.
* S06 variant requires the first S01 signal's exact ATM option to close above its preceding five highs, with six consecutive positive-volume candles. This is a confirmation filter, not a standalone chain scan.

## Results in rupees

For both 10,000 and 100,000 capital there were zero modeled fills. Baseline rejected 45 sessions on budget, one lacked an entry bar and one had no signal. Missing data prevents inferring the outcome of all possible trades.

At 500,000 hypothetical capital and 2% risk each strategy is paired only with baseline on mutually evaluable dates. No date was evaluable across all seven. Skips count as zero on resolved dates. Unresolved outcomes never count as zero.

| Rule | Unresolved / 47 | Paired dates | Trades | Wins | Net | Baseline same dates | Total R | Drawdown INR |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Opening range |15|32|31|18|22853.82|22853.82|2.849|21109.43|
| Directional |11|32|25|13|−4883.05|22853.82|−0.916|36433.24|
| Two closes |27|20|19|15|28491.68|38993.78|3.751|13844.11|
| Retest |18|25|15|12|29143.48|53883.51|3.670|9044.91|
| EMA |43|4|4|1|−7554.94|−8718.96|−0.701|9126.26|
| Failed breakout |38|6|0|0|No fills|22794.33|—|—|
| Premium confirmation |15|31|25|16|46052.50|28365.36|6.442|16445.84|

The premium filter changed only five paired outcomes. Its net advantage of 17,687.14 has an illustrative 95% interval of −1,896 to 43,188 from 10,000 independent paired-date resamples with replacement (NumPy default_rng seed 79, sum of daily deltas). This ignores serial dependence, selection bias and multiple comparisons. 14 premium histories were incomplete or illiquid. The reversal had 38 mismatched contracts. No trigger-level budget overrun was observed on filled rows, but missing exits can conceal losses. The next test needs an independent multi-strike archive.

## Historical data leads

Public catalog and documentation checks only. No account access, paid calls, new installations or bulk imports.

| Source | Evidence | Use and limits |
|---|---|---|
| [NSE derivatives reports](https://www.nseindia.com/all-reports-derivatives) and [contract history](https://www.nseindia.com/report-detail/fo_eq_security) | Official daily market records and UDiFF bhavcopy | Cross-check dates, prices, volume and OI. Daily data cannot establish minute fills. |
| [TradeMarkk dataset card](https://huggingface.co/datasets/thetrademarkk/india-index-options-1m/raw/main/README.md) and [NIFTY files](https://huggingface.co/datasets/thetrademarkk/india-index-options-1m/tree/main/options/NIFTY) | Public metadata listed 267 NIFTY expiry files up to August 4, 2026. One-minute OHLCV and OI, partial strikes. | Educational use, CC BY-NC 4.0 label. Earlier research candidate only. No December 29 contract in the listing. |
| [Rissin catalog](https://huggingface.co/datasets/rissin/nse-options-intraday/raw/main/README.md) | Publisher describes NIFTY minute bars from October 2024 into 2026, intraday OI absent. | License marked other. Source terms and precise date coverage need confirmation. |
| [Upstox expired contracts](https://upstox.com/developer/api-documentation/get-expired-historical-candle-data/) | Official expired candle endpoint including one and three minutes. | Authenticated Plus access required. No subscription initiated. |

Before importing any third-party observations, verify usage rights and provenance, exchange session and time zone, strike and expiry mapping, historical lot size and tick, contract versus unit volume and duplicate timestamps. Compare sampled daily aggregates against NSE. Keep a new holdout sealed. None of these candle sources establishes historical bid/ask execution.
