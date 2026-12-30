# Live opportunity monitor

Open [Quant Research](http://127.0.0.1:8014/quant) from the desktop sidebar or the link in Auto Paper. Refresh an already open tab after updating. The monitor starts with VSTradingAI Local and continues while the app runs, independently of the browser. No additional login, feed or notification service is required once Setup reports fresh Zerodha data.

## What is recorded

The first healthy evaluation within the 90-second signal window after each completed three-minute Nifty bar records the index level and nearest available call and put depth. This includes no-setup bars. Look under ATM quotes when no raw setup fired. Monitoring starts when the app starts, with no retroactive reconstruction. No new observations in the final 15 minutes of the session.

For each weekly-v1 trend or band reentry and each recurring Pullback v2 crossover, inspect the strategy tab. Select the time to see the reference option, exchange timestamp, bid/ask quantities, contract rejection counts and scanned books. The spread percentage is (ask − bid) / ask × 100. A ranked setup uses the selected option. A rejected setup without a selection uses the nearest scanned strike for that side. Missing or stale books stay blank. Counts refer to contracts and can exceed the number of setups. The first screen is immutable. A later weekly-v1 journal decision may differ and is shown separately. A screen pass never implies an entry.

Pullback v2 uses the existing signed trend, ATR, EMA cross and cooldown rules. The live proxy uses the last pre-boundary option price versus Kite average traded price, and successive differences in cumulative volume at four minute boundaries. Each of the last three minutes must have at least eight lots. A boundary sample must be within ten seconds before the boundary. Allow four minutes after startup, reconnect or a strike change. Missing observations reject rather than bypass the check. Historical research uses minute typical-price VWAP, so the two measurements can differ. See [Kite packet fields](https://kite.trade/docs/connect/v3/websocket/).

## Price follow-up

At 1, 5 and 15 minutes from observation time, the monitor records the first fresh bid at or after the target within 20 seconds on the same token and symbol. Each move is the later bid minus the initial ask in option points. Hover over a move for its timestamp and bid. No fees, slippage, stop, target, position size or execution guarantee is implied. Unavailable observations become Gap. A disconnected stream, closed session, restart or a contract leaving the subscription range can cause gaps. No new subscriptions are requested.

## Storage and safety

The desktop writes a separate SQLite file at `%LOCALAPPDATA%\VSTradingAI\Local\opportunities.db`. Retain it with private local backups. The date selector reads local history via GET `/_desktop/opportunities?day=YYYY-MM-DD`. The UI polls every five seconds. No order controls, promotion, token access or changes to the desk's risk policy. Pausing the desk does not disable passive recording. A monitor failure is isolated and reported as ERROR. If STALE persists, check Setup, stream freshness and local disk access.

## Validation

From backend run `python -m pytest tests/test_opportunities.py -q` in isolated mock mode. From frontend run `node test-research.mjs` and `npm run build`. Use the desktop build in the [deployment guide](DEPLOYMENT_GUIDE.md).
