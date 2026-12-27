# Bollinger reentry with RSI · January–August 2025

**NO QUALIFIED STRATEGY.** The rule selected in the [prior study](BAND_HOLDOUT.md) lost money on this separate, earlier historical sample. No changes were made to the entry thresholds. These dates are now examined. This is not prospective validation.

## Method

The 27 weekly expiry files span January 2 through August 21. Use January 1 onward, regular weekdays since the previous expiry and no monthly expiry weeks. Include the shortened April 9 and April 30 cycles. Exclude holidays, weekends and special sessions. All 126 selected dates had known comparison outcomes. The 75-unit lot follows the [NSE lot circular](https://nsearchives.nseindia.com/content/circulars/FAOP64625.pdf). See the [trading holidays](https://nsearchives.nseindia.com/content/circulars/CMTR65587.pdf).

Keep the first 20-bar Bollinger reentry at two population standard deviations. Wilder RSI(14) must rise from at most 40 for calls or fall from at least 60 for puts. Use the prior weekly execution model and cost and volume screens for both variants. Trend and volatility describe the completed candles at entry and never select trades. Normal volatility means the mean 20-bar true range is above 5 and below 15 basis points of spot. Days to expiry are calendar days.

Each variant starts each day with the same fixed capital. One entry maximum. Debit including estimated fee reserve cannot exceed 5% of initial capital. This does not limit accumulated drawdown. Model the same assumed rates across dates, with no claim of reconciliation to 2025 invoices. Price spreads and queue position are unknown. Stress scenarios scale modeled fees and slippage on fixed fills without recalculating trade eligibility or orders. No claim of achievable fills.

## Outcomes

INR 10,000 produced no trades. RSI rejected 54 dates, risk sizing rejected 14 and costs rejected 58. The minimum modeled round-trip slippage of INR 75 per lot exceeds even the INR 15 upper bound on the 3% cost screen. This is a structural constraint.

INR 100,000, rounded rupees for cost stress. Net values include fees and slippage.

| Slice | Wins / trades | Net INR | Costs ×1.5 | Costs ×2 |
|---|---:|---:|---:|---:|
| Control |13/44|−11,437.37|−14,362|−17,287|
| RSI |8/25|−3,140.86|−4,807|−6,473|
| Sideways |4/13|−1,152.40|−2,019|−2,886|
| Weak bearish |4/6|3,767.43|3,364|2,960|
| Weak bullish |0/6|−5,755.89|−6,151|−6,547|
| Low volatility |1/7|−6,270.40|−6,732|−7,193|
| Normal volatility |7/17|4,105.15|2,966|1,828|
| High volatility |0/1|−975.61|−1,042|−1,108|
| Expiry day |0/1|−975.61|−1,042|−1,108|
| One day left |1/5|−2,462.87|−2,794|−3,126|
| Two or more days left |7/19|297.62|−971|−2,240|

Groups overlap across dimensions. No strong-trend fills. Of 27 weekly expiries, seven made money, eleven lost and nine had no RSI fills. Maximum reserved debit was INR 4,970.98. Gross INR 191.25 less INR 3,332.11 in modeled costs. Maximum realized drawdown INR 9,629.33. A paired bootstrap with 10,000 draws resampling whole expiry groups (seed 79) gives an illustrative 95% net range of −13,107 to +7,372 and an RSI improvement range of −1,369 to +18,335. Neither excludes zero. Do not promote or treat the small subgroups as validated entry rules.

## Reproduce

Use the [existing setup](WEEKLY_REPLAY.md), the 27 expiry files in band_stress.EXPIRIES and the same NIFTY spot file. Local educational adaptation of [TradeMarkk's minute archive](https://huggingface.co/datasets/thetrademarkk/india-index-options-1m), CC BY-NC 4.0 label. Checked all option file hashes against publisher metadata. Report hashes cover 28 inputs. Removed 1,028,051 exact duplicate observations before aggregation in the first six expiry files. Conflicting keys fail validation.

From backend with PyArrow available, choose a fresh prefix.

~~~powershell
python -B -m app.band_holdout data/weekly-hf --rsi-extension --prefix data/competition-rsi-repeat
~~~

Open the generated JSON in Strategy Lab. The RSI section contains calendar-day, trend, volatility, monthly and individual expiry breakdowns.
