"""Run with the desktop Python environment, independently of any Kite session."""
from pathlib import Path
import os
import sys

if __name__ == "__main__":
    backend = Path(__file__).resolve().parents[1] / "backend"
    archive = backend / "data/weekly-hf"
    sys.path.insert(0, str(backend))
    sys.path.append(str(archive / ".lib"))
    from app.strategy_study import study
    output = Path(os.environ["LOCALAPPDATA"]) / "VSTradingAI/Local/historical/selection.json"
    output.parent.mkdir(exist_ok=True, parents=True)
    temp = output.with_suffix(".tmp")
    study(archive, temp)
    temp.replace(output)
