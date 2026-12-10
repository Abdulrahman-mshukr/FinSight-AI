from copy import deepcopy

import numpy as np

from finsight.risk.engine import _drawdown, _risk_tail, _var_backtest, analyze
from finsight.risk.models import RiskAnalysisRequest


def test_analyze_returns_complete_risk_report(valid_request):
    result = analyze(valid_request)
    assert result["status"] == "completed"
    assert "var_cvar" in result["risk"]
    assert "annualized_volatility" in result["risk"]
    assert "drawdown" in result["risk"]


def test_var_and_cvar_are_computed_for_each_confidence(valid_request):
    result = analyze(valid_request)
    assert [x["confidence_level"] for x in result["risk"]["var_cvar"]] == [0.95, 0.99]
    for item in result["risk"]["var_cvar"]:
        assert item["historical"]["tail_observations"] >= 1
        assert "cvar_per_period" in item["parametric_normal"]


def test_annualized_volatility_uses_daily_factor(valid_payload):
    result = analyze(RiskAnalysisRequest.from_dict(valid_payload))
    expected = result["risk"]["volatility_per_period"] * np.sqrt(252)
    assert np.isclose(result["risk"]["annualized_volatility"], expected)


def test_weekly_annualization_uses_52_periods(valid_payload):
    data = deepcopy(valid_payload)
    data["frequency"] = "WEEKLY"
    result = analyze(RiskAnalysisRequest.from_dict(data))
    expected = result["risk"]["volatility_per_period"] * np.sqrt(52)
    assert np.isclose(result["risk"]["annualized_volatility"], expected)


def test_drawdown_detects_peak_and_trough():
    from datetime import date, timedelta
    values = np.array([100.0, 110.0, 99.0, 88.0, 105.0, 112.0])
    dates = [date(2026, 1, 1) + timedelta(days=i) for i in range(len(values))]
    result = _drawdown(values, dates)
    assert np.isclose(result["maximum_drawdown"], -0.20)
    assert result["peak_date"] == "2026-01-02"
    assert result["trough_date"] == "2026-01-04"
    assert result["recovered"] is True


def test_drawdown_reports_unrecovered_peak():
    from datetime import date, timedelta
    values = np.array([100.0, 120.0, 90.0, 95.0])
    dates = [date(2026, 1, 1) + timedelta(days=i) for i in range(len(values))]
    result = _drawdown(values, dates)
    assert result["recovered"] is False
    assert result["recovery_date"] is None


def test_tail_risk_increases_at_higher_confidence():
    returns = np.linspace(-0.1, 0.08, 100)
    low = _risk_tail(returns, 0.95, 100.0)
    high = _risk_tail(returns, 0.99, 100.0)
    assert high["historical"]["var_per_period"] > low["historical"]["var_per_period"]


def test_var_backtest_returns_not_computable_for_short_lookback():
    result = _var_backtest(np.linspace(-0.01, 0.01, 40), 60)
    assert result["status"] == "not_computable"


def test_var_backtest_computes_when_history_is_sufficient():
    result = _var_backtest(np.sin(np.arange(100)) * 0.01, 40)
    assert result["status"] == "computed"
    assert result["tested_observations"] == 60


def test_report_declares_synthetic_provenance(valid_request):
    result = analyze(valid_request)
    assert result["series"]["is_synthetic"] is True


def test_report_declares_no_external_data_or_database(valid_request):
    result = analyze(valid_request)
    assert result["calculation_policy"]["automatic_market_data"] is False
    assert result["calculation_policy"]["database"] == "NOT_CONNECTED"
    assert result["calculation_policy"]["network"] == "NOT_USED"


def test_report_exposes_single_series_scope(valid_request):
    result = analyze(valid_request)
    assert result["calculation_policy"]["portfolio_aggregation"] == "SINGLE_SERIES_ONLY"


def test_monotonic_series_reports_no_drawdown():
    from datetime import date, timedelta
    values = np.array([100.0, 101.0, 102.0, 103.0])
    dates = [date(2026, 1, 1) + timedelta(days=i) for i in range(len(values))]
    result = _drawdown(values, dates)
    assert result["status"] == "NO_DRAWDOWN"
    assert result["maximum_drawdown"] == 0.0
    assert result["peak_date"] is None
    assert result["trough_date"] is None


def test_risk_amounts_are_scaled_from_latest_series_value(valid_request):
    result = analyze(valid_request)
    last_value = float(valid_request.observations[-1].value)
    row = result["risk"]["var_cvar"][0]["historical"]
    assert np.isclose(row["var_amount"], row["var_per_period"] * last_value)
    assert row["amount_basis"] == "LATEST_SERIES_VALUE_UNITS"
