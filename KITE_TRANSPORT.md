# Kite transport and CI verification

## Desktop dependency change

The original V7.9 release used the Zerodha SDK with a forced Autobahn 19.11.2
dependency. That release remains subject to its original WebSocket restriction.
The current desktop uses Kite Connect v3 directly. It no longer imports or
requires the SDK, Autobahn or Twisted. The independent server ticker flag
stays off. Live orders remain disabled.

- [Login and token exchange](https://kite.trade/docs/connect/v3/user/) use the existing browser callback and DPAPI vault.
- [Instrument and quote reads](https://kite.trade/docs/connect/v3/market-quotes/) and [historical data](https://kite.trade/docs/connect/v3/historical/) use HTTPX. The only POST is the session exchange. Legacy report reads remain separate from the desktop market adapter.
- [Full-mode streaming](https://kite.trade/docs/connect/v3/websocket/) uses the pinned websockets client. Only 32-byte index and 184-byte tradeable packets with exchange time become quotes. Partial packets, heartbeat bytes and account events cannot create fills. On disconnect the desktop clears cached ticks, backs off and resubscribes. Never log the handshake URL.

Use Python 3.11 and a clean virtual environment. Installing over an old environment
can leave unused packages behind. Stop the desktop before migrating. Keep your
private Local folder and SQLite backups separate. From the repository root,
with the desktop environment path unused, run in PowerShell

```powershell
py -3.11 -m venv .desktop/venv
& .desktop/venv/Scripts/python.exe -m pip install --upgrade pip setuptools
& .desktop/venv/Scripts/python.exe -m pip install -r backend/requirements.lock
& .desktop/venv/Scripts/python.exe -m pip check
& .desktop/venv/Scripts/python.exe -c "from importlib.util import find_spec; assert not any(map(find_spec, ('kiteconnect','autobahn')))"
npm --prefix frontend ci --ignore-scripts
& .\scripts\build_local_ui.ps1
```

The manifests pin direct dependencies. Transitive resolution can change.
Use the [desktop guide](LOCAL_WINDOWS.md) for startup. A valid session and
market-hours observations are required for live freshness. If the feed fails,
pause paper entries and investigate in mock mode. Do not reactivate an older
SDK-based stream as a fallback.

## CI

Seven workflows run on pushes, pull requests and manual dispatch. They use
read-only job tokens, pinned actions, mock data and isolated test storage.
They neither deploy nor configure GitHub review rules. No broker secrets are
required. The backend suite includes Windows coverage. Separate jobs exercise
the desktop build, deterministic replay, trading safety and API contracts.
The dependency job checks both npm lockfiles and audits Python dependencies.
The secret scan verifies the Gitleaks executable digest and scans the checked-out
tree with redaction. It does not audit past history.

Use the commands in [.github/workflows](.github/workflows) to reproduce
individual checks. For the transport use
`python -m pytest -q tests/test_kite_transport.py tests/test_shared_market.py`
inside backend. Check the dashboard and actual exchange timestamps separately.
Always distinguish synthetic replay, closed-market snapshots and fresh ticks.
