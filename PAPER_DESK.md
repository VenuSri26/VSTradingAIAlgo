# VSTrading Local paper desk

## Start and stop

1. Open **VSTradingAI Local** or [Auto Paper](http://127.0.0.1:8014/auto-paper).
   Keep Option Watch off. Only the desktop build runs the paper desk.
2. In [Setup](http://127.0.0.1:8014/settings) use an existing market-data-enabled
   Kite application with redirect `http://127.0.0.1:8000/zerodha/callback`.
   Supply app settings there on first use. Complete login and verification at
   Zerodha in the same browser. The app exchanges the short-lived request token
   server-side. Windows DPAPI protects the saved credentials under the signed-in
   user. Do not share callback URLs or copy this file. Kite access normally
   expires at 06:00 IST the next day. Renew from Setup on expiry.
3. Auto Paper starts enabled. **Pause paper entries** cancels pending entries,
   preserves monitoring and persists through a restart. **Resume paper entries**
   accepts new signals only. Closing a browser tab leaves the service running.
   **Stop VSTradingAI Local** stops monitoring too. Avoid stopping with open positions.
4. Verify the stream, last check, local alerts and order-disabled label on Auto Paper.
   The server-only readiness page describes a different set of workers.
   A connected socket alone cannot authorize a simulated fill.

The scheduled task uses the logged-in Windows account. Keep the PC awake.
Default weekdays follow the project's NSE F&O calendar, with a 45-minute
pre-open window and 30 minutes after close (08:30–16:00 Asia/Kolkata).
The local pre-market alert is due at 08:30, the closing alert at 15:30.
Special sessions shift both. The task can start the backend at login during
the scheduled window. A late start can generate late reports. A PC offline
for an entire session cannot reconstruct missed alerts or prices.

## Settings

Open `%LOCALAPPDATA%\VSTradingAI\Local` in Explorer. The desktop creates
`paper.json` there. Stop the backend before editing and restart it afterwards.
Keep secrets outside the checkout. Never put a Kite token in this file.

| Setting | Meaning |
| --- | --- |
| capital | Fixed simulated capital in rupees, initially 100000. Set to 10000 for the smaller account. Change only while flat. |
| risk_pct | 1–5. Both estimated full premium with fees and stop risk must fit this percentage. |
| daily_loss_pct, exposure_pct, max_open | Defaults 3, 10 and 1. Realized net losses and open initial risks consume the daily limit. No duplicate contract. |
| watchlist | Map of display names to positive Kite instrument tokens. Keep NIFTY 50 at 256265. Additional instruments are streamed and summarized. Signal generation covers NIFTY options. |
| strikes | Nearest expiry, up to 20 strikes each side of ATM. Active contracts remain subscribed through expiry. |
| strategies | Any nonempty subset of trend and reentry. |
| min_score | Initial floor 72 before the first signal. Afterwards the stored version controls the floor. |
| min_rr, spread_pct | Minimum net reward/risk 1.5 and maximum spread 1% of ask. |
| max_age, lifetime | Maximum quote age 10 seconds and signal lifetime 90 seconds after bar close. |
| minimum_sample | Default 30 in training and 30 retained holdout trades for a proposal. |
| sessions | ISO date keys. Set null for closure or a pair of HH:mm times for an exchange-announced special session. |
| events | Filenames of local JSON arrays under the events subfolder. Each item needs an ISO date and should include a title and source. |
| webhook | Optional private HTTPS JSON receiver. Blank keeps all alerts local. |

Use `"events": ["calendar.json"]` with a file such as
`[{"date":"2026-12-28","title":"Example only","source":"My calendar"}]`.
An illustrative override is `"sessions":{"2026-12-27":["18:00","19:00"]}`.
Use actual exchange dates only. After calendar edits rerun
`& .\scripts\install_analysis_schedule.ps1` from the checkout to register
additional special starts. The supplied holiday tables cover 2026 and 2027.
Use sessions aligned to three-minute bars. Unknown years default to closed.

## Rules and fills

Only completed NIFTY three-minute bars are used. The first two consecutive closes
beyond the first five bars must agree with the trend. The alternative buys the
reversal on the first reentry inside a 20-bar two-standard-deviation band.
It requires weak or sideways conditions and a rising Wilder RSI from at most
40 or falling RSI from at least 60. Both require normal volatility. The existing
regime classifier uses directional efficiency and true range over up to 20 bars.

Rank the best eligible call or put per strategy. Signal quality contributes
35 points (trend efficiency scaled to 0.65, or one minus absolute efficiency
for reversals), displayed two-sided depth up to five lots contributes 20,
spread headroom 20 and net reward/risk up to 2R contributes 25.
Reject estimated flat round trips over 3% of premium. No new signals in
the last 15 minutes. An unchanged signal ID cannot create a second trade.

A fresh subsequent exchange timestamp and ask at or below the signal limit
are required. The simulated buy uses ask plus the larger of ₹0.50 and 0.25%,
rounded adversely to the tick. The exit uses bid less adverse slippage
with a one-tick floor. The stop is 20% below the planned fill. The target
models 2R after costs. The shared Strategy Lab fee schedule includes ₹20 per
order and estimated taxes and charges. One whole lot only. No partial fills.
The observer checks the latest stream snapshot approximately every second.
Fast intrasecond moves can be missed. Stops and daily limits cannot guarantee
realized losses stay within budget. End-of-day liquidation starts ten minutes
before close. Without valid bid depth the position stays unresolved and
is reported. An expired contract with no exit needs manual reconciliation.
The desk never routes orders to a broker.

## Journal, notifications and learning

SQLite in `data\vstradingai.db` holds desk_signals, desk_state, desk_alerts
and desk_evidence. They share the desktop backup policy. The signal ID links
the plan, simulated entry, exit and alerts. Dated exports are in
`journal\YYYY-MM-DD.csv` by signal day, including skipped and pending rows.
Close any Excel lock on an export so it can refresh. Auto Paper provides downloads.
The historical research accounts and credential-free replay are separate.

SQLite is the durable local notification log. New messages go to the optional
webhook only when configured. The JSON body includes code, severity, message,
action and metadata.event_id. The receiver must honor the Idempotency-Key header
for retry safety after an ambiguous network failure. Retries wait one minute.
The dashboard shows queued counts. Reports use observed price moves and label
unavailable data. Events come only from the configured files.

After each close the desk records an evidence snapshot for a five-point higher
score floor. It splits completed session dates chronologically in half within
the active version, excludes boundary-crossing trades from training and applies
the fixed filter to later recorded fills with actual simulated fees.
Validation requires the minimum samples, positive improved holdout net,
higher expectancy and no worse drawdown. This is a retrospective filter study.
It cannot model replacement trades, and repeated checks reuse observations.
Review evidence under **Journal learning and policy review**. Approval and rollback
require a flat book. Neither happens automatically. Keep other rule settings
constant during a comparison.

## Offline verification

From the project root run in PowerShell

```powershell
Set-Location backend
& ..\.desktop\venv\Scripts\python.exe -B -m app.desk_replay
```

The command creates a fresh temporary SQLite ledger and CSVs using a synthetic
market fixture, including a restart and a zero-trade day. It needs no credentials
and never dispatches externally. The printed P&L tests arithmetic only.

Official references include [Kite login](https://kite.trade/docs/connect/v3/user/),
[streaming and full depth](https://kite.trade/docs/connect/v3/websocket/),
[quotes](https://kite.trade/docs/connect/v3/market-quotes/) and
[session errors](https://kite.trade/docs/connect/v3/exceptions/).

## Learning & Intelligence

Open [Learning & Intelligence](http://127.0.0.1:8014/learning) in the desktop app.
Choose the active or shadow book, a session and a strategy. Select a journal
record to inspect fills, fees, stop risk, the lesson and links to earlier
matches. The session disclosure contains pre-market and closing analysis.
Realized net, drawdown and win rate use only exits in the selection, in exit
order. Flat exits count in the denominator. The active score proposal uses
the full active history independently of filters. Shadow coverage may start
later than active coverage. Check Auto Paper for paired comparisons.
The read-only page polls local journal snapshots every 30 seconds and never
sends journal contents to an external model. It uses the local statistical
forecast and policy evaluator. To revert the view, restore the prior desktop
build and launcher together while flat. No schema change is involved.

## Daily learning in Auto Paper

Open **Auto Paper → Session and daily learning**. Verify or renew the Zerodha
session in Setup. Once connected, leave the desktop running and the computer
awake. The Windows task starts the app at 08:30 IST or on interactive login
during the scheduled window. Look under Market analysis for the latest
pre-market update and the closing report. Alerts stay local unless a webhook
has already been configured. Verify an executable fresh stream separately.

Every 30 seconds an independent worker reads the active and shadow journals
using read-only SQLite snapshots. It rebuilds daily CSVs on changes and
startup. Look under the Local folder in learning and shadow/weekly-v2/learning.
Close a locked spreadsheet to let the worker retry. Entries have a signal ID
that links to the detailed simulated journal. Daily totals repeat on every row,
so sum the individual net column only. An exit carried to another date counts
on its close date. A blank signal ID represents a session with no records.
Missing coverage cannot prove no setups existed.

The model predicts net R using an expanding mean for the same version,
strategy, direction and market regime within one book. Only positions closed
before the signal date qualify. Each sheet freezes the evidence available
before that session. The latest five examples and the full list of signal
IDs link back to previous journals. After minimum_sample matches (default 30),
compare absolute forecast errors with the same version's overall prior mean R.
After another minimum_sample scored outcomes, lower average error earns review
only. Scores exclude vetoes and unfilled signals. Related observations may be
correlated. Lower error alone does not establish profitability or causation.
The model never changes entries, exits, risk limits or versions. The separate
policy review still requires explicit approval and a flat book.

To roll back the feature, restore the prior desktop code and UI together
while flat and restart the app. No database migration or journal deletion is
needed. The learning exports are derived from the retained ledgers.
