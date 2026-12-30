# Recurring NIFTY signals · offline study

Reproduce from backend with the same private inputs and PyArrow environment as [the batch](BACKTESTING_GUIDE.md). Run `python -B -m app.quant_recurring data/weekly-hf`. This writes only the private recurring-report.json in the archive directory. Keep it outside Git. Report cases use half-spread bps / capital keys. Inspect results, blocks, rejects and fills. Occurrence counts are per family per day, including rejected signals. A repeat need not be a second fill.

## Design

- Reference is weekly-v1 trend and reentry with today's additional risk guards, equivalent to foundation in the earlier study. Every variant retains this reference. First adds only the first channel and first pullback. Breakouts and pullbacks add the named family with recurrence. Both adds both recurrent families.
- Use completed 3-minute closes beyond the previous ten bars' high or low. Require a fresh edge after the breakout condition resets. Pullbacks cross back through EMA8 in the prevailing EMA8/21 direction with EMA21 sloping the same way. Opposite sides share a six-minute family cooldown. Reset each trading day. No new entries from 15:15 IST.
- Rank using available prior minute option data. Compare the next minute close to the entry limit within its 90-second lifetime. Check depth, premium, spread and stop risk again at fill. Resolve same-time candidates by score then strategy. Simulate one lot, at most 25% of minute volume. Stop takes precedence on a same-bar tie. Queue exits to the next sufficiently liquid minute. Exclude unresolved days pairwise across all arms in each case.
- Daily fixed capital, 5% debit including fees, 1% planned loss, 3% cumulative loss budget, at most three fills and one open position. Require at least 2R net. Gaps can exceed planned loss. No intraday compounding.
- Outward tick rounding, modeled half-spreads, slippage per side of max(0.50 points, 0.25% of premium), INR 20 brokerage per order plus the project's fixed transaction and tax estimates. These are candle proxies without historical order books or date-specific contract notes. Double costs charges the same estimated friction twice on unchanged fills.
- The same historical sessions have been examined before. This is exploratory and no variant changes the running desk.

## Results

260 paired dates between January 2025 and May 2026. Two missing sessions (2025-10-10 and 2026-05-29), zero additional exclusions. The batch took 188.41 seconds. INR 10,000 produced zero fills in all 15 runs. INR 100,000 produced zero fills at 10 and 20 bps per side in every arm. At 10 bps all 5,714 combined events failed contract selection. See the [default stop feasibility check](PERFORMANCE_COMPARISON.md). No-fill expectancy is undefined.

INR 100,000 at the optimistic 5 bps half-spread, amounts in INR.

|Arm|Events|Fills|Wins|Repeat fills|Repeat net|Friction|Net|Mean|Daily equity max drawdown|Double cost net|Losses exceeding 1%|
|---|---|---|---|---|---|---|---|---|---|---|---|
|weekly-v1|233|2|0|0|0|255.6|-1272.85|-636.42|1272.85|-1528.45|0|
|first|753|7|2|0|0|911.93|797.57|113.94|3788.07|-114.36|1|
|breakouts|3442|31|9|27|-4934.75|4002.79|-4620.29|-149.04|8922.56|-8623.08|6|
|pullbacks|2505|18|7|13|1803.13|2334.11|1013.39|56.3|3844.71|-1320.72|2|
|both|5714|41|12|34|-3946.42|5303.6|-3148.85|-76.8|8224.42|-8452.45|8|

The combined arm added 4,961 events over first-only and 34 additional fills. Repeated fills lost 3,946.42. Standalone additions are portfolios competing for one slot, so their outcomes cannot be summed. The pullback arm filled on just 16 days over nine expiries, all in 2026. Its adjusted daily mean interval spans −56.06 to +63.85. Its worst loss was 1,033.84 despite planned risk at or below 991.76. No promotion. Validate on new time-aligned bid/ask data before considering shadow activation.

## Verification

428 backend tests passed with one warning, two launcher checks passed, dependency and frontend research checks passed. New tests cover edge rearming, future-bar independence, discontinuities, both pullback directions, cohort exclusions, same-bar and open-trade collisions. A second pass over all fill records checked three-per-day, non-overlap, reserve and initial risk, prior daily losses plus next risk, and net reconciliation. No live or shadow strategy changed.
