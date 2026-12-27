# VSTradingAI on this PC

Read the [paper desk guide](PAPER_DESK.md) for the live-data simulator, risk settings, alerts and journal.

Double-click **VSTradingAI Local**. The desktop shortcut opens http://127.0.0.1:8014/ after local startup checks. Open it again to reopen the browser. One process serves FastAPI and the compiled React interface. No AWS instance, Node process or external database is required. The local dashboard starts even when the existing Option Watch session is unavailable. The older 8012 preview is independent. Port 8000 is reserved briefly during Zerodha sign-in.

Look for ZERODHA and ORDERS OFF. [Health](http://127.0.0.1:8014/healthz) shows LIVE as the configured market data mode, PAPER_ONLY for execution and live_orders_enabled false. LIVE alone does not mean the session works. Read [desktop status](http://127.0.0.1:8014/_desktop/status) for market.connected, market.fresh, market.reason and the oldest exchange timestamp. Missing prices stay unavailable. The launcher blocks broker account and order actions. The desktop paper desk runs its own simulation and local alerts. Strategy Lab validation remains available.

## Sign in with Zerodha

1. Double-click VSTradingAI Local and open [Setup](http://127.0.0.1:8014/settings). Keep Option Watch stopped. Use the exact loopback address. The desktop uses its own session and has no dependency on Option Watch.
2. In your existing [Kite developer app](https://developers.kite.trade/apps) verify that the registered redirect is http://127.0.0.1:8000/zerodha/callback. No new subscription is required for this flow. The desktop reserves port 8000 temporarily for that callback. It never stops another listener.
3. Enter the existing API key and API secret only in the local Setup form. Select Sign in with Zerodha. Enter brokerage credentials and the second factor only on Zerodha’s official site. Complete the redirect in the same browser within five minutes. Never paste a callback, key or token in chat.
4. Confirm Setup returns and shows the result. On successful exchange the local desktop saves the app settings and session in one user-protected Windows file under %LOCALAPPDATA%\VSTradingAI\Local\kite-primary.dpapi. The project, logs and journal backups do not need these values. On later days click Sign in with Zerodha to use the saved app settings. Change Kite app lets you replace them after a successful exchange.
5. The supervisor detects the changed file automatically. Check [desktop status](http://127.0.0.1:8014/_desktop/status) for market.connected, market.fresh and the exchange timestamp. Check [Auto Paper](http://127.0.0.1:8014/auto-paper) for desktop readiness. The separate server automation workers stay disabled.

The read-only adapter requests NIFTY 50, India VIX and nearby NIFTY CE and PE quotes. A saved session is distinct from a validated market-data response. During regular market hours the oldest required quote must be within the configured freshness threshold. A closed market can have old or incomplete prices. An unavailable feed gives NO_TRADE. No scheduled login or order execution is enabled. The subscription may have other permissions. The application restricts its use to authentication and market reads.

A callback mismatch can result from switching browsers, starting another login or leaving a stale tab open. Open a fresh Setup tab and begin again. If port 8000 is occupied, close the conflicting service before signing in. If already signed in, avoid unnecessary retries. Never copy the protected file between Windows accounts. [Kite sign-in and token lifetime](https://kite.trade/docs/connect/v3/user/).

Closing the browser leaves the server running. Double-click Stop VSTradingAI Local to shut it down cleanly. The previous shared-session instructions and older mock preview in the dated audit manual do not apply to this desktop launcher.

## Backups and recovery

Paste `%LOCALAPPDATA%\VSTradingAI\Local` into File Explorer. The database is data\vstradingai.db. The backups directory contains the newest 30 automatic SQLite snapshots with UTC names. Snapshots run before migration of an existing database, after initialization, every 24 hours while running, and at graceful shutdown. SQLite online backup includes committed WAL changes. Integrity is verified before publishing. The same disk cannot protect against device failure. Historical Parquet, JSON reports, credentials and unrelated databases are outside this backup.

Check [desktop status](http://127.0.0.1:8014/_desktop/status) for the latest active-session snapshot and backup_error. Scheduled failures retry in ten minutes. For startup failures check launcher.log. If 8014 belongs to another program the launcher leaves it alone. Do not terminate unrelated processes.

For recovery stop the server first. Keep a separate copy of the data folder including WAL and SHM files. Move the current database and any matching -wal and -shm files together to a separate recovery directory. Copy a verified snapshot into data as vstradingai.db, keeping the original snapshot. Restart and verify journal counts and health. A missing database with existing snapshots prevents silent reinitialization.

## Maintenance

Keep the worktree, local Python 3.11 installation and .desktop directory in place. The current local environment uses packages copied from the working audited Python environment. A clean checkout needs equivalent compatible dependencies installed in .desktop\venv and frontend node_modules. The repository lock differs from the tested versions. After frontend changes, stop the local server and run these from the checkout in PowerShell.

~~~powershell
.\scripts\build_local_ui.ps1
.\scripts\install_local_shortcuts.ps1
~~~

The second script only recreates the two Windows shortcuts. No AWS or Option Watch services are managed by these scripts.

## Historical Auto Paper

Open [Auto Paper](http://127.0.0.1:8014/auto-paper) and choose **Run both paper accounts**.
The run continues if you leave the page. Keep the desktop backend running. Choose ₹10,000
or ₹1,00,000 to inspect the last completed run, expand the session table, or download
the journal CSV and pre-market and post-market reports (one JSON object per line).
Timestamps in the journal are UTC. The table displays IST.

The desktop launches an isolated mock worker for each account. It uses the local
`backend/data/weekly-hf` NIFTY and April–May 2026 front weekly Parquet archive
and PyArrow (installed in the environment or the local archive's .lib directory).
No broker credentials, external reporting or order routing are needed. Each run creates
a new directory in `%LOCALAPPDATA%\VSTradingAI\Local\historical`. Each account
has its own data/paper.db, data/reports.jsonl, journal.csv and result.json.
Only a completed pair replaces latest.json. Older runs remain on disk.
If a worker fails, inspect worker.log in the newest run directory.

The replay schedules reports at 09:00 and 15:40 IST. Each account starts every
session with fixed capital. The first 15-minute opening range breakout can open
one 65-unit lot at the next bar open. Strike selection uses the previous completed
bar from ATM up to 20 steps out. The entry bar must support the fill at 25% of
reported volume. A rejected fill cannot switch strikes. Full premium plus estimated
fees must fit 5% of capital. The paper supervisor also caps planned stop risk at 2%.
Both planning and settlement use Strategy Lab fees with ₹20 per order. The monitor
uses eligible three-minute closing marks reduced by ₹0.50, with ₹0.50 added on entry.
It exits at a stop, the single full target, or the first eligible end-of-day observation.
Missing spot sessions are skipped. An unresolved open trade blocks publication.
Gaps and missing bars can push realized loss past planned risk.

These are historical simulations. The archive cannot validate intrabar execution,
live spreads, quote freshness or the live agent approval pipeline. The independent desktop paper desk handles automatic simulated entries and exits on fresh data.

## Scheduled read-only analysis

Open [Auto Paper](http://127.0.0.1:8014/auto-paper) to inspect the schedule, current regime,
freshness at the last analysis check and historical comparisons. The desktop app runs
the observer independently of browser tabs. The Windows task installed with
`scripts/install_analysis_schedule.ps1` uses the logged-in user's interactive session,
daily at 08:30 and at login, with a trading-calendar check. Windows must be on India Standard Time, awake and
signed in. The launcher checks the project exchange calendar before scheduled startup.
The desktop can remain open outside the window. Automatic market reads pause at 16:00.
Use Setup to renew a rejected or expired Kite session.

The observer writes to `%LOCALAPPDATA%\VSTradingAI\Local\analysis\YYYY-MM-DD.jsonl`
every 30 seconds from 08:30 until 16:00 IST on regular trading days. Before and after
regular trading it records feed status and available snapshots. During regular trading
it requires fresh index data and completed three-minute bars. It records the first
trend and reentry signals separately when they appear on the most recent bar.
Repeated observations of the same bar are snapshots of one signal.
Live bid and ask observations and 5% debit estimates are indicative only.
No paper or broker orders are submitted by the observer.

Run `.desktop\venv\Scripts\python.exe -I -B scripts/study_local.py` to regenerate the
separate strategy comparison using the existing weekly archive. It uses fixed daily
capital, one lot, modeled fees and slippage, stop-first intrabar triggers, then a queued
exit at an eligible later close with at most 25% participation. The selector uses
the earlier of trend-aligned two-close breakout or band reentry with RSI reversal,
weak or sideways trend and normal volatility. Both require normal volatility.
Screened variants additionally check prior liquidity and round-trip cost.
A veto cannot reroute the order. Historical results reuse previously studied periods.
The 5% cap applies to full debit with estimated fees. Aggregate P&L assumes capital
resets each day and does not represent a compounded portfolio.
