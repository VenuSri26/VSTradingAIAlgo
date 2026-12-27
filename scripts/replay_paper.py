"""Private desktop worker. Run from a new empty directory for each account."""
import os
from pathlib import Path
import sys

if __name__ == "__main__":
    capital = sys.argv[1]
    if capital not in ("10000", "100000") or any(Path.cwd().iterdir()):
        raise SystemExit("Require fresh isolated account directory and supported capital")
    for key in list(os.environ):
        if key.upper() not in "SYSTEMROOT WINDIR PATH TEMP TMP COMSPEC PATHEXT".split():
            del os.environ[key]
    Path("data").mkdir()
    os.environ.update(TRADING_MODE="mock", LIVE_ORDERS_ENABLED="false",
                      BACKEND_ENV_PATH=str(Path.cwd() / "disabled.env"),
                      SQLITE_DB_PATH=str(Path.cwd() / "data/paper.db"),
                      PAPER_CAPITAL=capital, PAPER_AUTO_TRADER_ENABLED="true",
                      PAPER_AUTO_MONITOR_ENABLED="true", TRADING_REPORT_SCHEDULER_ENABLED="true",
                      NOTIFICATION_DISPATCH_ENABLED="false", PAPER_REQUIRE_FULL_PIPELINE="true")
    backend = Path(__file__).resolve().parents[1] / "backend"
    archive = backend / "data/weekly-hf"
    sys.path.insert(0, str(backend))
    sys.path.append(str(archive / ".lib"))
    from app.historical_paper import run
    run(archive)
