from __future__ import annotations

import math
from datetime import date

import numpy as np
from scipy.stats import norm

from .backtesting import forecast_returns, walk_forward_backtest
from .models import RiskAnalysisRequest


def _finite(value: float) -> float:
    result = float(value)
    if not math.isfinite(result):
        raise ValueError("A non-finite statistical result was produced.")
    return result


def _risk_tail(returns: np.ndarray, confidence: float, latest_value: float) -> dict:
    alpha = 1.0 - confidence
    quantile = float(np.quantile(returns, alpha, method="linear"))
    tail = returns[returns <= quantile]
    historical_var = -quantile
    historical_cvar = -float(np.mean(tail)) if tail.size else -quantile
    mean = float(np.mean(returns))
    sigma = float(np.std(returns, ddof=1))
    z = float(norm.ppf(alpha))
    parametric_var = -(mean + sigma * z)
    parametric_cvar = -(mean - sigma * float(norm.pdf(z)) / alpha) if sigma > 0 else -mean
    return {
        "confidence_level": confidence,
        "historical": {
            "var_per_period": _finite(historical_var),
            "cvar_per_period": _finite(historical_cvar),
            "var_amount": _finite(historical_var * latest_value),
            "cvar_amount": _finite(historical_cvar * latest_value),
            "tail_observations": int(tail.size),
            "amount_basis": "LATEST_SERIES_VALUE_UNITS",
        },
        "parametric_normal": {
            "var_per_period": _finite(parametric_var),
            "cvar_per_period": _finite(parametric_cvar),
            "var_amount": _finite(parametric_var * latest_value),
            "cvar_amount": _finite(parametric_cvar * latest_value),
            "distribution_assumption": "NORMAL",
            "amount_basis": "LATEST_SERIES_VALUE_UNITS",
        },
    }


def _drawdown(values: np.ndarray, dates: list[date]) -> dict:
    running_peak = np.maximum.accumulate(values)
    drawdowns = values / running_peak - 1.0
    trough_index = int(np.argmin(drawdowns))
    if float(drawdowns[trough_index]) >= -1e-12:
        return {
            "status": "NO_DRAWDOWN",
            "maximum_drawdown": 0.0,
            "peak_date": None,
            "trough_date": None,
            "recovery_date": None,
            "recovered": True,
            "peak_value": float(np.max(values)),
            "trough_value": float(np.min(values)),
        }
    peak_index = int(np.argmax(values[:trough_index + 1]))
    recovery_index = None
    peak_value = float(values[peak_index])
    for index in range(trough_index + 1, len(values)):
        if values[index] >= peak_value:
            recovery_index = index
            break
    return {
        "status": "DRAWDOWN_OBSERVED",
        "maximum_drawdown": float(drawdowns[trough_index]),
        "peak_date": dates[peak_index].isoformat(),
        "trough_date": dates[trough_index].isoformat(),
        "recovery_date": dates[recovery_index].isoformat() if recovery_index is not None else None,
        "recovered": recovery_index is not None,
        "peak_value": float(values[peak_index]),
        "trough_value": float(values[trough_index]),
    }


def _var_backtest(returns: np.ndarray, lookback: int, confidence: float = 0.95) -> dict:
    if returns.size <= lookback + 8:
        return {
            "status": "not_computable",
            "reason": f"At least {lookback + 9} return observations are required for a {lookback}-period rolling VaR test.",
        }
    alpha = 1.0 - confidence
    exceptions = 0
    tested = 0
    for index in range(lookback, returns.size):
        threshold = float(np.quantile(returns[index - lookback:index], alpha, method="linear"))
        if float(returns[index]) < threshold:
            exceptions += 1
        tested += 1
    expected = tested * alpha
    return {
        "status": "computed",
        "method": "ROLLING_HISTORICAL_VAR",
        "confidence_level": confidence,
        "lookback_periods": lookback,
        "tested_observations": tested,
        "exception_count": exceptions,
        "exception_rate": exceptions / tested,
        "expected_exceptions": expected,
        "observed_to_expected_ratio": exceptions / expected if expected else None,
        "interpretation": "Descriptive exceedance count; not a formal Kupiec unconditional-coverage test.",
    }


def analyze(request: RiskAnalysisRequest) -> dict:
    observations = request.observations
    values = np.asarray([float(item.value) for item in observations], dtype=np.float64)
    dates = [item.date for item in observations]
    returns = values[1:] / values[:-1] - 1.0
    if returns.size < 30 or not np.isfinite(returns).all():
        raise ValueError("At least 30 finite periodic returns are required.")

    mean_return = float(np.mean(returns))
    period_volatility = float(np.std(returns, ddof=1))
    annualized_volatility = period_volatility * math.sqrt(request.periods_per_year)

    risk_by_confidence = [_risk_tail(returns, confidence, float(values[-1])) for confidence in request.confidence_levels]
    drawdown = _drawdown(values, dates)

    forecast_backtest = walk_forward_backtest(returns, request.backtest_fraction)
    selected_method = forecast_backtest.get("selected_method", "HISTORICAL_MEAN")
    predicted_returns = forecast_returns(returns, request.forecast_horizon, selected_method)

    projected_value = float(values[-1])
    forecast_rows = []
    for step, predicted_return in enumerate(predicted_returns, start=1):
        projected_value *= 1.0 + predicted_return
        forecast_rows.append({
            "step": step,
            "predicted_return": _finite(predicted_return),
            "projected_series_value": _finite(projected_value),
            "date": None,
        })

    warnings = []
    if len(returns) < 250:
        warnings.append("Fewer than 250 return observations: tail-risk estimates may be statistically unstable.")
    if forecast_backtest.get("status") != "computed":
        warnings.append("Forecast backtesting was not computable for the supplied history.")
    if any(item["historical"]["var_per_period"] < 0 for item in risk_by_confidence):
        warnings.append("A negative historical VaR means the estimated lower-tail quantile was still a gain in this sample.")
    if any(item["parametric_normal"]["var_per_period"] < 0 for item in risk_by_confidence):
        warnings.append("A negative parametric VaR means the fitted normal lower-tail quantile was still a gain.")

    return {
        "schema_version": 1,
        "model_version": "risk-1.0.0",
        "status": "completed",
        "series": {
            "series_id": request.series_id,
            "series_name": request.series_name,
            "series_kind": request.series_kind,
            "currency": request.currency,
            "frequency": request.frequency,
            "observations": len(observations),
            "return_observations": int(returns.size),
            "start_date": dates[0].isoformat(),
            "end_date": dates[-1].isoformat(),
            "is_synthetic": request.is_synthetic,
        },
        "risk": {
            "mean_return_per_period": _finite(mean_return),
            "volatility_per_period": _finite(period_volatility),
            "annualized_volatility": _finite(annualized_volatility),
            "annualization_periods": request.periods_per_year,
            "var_cvar": risk_by_confidence,
            "drawdown": drawdown,
            "rolling_historical_var_backtest_95": _var_backtest(returns, request.var_lookback),
        },
        "forecast": {
            "selected_method": selected_method,
            "horizon_periods": request.forecast_horizon,
            "forecast_frequency": request.frequency,
            "backtest": forecast_backtest,
            "observations": forecast_rows,
            "note": "Forecasts are mechanical statistical estimates from supplied history, not guaranteed outcomes or investment recommendations.",
        },
        "calculation_policy": {
            "statistical_numeric_type": "IEEE_754_FLOAT64",
            "return_method": "SIMPLE_PERIOD_RETURN",
            "historical_var_quantile": "NUMPY_LINEAR_QUANTILE",
            "parametric_distribution": "NORMAL",
            "forecast_validation": "EXPANDING_WINDOW_ONE_STEP_AHEAD",
            "data_source": "USER_SUPPLIED_SERIES_ONLY",
            "automatic_market_data": False,
            "database": "NOT_CONNECTED",
            "network": "NOT_USED",
            "portfolio_aggregation": "SINGLE_SERIES_ONLY",
        },
        "provenance": {
            "input_sha256": None,
            "prepared_by": "FinSight AI local risk engine",
        },
        "warnings": warnings,
    }
