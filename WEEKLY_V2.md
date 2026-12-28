# Weekly NIFTY v2 research replay

Run from the backend directory with the project environment and PyArrow installed.

```powershell
python -B -m app.weekly_v2 data/weekly-hf data/weekly-hf/run-v2/comparison.json
```

The offline runner writes the source file hashes, exclusions, cost feasibility bounds, aggregate results and day-level events to JSON. The sibling CSV contains individual simulated fills. Keep both files local. No Kite connection, webhook, live paper ledger or active policy is used.

## Frozen comparison

- The archive windows come from `strategy_study.windows`. Use 2025 for development and the later 2026 windows as a chronological check. Prior studies used these data. No claim of an untouched sample is warranted.
- Use the first weekly-v1 eligible trend and Bollinger reentry candidates, recomputing the paper rank on the completed prefix. Both policies inherit the same live score threshold, screening and entry budget checks. One lot at a time, fixed daily capital, 5% maximum full debit including estimated fees, 3% daily loss limit. There is no compounding or replacement strike after selection.
- For v2 trend entries the confirmation close must extend beyond the preceding close, the confirming candle must move in the same direction and the close must clear the 15-minute range by at least 0.25 times the regime engine's mean true range. Require directional quality of at least 60% (signed efficiency at least 0.39 in the trade direction) and a rising option close over the last three minutes. Reject absent or untraded momentum references. A completed three-minute close back inside or through the range invalidates the trend. The other exit rules and the reentry strategy are shared.
- Sessions require 125 complete index bars and a nonempty option archive. Screen only available strikes with sufficient volume. Missing entry or exit minutes on a selected order are unresolved. Exclude those dates from both results for that capital and spread. A missing momentum reference vetoes v2. Performance covers observed contracts only.

## Execution assumptions

The archive has minute OHLCV, without quote depth. Treat the last completed minute close as a midpoint proxy. Model a half-spread of 10 basis points per side, rounded outward to a ₹0.05 tick, and repeat at 5 and 20 basis points. Model depth as whole lots within 25% of minute volume. These scenarios cannot establish historical executable quotes.

Sample the next minute close once inside the 90-second limit window. The entry must still pass the limit, cost, depth and risk checks. Monitor subsequent minute bid extremes with stop priority on an ambiguous bar. Queue a premium trigger for the next liquid minute open. A confirmed range invalidation or the 15:20 IST cutoff can execute at the following minute boundary. Never fill through a missing bar.

Apply the desk's current charge schedule uniformly for comparability, including brokerage, transaction charges, SEBI, IPFT, GST, sell STT and stamp duty. The shared fill model includes at least ₹0.50 adverse slippage per side or 0.25%, whichever is greater, rounded against the trade. The double-cost diagnostic subtracts all modeled friction again on unchanged fills. The spread scenarios independently rerun selection and execution.

Treat zero trades as no evidence of expectancy. Require new forward paper evidence before considering a version change.

## Forward comparison on VSTradingAI Local

The local runtime starts weekly-v2 in shadow mode alongside the active weekly-v1 paper desk. Both receive the same read-only Zerodha snapshots and timestamps. The active desk processes each observation first. Shadow exceptions are reported separately. The shadow desk has no broker submission path or external notification sender. It cannot approve changes to the active strategy.

Open **Market Overview** or **Auto Paper** and look for **Weekly comparison**. The table pairs signals by confirmation time and strategy from the first shared healthy observation each IST day. It shows accepted signals, shadow vetoes and their reasons, simulated fills, open positions, exits, realized net and estimated open P&L. Stale or insufficient bids suppress estimates. The active full-day realized figure includes earlier trades. Earlier signals are never reconstructed as forward fills. A mid-session start can leave the active account with less daily risk capacity than the shadow account.

The two accounts simulate separate capital and risk budgets. The shadow configuration copies the desk policy including the 5% risk cap. Pausing active entries also suspends shadow entries on the next observation. Both continue monitoring exits. Each strategy family considers its first qualifying setup for the day. Starting after those setups can yield no new comparison trades until another session.

Trend confirmation uses the same gates as the offline study. Premium momentum compares the last fresh sampled option prices immediately before successive completed three-minute boundaries. Missing history after a restart or subscription change causes a veto. Range invalidation waits for a completed underlying close and a fresh executable bid. Live simulated fills use observed quote depth instead of historical spread proxies. Bollinger reentry rules are unchanged.

The shadow ledger persists under `%LOCALAPPDATA%\VSTradingAI\Local\shadow\weekly-v2\paper.db` with dated exports in its own `journal` folder. Use **Download shadow CSV** for today's export. The active journal and its backups remain separate. No automatic promotion occurs.
