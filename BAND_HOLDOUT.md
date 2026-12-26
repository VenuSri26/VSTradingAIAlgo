# Weekly NIFTY Bollinger reentry · September–December 2025

**NO QUALIFIED STRATEGY.** This is a previously unevaluated earlier sample, not a forward test. The 2026 study motivated the hypothesis. Treat these dates as examined going forward.

## Fixed rules

Use the first daily close back inside a 20-bar envelope at two population standard deviations on three-minute spot candles. Buy a CE after a lower excursion or PE after an upper one. Do not retry a vetoed signal. The control retains [existing cost and liquidity checks](FILTER_STUDY.md). Each additional test applies one screen, then all three jointly.

- Regime allows sideways or weak trends. Absolute displacement divided by total close-path travel from the first open over 20 completed bars must be below 0.65.
- RSI uses Wilder smoothing of 14 changes, seeded by the session's first 14. Calls require previous RSI at most 40 and a rise on reentry. Puts require at least 60 and a fall.
- Normal realized volatility requires mean true range over the same 20 bars strictly between 5 and 15 basis points of spot. No implied volatility is inferred.

The 5% ceiling includes the whole premium plus a fee reserve. Daily capital resets. One entry maximum per strategy per day. This limit does not cap cumulative drawdown. Strike selection, stop, target and queued execution follow [weekly replay](WEEKLY_REPLAY.md), with 75 units per lot. The same fee assumptions are held fixed for comparison and have not been reconciled to 2025 invoices. Volume substitutes for unavailable quote depth. The data cannot prove fills.

## Evidence

13 available front weekly expiries, September 1 through December 23, 2025. Monthly weeks and the October holiday expiry week are outside the sample. October 10 lacked complete spot candles. All variants compare 59 of 60 dates. No modeled 5% breaches.

At INR 10,000 no variant filled. Combined excluded 41 signals on market conditions, then 18 on costs. At one lot, minimum round-trip modeled slippage of INR 75 exceeds the 3% cost allowance of at most INR 15 before fees.

| INR 100,000 variant | Wins / trades | Net INR | Closed-trade drawdown INR | Double costs INR |
|---|---:|---:|---:|---:|
| Control |10/20|8257.72|3222.31|5569.19|
| Regime |9/19|5591.17|3222.31|3041.09|
| RSI |7/12|9638.99|1853.84|8016.73|
| Volatility |5/11|3985.26|2818.30|2506.77|
| All three |4/7|4859.50|1088.14|3914.00|

Combined removed 41 signals by market rules, nine by cost and two by budget. Maximum entry reserve INR 4895.92. The 2,000 independent daily resamples give an illustrative 95% combined net range of −3075.48 to 14075.24. All five intervals include zero. A seven-trade sample cannot support promotion. RSI alone is exploratory after multiple comparisons.

## Sources and rerun

Educational adaptation of [thetrademarkk's minute archive](https://huggingface.co/datasets/thetrademarkk/india-index-options-1m), CC BY-NC 4.0 label. All 13 option files matched publisher SHA-256 metadata. Input digests included in reports. [NSE lot circular](https://nsearchives.nseindia.com/content/circulars/FAOP70616.pdf), [expiry schedule](https://nsearchives.nseindia.com/content/circulars/FAOP68747.pdf), [holiday schedule](https://nsearchives.nseindia.com/content/circulars/CMTR65587.pdf).

Use the optional PyArrow environment in WEEKLY_REPLAY.md with the index file and dated Parquet files listed in app/band_holdout.py. From backend run the following with a fresh prefix.

~~~powershell
python -B -m app.band_holdout data/weekly-hf --prefix data/competition-band-repeat
~~~

Open either JSON in Strategy Lab. The combined preset drives the default cards. Expand session details for RSI, trend, volatility and veto reasons. No broker access or model activation.
