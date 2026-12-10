import numpy as np

from finsight.risk.backtesting import forecast_returns, predict_one, walk_forward_backtest
from finsight.risk.engine import analyze


def test_walk_forward_backtest_uses_chronological_expanding_window(valid_request):
    result = walk_forward_backtest(
        np.asarray([float(o.value) for o in valid_request.observations])[1:] /
        np.asarray([float(o.value) for o in valid_request.observations])[:-1] - 1,
        0.25,
    )
    assert result["status"] == "computed"
    assert result["methodology"] == "EXPANDING_WINDOW_ONE_STEP_AHEAD"
    assert result["test_observations"] >= 8


def test_zero_return_method_predicts_zero():
    assert predict_one("ZERO_RETURN", np.array([0.1, -0.1])) == 0.0


def test_historical_mean_method_predicts_mean():
    values = np.array([0.01, 0.03, -0.02])
    assert np.isclose(predict_one("HISTORICAL_MEAN", values), np.mean(values))


def test_linear_ar_method_returns_finite_prediction():
    values = np.sin(np.arange(50)) * 0.01
    result = predict_one("LINEAR_AR", values)
    assert np.isfinite(result)


def test_forecast_returns_respects_horizon():
    values = np.sin(np.arange(40)) * 0.01
    result = forecast_returns(values, 7, "HISTORICAL_MEAN")
    assert len(result) == 7


def test_zero_return_forecast_is_flat():
    values = np.array([0.01, -0.01, 0.02])
    result = forecast_returns(values, 4, "ZERO_RETURN")
    assert result == [0.0, 0.0, 0.0, 0.0]


def test_analysis_selects_a_supported_model(valid_request):
    result = analyze(valid_request)
    assert result["forecast"]["selected_method"] in {
        "ZERO_RETURN", "HISTORICAL_MEAN", "LINEAR_AR"
    }


def test_analysis_produces_requested_forecast_horizon(valid_request):
    result = analyze(valid_request)
    assert len(result["forecast"]["observations"]) == valid_request.forecast_horizon


def test_forecast_contains_error_metrics_for_each_model(valid_request):
    result = analyze(valid_request)
    models = result["forecast"]["backtest"]["models"]
    assert {item["method"] for item in models} == {
        "ZERO_RETURN", "HISTORICAL_MEAN", "LINEAR_AR"
    }
    assert all(item["mae"] >= 0 and item["rmse"] >= 0 for item in models)
