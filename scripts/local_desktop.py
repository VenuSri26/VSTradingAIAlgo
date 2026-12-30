"""Local-only Windows entrypoint. Local Kite sign-in with market data only. No broker orders."""
import asyncio
import ctypes
import json
import os
from pathlib import Path
import secrets
import socket
import sqlite3
import sys
import time
import traceback
import http.client
from datetime import datetime, timezone
from contextlib import closing

ROOT = Path(__file__).resolve().parents[1]
HOME = Path(os.environ['LOCALAPPDATA']) / 'VSTradingAI' / 'Local'
UI = ROOT / '.desktop' / 'ui'
DB = HOME / 'data' / 'vstradingai.db'
STOP = HOME / 'stop.request'
HOST, PORT = '127.0.0.1', 8014
URL = f'http://{HOST}:{PORT}'
STATUS = '/_desktop/status'


def backup(db):
    """Online snapshot includes WAL transactions. Publish only verified copies."""
    folder = db.parent.parent / 'backups'
    folder.mkdir(parents=True, exist_ok=True)
    name = datetime.now(timezone.utc).strftime('journal-%Y%m%dT%H%M%S-%fZ.sqlite3')
    final = folder / name
    tmp = final.with_suffix('.partial')
    try:
        with closing(sqlite3.connect(db.as_uri() + '?mode=ro', uri=True)) as src, \
                closing(sqlite3.connect(tmp)) as dst:
            src.backup(dst, pages=256)
            if dst.execute('PRAGMA integrity_check').fetchall() != [('ok',)]:
                raise RuntimeError('SQLite backup verification failed')
            dst.execute('PRAGMA journal_mode=DELETE')
        tmp.replace(final)
    finally:
        tmp.unlink(missing_ok=True)
    for old in sorted(folder.glob('journal-????????T??????-??????Z.sqlite3'))[:-30]:
        old.unlink()
    return name


def configure():
    keep = 'SYSTEMROOT WINDIR PATH TEMP TMP LOCALAPPDATA USERPROFILE COMSPEC PATHEXT APPDATA'.split()
    for key in list(os.environ):
        if key.upper() not in keep:
            del os.environ[key]
    for key in ('LIVE_ORDERS_ENABLED PAPER_AUTO_TRADER_ENABLED PAPER_AUTO_MONITOR_ENABLED '
                'NOTIFICATION_DISPATCH_ENABLED NOTIFICATION_WHATSAPP_ENABLED DAILY_DIGEST_ENABLED '
                'TRADING_REPORT_SCHEDULER_ENABLED MARKET_DATA_SUPERVISOR_ENABLED '
                'LIVE_SESSION_AUTO_RECORD_ENABLED LIVE_SESSION_CERT_EOD_ENABLED '
                'KITE_WEBSOCKET_REQUESTED UPSTOX_MARKET_DATA_ENABLED').split():
        os.environ[key] = 'false'
    os.environ.update(LOG_LEVEL='WARNING', TRADING_MODE='mock', PAPER_REQUIRE_FULL_PIPELINE='true',
                      SQLITE_DB_PATH=str(DB), CORS_ORIGINS=URL,
                      BACKEND_ENV_PATH=str(HOME / 'disabled.env'))
    os.chdir(HOME)
    sys.path.insert(0, str(ROOT / 'backend'))


def check():
    try:
        with closing(http.client.HTTPConnection(HOST, PORT, timeout=4)) as client:
            client.request('GET', STATUS)
            response = client.getresponse()
            if response.status == 200:
                data = json.loads(response.read(4096))
                if data.get('desktop') == 'VSTradingAI' and data.get('safe') is True:
                    return data
    except (OSError, ValueError, http.client.HTTPException):
        pass
    return None


def open_ui():
    if '--no-browser' not in sys.argv:
        os.startfile(URL + '/')


async def serve(sock):
    configure()
    from app.config import settings, validate
    from app.data_sources.shared_market import SharedMarket
    from app.desktop_login import DesktopLogin, Vault, install
    vault = Vault(HOME)
    login = DesktopLogin(vault)
    feed = SharedMarket(HOME, settings.max_data_age_sec, loader=vault.session,
                        session_file=vault.path.name)
    from app.desktop_analysis import phase, watch
    feed.schedule = phase
    settings.trading_mode = 'live'  # data only
    settings.desktop_market_source = feed
    settings.admin_token = secrets.token_urlsafe(32)
    settings.market_data_supervisor_enabled = True
    settings.market_data_state_path = './data/desktop_zerodha.json'
    if validate() or settings.live_orders_enabled or settings.desktop_market_source is not feed:
        raise RuntimeError('Unsafe or invalid local configuration')
    from app import store
    import uvicorn
    from fastapi.responses import JSONResponse, FileResponse
    from fastapi.staticfiles import StaticFiles
    from app.main import app
    install(app, login)
    if not (UI / 'index.html').is_file() or not (UI / 'assets').is_dir():
        raise RuntimeError('Dashboard build missing')
    sql = ROOT / 'backend' / 'migrations'
    expected = {p.stem for p in sql.glob('*.sql')}
    if not all(any(n.startswith(f'{i:03}_') for n in expected) for i in range(1, 11)):
        raise RuntimeError('Database migrations missing')
    DB.parent.mkdir(exist_ok=True)
    existing = DB.exists() and DB.stat().st_size
    if existing:
        backup(DB)
    elif any((HOME / 'backups').glob('journal-*.sqlite3')):
        raise RuntimeError('Missing or empty journal. Restore a verified backup before restarting.')
    with store._conn() as conn:
        if not expected.issubset({r[0] for r in conn.execute('SELECT version FROM schema_migrations')}):
            raise RuntimeError('Database migration failed')
        conn.execute('SELECT 1 FROM backtest_journal LIMIT 1')
    from app.desktop_stream import Runtime
    paper = Runtime(HOME, DB, feed, vault)
    feed.schedule = paper.window
    state = dict(desktop='VSTradingAI', safe=True, backup=backup(DB), backup_error=False)
    STOP.unlink(missing_ok=True)

    from app.data_sources.base import DataUnavailable

    @app.exception_handler(DataUnavailable)
    async def unavailable(request, exc):
        return JSONResponse({'detail': feed.status()['reason'] or 'Market data unavailable'}, status_code=503)

    @app.middleware('http')
    async def desktop_guard(request, call_next):
        if request.headers.get('host') != f'{HOST}:{PORT}' or request.headers.get('origin', URL) != URL:
            return JSONResponse({'detail': 'Local access only'}, status_code=403)
        if request.url.path.startswith(('/api/setup/zerodha/', '/api/execution/orders')):
            return JSONResponse({'detail': 'Desktop market data only'}, status_code=403)
        if request.method not in ('GET', 'HEAD') and not (
                request.method == 'POST' and request.url.path in ('/api/strategy-lab/validate', '/_desktop/kite/start', '/_desktop/history/run', '/_desktop/paper/control')):
            return JSONResponse({'detail': 'Desktop research mode'}, status_code=403)
        response = await call_next(request)
        # Chrome sends Origin: null on navigation POSTs from no-referrer documents.
        # Keep exact Origin checks for sign-in and suppress referrers to all other origins.
        if response.headers.get('content-type','').startswith('text/html'):
            response.headers['Referrer-Policy'] = 'same-origin'
        return response

    @app.get(STATUS, include_in_schema=False)
    def desktop_status():
        return {**state, 'market': feed.status(), 'login': login.status(), 'orders_enabled': False}

    from fastapi import Request
    from fastapi.responses import FileResponse
    import subprocess
    import tempfile

    history = HOME / 'historical'
    latest = history / 'latest.json'
    replay = dict(running=False, error=None, capital=None)

    def simulate():
        history.mkdir(exist_ok=True)
        root = Path(tempfile.mkdtemp(dir=history, prefix='run-'))
        results = {}
        for capital in ('10000', '100000'):
            replay['capital'] = capital
            directory = root / capital
            directory.mkdir()
            with (root / 'worker.log').open('ab') as log:
                subprocess.run([sys.executable, '-I', '-B', str(ROOT / 'scripts/replay_paper.py'), capital],
                               cwd=directory, check=True, timeout=600, stdout=log, stderr=log,
                               stdin=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW)
            results[capital] = json.loads((directory / 'result.json').read_text(encoding='utf-8'))
        tmp = root / 'summary.tmp'
        tmp.write_text(json.dumps(dict(run=root.name, accounts=results,
                                       completed=datetime.now(timezone.utc).isoformat())), encoding='utf-8')
        tmp.replace(latest)

    async def run_accounts():
        try:
            await asyncio.to_thread(simulate)
        except Exception:
            traceback.print_exc()
            replay['error'] = 'Replay failed. See the latest historical run’s worker.log. Previous results retained.'
        finally:
            replay.update(running=False, capital=None)

    from app.daily_learning import Learning
    learners = {name: Learning(ledger) for name, ledger in
                (("active", paper.desk), ("shadow", paper.shadow)) if ledger is not None}
    learning = {}

    async def review_journals():
        while True:
            for name, learner in learners.items():
                try:
                    learning[name] = await asyncio.to_thread(learner.refresh)
                except Exception as exc:
                    # A locked CSV or reporting failure must never stop exit monitoring.
                    learning[name] = {"error": type(exc).__name__}
            await asyncio.sleep(30)

    @app.get("/_desktop/opportunities", include_in_schema=False)
    def observations(day: str = ""):
        from app.market_time import IST
        headers={"Cache-Control":"no-store"}
        if paper.monitor is None:
            return JSONResponse({"state":"STARTING"}, status_code=503, headers=headers)
        report=paper.monitor.report(datetime.now(IST),day)
        if paper.monitor_error:
            report["health"]=dict(state="ERROR")
        with paper.desk.lock:
            for row in report["rows"]:
                if row["strategy"]=="weekly-v1":
                    trade=paper.desk.rows.get(row["bar"]+"-"+row["name"])
                    if trade:
                        row["paper"]=dict(status=trade["status"],symbol=trade.get("symbol"),
                                          block=trade.get("block"))
        return JSONResponse(report,headers=headers)

    @app.get("/_desktop/quant", include_in_schema=False)
    def quant_report():
        report = ROOT / "backend" / "data" / "weekly-hf" / "quant-report.json"
        if not report.is_file() or report.is_symlink():
            return JSONResponse({"detail": "No offline study available"}, status_code=404)
        return FileResponse(report, media_type="application/json", headers={"Cache-Control":"no-store"})

    @app.get("/_desktop/learning", include_in_schema=False)
    def learning_history():
        books = {}
        for name, learner in learners.items():
            info = learning.get(name, {})
            if info.get("checked"):
                books[name] = dict(checked=info["checked"], minimum=learner.minimum,
                                   sessions=learner.archive)
        with paper.desk.lock:
            proposal = paper.desk.state.get("proposal")
            version = paper.desk.state["version"]
        return JSONResponse(dict(books=books, proposal=proposal, version=version,
                                 risk_pct=paper.c["risk_pct"]), headers={"Cache-Control":"no-store"})

    @app.get("/_desktop/paper/learning/{book}/{day}", include_in_schema=False)
    def learning_download(book: str, day: str):
        if book not in learners or day not in learning.get(book, {}).get("days", []):
            return JSONResponse({}, status_code=404)
        path = learners[book].folder / (day+".csv")
        if not path.is_file():
            return JSONResponse({}, status_code=404)
        return FileResponse(path, filename=f"{book}-learning-{day}.csv",
                            headers={"Cache-Control": "no-store"})

    @app.get("/_desktop/paper", include_in_schema=False)
    def paper_status():
        market = feed.status()
        connection = {k: market.get(k) for k in ("connected", "fresh", "reason")}
        return JSONResponse(dict(paper.status(), learning=learning, connection=connection), headers={"Cache-Control":"no-store"})

    @app.get("/_desktop/paper/export/{day}", include_in_schema=False)
    def export_paper(day: str, shadow: bool = False):
        try:
            name = datetime.strptime(day,"%Y-%m-%d").date().isoformat()+".csv"
        except ValueError:
            return JSONResponse({},status_code=404)
        ledger = paper.shadow if shadow else paper.desk
        if ledger is None:
            return JSONResponse({}, status_code=404)
        path = ledger.folder / name
        if not path.is_file():
            return JSONResponse({},status_code=404)
        return FileResponse(path,filename=("shadow-v2-" if shadow else "simulated-")+name)

    @app.post("/_desktop/paper/control", include_in_schema=False)
    async def control_paper(request: Request):
        if request.headers.get("origin")!=URL or request.headers.get("x-paper-mode")!="simulation":
            return JSONResponse({},status_code=403)
        try:
            body=await request.json()
            await asyncio.to_thread(paper.desk.control,body["action"],body.get("version"))
            return {"orders":False}
        except (KeyError,ValueError,TypeError,AttributeError):
            return JSONResponse({"detail":"Control unavailable"},status_code=409)

    @app.post('/_desktop/history/run', include_in_schema=False)
    async def start_history(request: Request):
        if request.headers.get('origin') != URL or request.headers.get('x-paper-mode') != 'historical':
            return JSONResponse({'detail': 'Local historical run only'}, status_code=403)
        if replay['running']:
            return JSONResponse({'detail': 'Replay in progress'}, status_code=409)
        replay.update(running=True, error=None)
        app.state.historical_worker = asyncio.create_task(run_accounts())
        return JSONResponse({'running': True}, status_code=202)

    @app.get('/_desktop/history', include_in_schema=False)
    def historical_status():
        result = json.loads(latest.read_text(encoding='utf-8')) if latest.exists() else None
        return JSONResponse(dict(**replay, result=result), headers={'Cache-Control': 'no-store'})

    @app.get('/_desktop/history/{run}/{capital}/{kind}', include_in_schema=False)
    def historical_download(run: str, capital: str, kind: str):
        files = {'journal': 'journal.csv', 'reports': 'data/reports.jsonl'}
        if (capital not in ('10000', '100000') or kind not in files or not latest.exists()
                or run != json.loads(latest.read_text(encoding='utf-8'))['run']):
            return JSONResponse({'detail': 'Refresh replay results'}, status_code=404)
        path = history / run / capital / files[kind]
        return FileResponse(path, filename=f'historical-{capital}-{path.name}')

    analysis = {"latest": {"phase": phase(datetime.now(timezone.utc)), "orders": False}}
    study = history / "selection.json"

    @app.get("/_desktop/analysis", include_in_schema=False)
    def analysis_status():
        summary = json.loads(study.read_text(encoding="utf-8"))["summary"] if study.exists() else []
        return JSONResponse(dict(**analysis, summary=summary), headers={"Cache-Control": "no-store"})

    @app.get("/_desktop/selection.json", include_in_schema=False)
    def study_export():
        if not study.exists():
            return JSONResponse({"detail": "No study yet"}, status_code=404)
        return FileResponse(study, filename="nifty-selection.json")

    app.mount('/assets', StaticFiles(directory=UI / 'assets'))
    @app.get('/{page:path}', include_in_schema=False)
    def dashboard(page: str):
        if '/' in page.strip('/') or page.startswith('api') or '.' in page:
            return JSONResponse({'detail': 'Unknown path'}, status_code=404)
        return FileResponse(UI / 'index.html', headers={'Cache-Control': 'no-store'})

    server = uvicorn.Server(uvicorn.Config(app, host=HOST, port=PORT, log_config=None,
                                          access_log=False, proxy_headers=False, ws='none'))
    task = asyncio.create_task(server.serve(sockets=[sock]))
    while not server.started and not task.done():
        await asyncio.sleep(.1)
    if task.done():
        await task
        raise RuntimeError('Server startup failed')
    for _ in range(6):
        if await asyncio.to_thread(check):
            break
        await asyncio.sleep(.5)
    else:
        server.should_exit = True
        await task
        raise RuntimeError('Local health check failed')
    learning_worker = asyncio.create_task(review_journals())
    paper_worker = asyncio.create_task(paper.run())
    observer = asyncio.create_task(watch(feed, HOME / "analysis", analysis))
    open_ui()
    due = time.time() + 86400
    while not task.done() and not STOP.exists():
        await asyncio.sleep(1)
        if time.time() >= due:
            try:
                state.update(backup=await asyncio.to_thread(backup, DB), backup_error=False)
                due = time.time() + 86400
            except Exception:
                traceback.print_exc()
                state.update(backup_error=True)
                due = time.time() + 600
    learning_worker.cancel()
    await asyncio.gather(learning_worker, return_exceptions=True)
    paper_worker.cancel()
    await asyncio.gather(paper_worker,return_exceptions=True)
    observer.cancel()
    await asyncio.gather(observer, return_exceptions=True)
    server.should_exit = True
    await task
    backup(DB)
    STOP.unlink(missing_ok=True)


def main():
    if '--scheduled' in sys.argv:
        sys.path.insert(0, str(ROOT / 'backend'))
        from app.paper_rules import phase, policy, IST
        path = HOME / "paper.json"
        config = policy(**json.loads(path.read_text(encoding="utf-8-sig"))) if path.exists() else policy()
        now = datetime.now(IST)
        if phase(config, now)=="OFF":
            return
    if '--stop' in sys.argv:
        if check():
            STOP.touch()
        return
    with socket.socket() as sock:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        try:
            sock.bind((HOST, PORT))
        except OSError:
            for _ in range(40):
                if check() and not STOP.exists():
                    open_ui()
                    return
                time.sleep(.25)
            raise RuntimeError('Port 8014 unavailable. Other programs were left alone.')
        asyncio.run(serve(sock))


if __name__ == '__main__':
    HOME.mkdir(parents=True, exist_ok=True)
    sys.stdout = sys.stderr = (HOME / 'launcher.log').open('a', encoding='utf-8', buffering=1)
    try:
        main()
    except BaseException:
        traceback.print_exc()
        if '--no-browser' not in sys.argv:
            ctypes.windll.user32.MessageBoxW(0, f'Check {HOME / "launcher.log"}', 'VSTradingAI startup or backup error', 16)
        sys.exit(1)
