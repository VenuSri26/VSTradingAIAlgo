# V7.9.0-paper-rc1 offline validation

**NO QUALIFIED STRATEGY** · NO_TRADE · No champion or broker activity.

## Strategy leaderboard

October 1 through December 10, 2026, three saved windows. All figures are retrospective backtests. Of 47 indexed sessions only 22 allow all four policies to be evaluated. The common set keeps legitimate skips. Each preset has unresolved sessions, so a full-period net is unavailable for every preset.

| S01 variant | Missing outcomes across 47 | Common trades | Wins | Net INR | Drawdown INR | Profit factor | Net at double costs INR | 95% resampled net INR |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Baseline | 10 | 21 | 13 | 51649.30 | 14799.21 | 2.820 | 45100.85 | −3204.79 to 113623.32 |
| Two closes | 24 | 21 | 14 | 44559.62 | 16275.38 | 2.634 | 37957.74 | −7698.20 to 103646.93 |
| Direction filter | 6 | 17 | 11 | 29629.16 | 20042.28 | 2.322 | 24431.32 | −12687.78 to 70224.25 |
| Retest | 17 | 13 | 9 | 22894.81 | 8964.59 | 2.267 | 18827.62 | −13977.09 to 59131.82 |

The retest won 9/13 but its average win barely covered its average loss (1.008 ratio). Baseline won 13/21 with a 1.736 ratio. On shared dates the retest lost INR 8080.47 on puts. Baseline calls contributed INR 50428.12, so the apparent advantage depends heavily on one direction. All four 95% intervals include a loss. The archive favors strikes originally selected for baseline. Complete-case filtering can further favor liquid dates. No causal claim or parameter change follows.

## Coverage and execution

46 single-contract sessions, 5,722 actual premium candles, 28 missing slots within those contracts and 1,467 bars reporting zero volume. SQLite stored 11,597 observations including index bars. Repeat ingestion inserted zero. The digest identifies each input. chain_at returns observed contracts for the last closed bar. No inferred chain, IV, spread, dealer exposure or depth. The local calendar limits supported years. SQLite supports indexed exact-time lookup and atomic per-file writes. DuckDB with date-partitioned Parquet is a candidate for large scans when full chains exist. No comparative throughput benchmark yet.

One archived lot per entry, next bar open subject to whole-bar volume of at least one lot. This ex-post check cannot prove opening liquidity. Unknown intrabar order uses stop first on the index. Queue exits after confirmation or at the 15:20 cutoff, using the close of a qualifying later bar at no more than 25% of its volume. Missing outcomes stay unresolved. Premium slippage is at least 0.5 points or 0.25%, rounded adversely to tick. Existing fee assumptions include brokerage, exchange, STT, stamp, SEBI, IPFT and GST. Rates need dated contract-note reconciliation. No measured latency, queue priority, partial fills or observed spreads. Double costs subtract the same slippage and fees again without changing fills.

Gross profit and loss in the JSON group positive and negative after-cost trades. Sharpe and Sortino use unannualized session P&L at zero hurdle. Drawdown uses cumulative rupees from zero. Neither percentage drawdown nor capital-normalized performance has been established. Wilson intervals describe win rates. The 2,000 seeded independent session resamples ignore serial dependence and selection bias. Trend labels use signed displacement divided by close path length over up to 20 closed bars, with 0.25 and 0.65 thresholds. Volatility uses mean true range in basis points. These are descriptive hypotheses only.

## ML leaderboard

| Index target before stop or time | Expanding predictions | Brier ↓ |
|---|---:|---:|
| Training target frequency | 25 | 0.11527 |
| L2 logistic | 25 | 0.12952 |

46 eligible signals. Training starts with 20 observations and omits the immediately preceding eligible session. Scale estimates use train data only. No calibrated CE or PE premium probability, untouched holdout, model promotion or validated predictive improvement. Freeze a protocol before acquiring unseen dates. Seek 2–3 years, at least 300 out-of-sample trades and 60 forward paper sessions. Keep unavailable results separate.

## Risk and security

Configuration, submit route and Zerodha execution adapter reject live orders. Paper risk sizing limits each entry to the remaining daily budget and 1–2% configured capital risk, with a three-entry ceiling, at most 3% daily loss budget, 2R planned minimum after entry slippage and a ledger kill-switch check. A gap or fees can exceed planned risk. Paper sizing reserves modeled round-trip fees and stop exit slippage on whole lots. The 2R threshold remains a price-distance check before fees. A simultaneous two-setup test allowed only one open position. Ledger insertion also rechecks the daily count. Manual entry freshness and atomic loss accounting still need independent verification. This one-lot research replay does not enforce capital sizing. Do not promote its results. See SECURITY_AUDIT.md.

## User guide and isolated deployment

Use a separate local checkout with Python 3.11 and the project's pinned backend dependencies. Keep private inputs and SQLite outside static roots. No broker session is required. From backend in PowerShell, set the input directory to the location of authorized saved archives. Choose a new output name each time.

```powershell
$env:TRADING_MODE = 'mock'
$env:LIVE_ORDERS_ENABLED = 'false'
$env:PAPER_AUTO_TRADER_ENABLED = 'false'
$inputs = @(Get-ChildItem -LiteralPath ./data -Filter '*holdout-input.json' | Select-Object -ExpandProperty FullName)
python -m app.competition @inputs --database data/observations.db --output data/competition-review.json
```

From frontend with locked dependencies installed, run npm run build, then npm run test:research -- ../backend/data/competition-review.json. For a local static preview run npm run preview -- --host 127.0.0.1 --port 4173 --strictPort. Open Strategy Lab → Options backtest comparison and choose the local file. Inspect excluded dates and expand the session list. The date filters affect session JSON only. CSV contains the selected summary. No file upload is required. API-dependent panels require a separate backend. Never expose the research folder through a web server.

Production deployment is deferred. Before any authorized Ubuntu rollout, verify pinned dependencies, memory, auth and restore on a separate staging host with no credentials or notifications, one worker and separate SQLite. See DEPLOYMENT_7.9.0.md for the existing layout. Do not use its procedures to enable live orders.

## Rollback

Stop only this preview and discard no user files. Preserve the research DB and reports separately. Rebuild the prior release from fb1ee8c in a clean checkout with an isolated pre-change ledger copy, mock mode and no credentials. That revision lacks the new broker hard blocks. Run mock tests and check order denial before any use. The baseline lifecycle failure is recorded in BASELINE_TEST_REPORT.md. No production schema or service was changed. Restore rehearsal remains pending.

## Benchmark

Windows mock pytest baseline 300 passed, 1 failed in 8.18 seconds. After changes 316 passed, 0 failed in 7.89 seconds (8.80 seconds wall). One Starlette warning remains. These single runs do not establish a speed improvement. Frontend 57 modules, JS 298.58 kB (81.32 kB gzip). Server rendering tested the synthetic fixture and real report. Interactive browser and Linux load testing remain pending. See PROJECT_STATUS.md for outstanding work.
