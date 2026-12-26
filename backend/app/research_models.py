"""Expanding-window diagnostics for the opening-range signal, never an entry gate."""
import numpy as np
from scipy.optimize import minimize
from scipy.special import expit

from app.option_opening_range import _frame, _index_trade


def examples(dataset):
    for record in dataset["sessions"]:
        index = _frame(record["index"])
        trade, signal = _index_trade(index)
        if not trade:
            continue
        # Each feature uses only bars before the first possible execution.
        prefix = index.loc[index.index < trade.entry_time]
        opening = prefix.iloc[:5]
        width = float(opening.high.max() - opening.low.min())
        if width <= 0:
            continue
        direction = 1 if trade.side == "LONG" else -1
        edge = opening.high.max() if direction == 1 else opening.low.min()
        features = [
            direction, width / opening.open.iloc[0],
            direction * (opening.close.iloc[-1] - opening.open.iloc[0]) / width,
            direction * (signal["reference_price"] - edge) / width,
            len(prefix) / 125,
        ]
        yield record["session_date"], features, int(trade.reason == "TARGET")


def benchmark(datasets):
    rows = sorted(row for dataset in datasets for row in examples(dataset))
    if len({row[0] for row in rows}) != len(rows):
        raise ValueError("Duplicate model session")
    x = np.asarray([row[1] for row in rows])
    y = np.asarray([row[2] for row in rows])
    predictions = []
    # Hold back one full session between expanding train and one-day test.
    for i in range(21, len(rows)):
        train, labels = x[:i-1], y[:i-1]
        if len(np.unique(labels)) < 2:
            continue
        center, scale = train.mean(axis=0), train.std(axis=0)
        scaled = (x[:i+1] - center) / np.where(scale > 1e-9, scale, 1)
        design = np.column_stack([np.ones(i+1), scaled])

        def objective(beta):
            score = design[:i-1] @ beta
            return np.sum(np.logaddexp(0, score) - labels * score) + 0.5 * np.sum(beta[1:]**2)

        fit = minimize(objective, np.zeros(design.shape[1]), method="L-BFGS-B")
        if not fit.success:
            raise ValueError("Logistic fit failed")
        predictions.append({"date": rows[i][0], "train_end": rows[i-2][0], "target": int(y[i]),
                            "side": "CE" if x[i, 0] > 0 else "PE",
                            "logistic": float(expit(design[i] @ fit.x)), "prior": float(labels.mean())})
    scores = {}
    for name in ("prior", "logistic"):
        errors = [(r[name] - r["target"])**2 for r in predictions]
        scores[name] = round(float(np.mean(errors)), 5) if errors else None
    return {"label": "Index 2R target before stop or time exit", "eligible": len(rows),
            "walk_forward_n": len(predictions), "brier": scores, "calibrated": False,
            "predictions": predictions}
