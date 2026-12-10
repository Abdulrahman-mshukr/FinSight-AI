from __future__ import annotations

import math
from typing import Callable

import numpy as np


def _fit_ar(history: np.ndarray, lags: int = 5) -> np.ndarray:
    if history.size <= lags:
        return np.array([float(np.mean(history))], dtype=float)
    rows = []
    targets = []
    for index in range(lags, history.size):
        rows.append([1.0, *history[index - lags:index][::-1]])
        targets.append(history[index])
    design = np.asarray(rows, dtype=float)
    target = np.asarray(targets, dtype=float)
    coefficients, *_ = np.linalg.lstsq(design, target, rcond=None)
    return coefficients


def predict_one(method: str, history: np.ndarray, lags: int = 5) -> float:
    if history.size == 0:
        return 0.0
    if method == "ZERO_RETURN":
        return 0.0
    if method == "HISTORICAL_MEAN":
        return float(np.mean(history))
    if method == "LINEAR_AR":
        coefficients = _fit_ar(history, lags)
        if coefficients.size == 1:
            return float(coefficients[0])
        feature = np.asarray([1.0, *history[-lags:][::-1]], dtype=float)
        return max(-0.999999, float(feature @ coefficients))
    raise ValueError(f"Unsupported forecast method: {method}")


def walk_forward_backtest(
    returns: np.ndarray,
    backtest_fraction: float,
    lags: int = 5,
) -> dict:
    values = np.asarray(returns, dtype=float)
    count = int(values.size)
    start = max(25, int(math.floor(count * (1.0 - backtest_fraction))))
    if count - start < 8:
        start = max(10, count - 8)
    if start >= count or start < 10:
        return {"status": "not_computable", "reason": "Insufficient observations for chronological walk-forward testing.", "models": []}

    results = []
    methods = ("ZERO_RETURN", "HISTORICAL_MEAN", "LINEAR_AR")

    for method in methods:
        preds = []
        truth = []
        for index in range(start, count):
            history = values[:index]
            preds.append(predict_one(method, history, lags=lags))
            truth.append(float(values[index]))
        errors = np.asarray(truth, dtype=float) - np.asarray(preds, dtype=float)
        mae = float(np.mean(np.abs(errors)))
        rmse = float(np.sqrt(np.mean(np.square(errors))))
        direction = float(np.mean((np.asarray(truth) >= 0) == (np.asarray(preds) >= 0)))
        results.append({
            "method": method,
            "observations": len(truth),
            "mae": mae,
            "rmse": rmse,
            "directional_accuracy": direction,
        })

    winner = min(results, key=lambda row: (row["mae"], row["rmse"], row["method"]))
    return {
        "status": "computed",
        "methodology": "EXPANDING_WINDOW_ONE_STEP_AHEAD",
        "training_observations_first_fold": start,
        "test_observations": count - start,
        "selected_method": winner["method"],
        "selection_rule": "Lowest walk-forward MAE; RMSE and method name break ties.",
        "models": results,
    }


def forecast_returns(
    returns: np.ndarray,
    horizon: int,
    method: str,
    lags: int = 5,
) -> list[float]:
    history = list(float(item) for item in np.asarray(returns, dtype=float))
    forecasts: list[float] = []
    for _ in range(horizon):
        next_value = predict_one(method, np.asarray(history, dtype=float), lags=lags)
        # A one-period simple return cannot be below -100%; preserve a positive projected level.
        next_value = max(-0.999999, float(next_value))
        forecasts.append(float(next_value))
        history.append(float(next_value))
    return forecasts
