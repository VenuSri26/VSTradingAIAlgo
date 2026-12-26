# NIFTY weekly options · April and May 2026

Educational backtest only. **NO QUALIFIED STRATEGY.** Neither the paper supervisor nor the broker configuration receives these settings.

## Fixed-capital 5% debit limit

All rows use the same 28 complete dates. May 29 has options but no spot observations and remains unresolved. No full-window total is inferred. Simulated net INR after charges and adverse ticks, with wins/trades in parentheses.

| Rule | INR 10,000 | INR 100,000 |
|---|---:|---:|
| Opening range | −2,120.52 (1/16) | −12,615.06 (5/27) |
| Directional | −1,413.83 (1/12) | −5,542.93 (4/17) |
| Two closes | −2,065.22 (1/16) | −14,818.42 (6/27) |
| Retest | −1,844.67 (1/13) | −14,000.01 (5/21) |
| EMA crossover | −1,698.31 (1/14) | −1,471.29 (11/28) |
| Failed breakout | −1,599.11 (1/13) | −3,879.00 (6/23) |
| Premium confirmation | −1,229.29 (0/7) | −8,284.40 (5/23) |

Each rule runs independently, with at most one entry per day and daily capital reset. This is a comparison on fixed initial capital. It does not cap cumulative drawdown or maintain a 5% fraction of declining equity. No modeled individual loss or entry debit plus fee reserve exceeded INR 500 or INR 5,000 respectively. The separate stop-only diagnostic allowed larger debits and saw five opening-range budget breaches in each scenario. Those results are excluded above.

Opening-range median buy prices were INR 6.125 and 70.45. In the smaller account, unadjusted fills lost INR 318.50, modeled slippage cost INR 1,040 and charges cost INR 762.02. For INR 100,000 EMA, unadjusted fills gained INR 1,950 before INR 1,820 slippage and INR 1,601.29 charges. No parameters were optimized.

## Replay design

Use front weekly windows April 1–7, 8–13, 15–21, April 29–May 5, May 6–12, 13–19 and 27–29 (June 2 expiry). Includes expiry sessions, excludes monthly weeks, holidays and weekends. Seven signals follow [the earlier protocol](RISK_REPLAY.md). From the ATM strike scan up to 20 steps of 50 points out of the money. Choose the first observed affordable side with at least four lots traded in the preceding completed three-minute bar. Freeze strike and maximum size at that close. The next open can reduce lots or veto entry. No retry at another strike after seeing the open. The debit test reserves both legs of fees at the purchase price, covering lower modeled sell prices. Price stops at 20%, target at least 2R net at modeled trigger prices. R refers to planned stop loss. The full premium reserve is a separate constraint.

Require three distinct valid one-minute bars per three-minute candle. Ignore the separate 15:30 print. Both sides require at least four times the quantity in bar volume, an ex-post feasibility check. Stop wins ties. Exit at a later liquid close, including queued end-of-day exits. Actual spreads, depth, partial fills, exercise charges and latency are unobserved. Historical charges use the project's existing assumptions. The archive is indicative and the results are sensitive to the minimum INR 0.50 per-side slippage.

## Source and reproducibility

Adapted for local educational use from [TradeMarkk's India Index & Options 1-minute OHLC](https://huggingface.co/datasets/thetrademarkk/india-index-options-1m), attributed to thetrademarkk under its [CC BY-NC 4.0 label](https://creativecommons.org/licenses/by-nc/4.0/). Input digests are in each generated JSON. Raw files stay local. The archive reports limited illiquid strike coverage. [NSE lot circular](https://nsearchives.nseindia.com/content/circulars/FAOP70616.pdf), [expiry change](https://nsearchives.nseindia.com/content/circulars/FAOP68747.pdf), [holiday calendar](https://nsearchives.nseindia.com/content/circulars/FAOP71777.pdf).

For May 18, May 19 expiry, 23500 CE and PE, full file volume divided by 65 matched [NSE daily data](https://nsearchives.nseindia.com/content/fo/BhavCopy_NSE_FO_0_0_0_20260518_F_0000.csv.zip) exactly at 6,267,941 and 6,927,675 contracts. Last prints matched. Minute opens were 130 and 138.05 versus official 160 and 150, and some highs/lows differed. This limited cross-check does not certify intraday accuracy.

Use the backend environment plus optional PyArrow 23.0.1. In backend/data/weekly-hf place index/NIFTY.parquet as NIFTY.parquet and the seven options/NIFTY expiry files as YYYY-MM-DD.parquet. From backend in PowerShell using the local isolated library:

```powershell
$env:PYTHONPATH = (Resolve-Path data/weekly-hf/.lib).Path
python -B -m app.weekly_replay data/weekly-hf --risk-pct 5 --prefix data/competition-weekly-repeat
```

Choose a fresh prefix. Open either JSON in Strategy Lab → Options backtest comparison. Use the capped reports for the requested experiment. The stop-only diagnostic is for measuring overshoots. No sign-in, external execution, or recurring service required.
