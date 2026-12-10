from decimal import Decimal
import pytest

from finsight.evaluation.financial import FinancialEvaluationError, evaluate_financial_results


def test_exact_decimal_result_passes():
    result = evaluate_financial_results({"revenue": "100.00"}, {"revenue": "100.00"})
    assert result["passed"] is True
    assert result["accuracy"] == 1.0


def test_absolute_tolerance_passes():
    result = evaluate_financial_results({"x": "100"}, {"x": "100.01"}, absolute_tolerance="0.01")
    assert result["passed"] is True


def test_absolute_tolerance_failure():
    result = evaluate_financial_results({"x": "100"}, {"x": "100.02"}, absolute_tolerance="0.01")
    assert result["passed"] is False
    assert "NUMERIC_MISMATCH:x" in result["failures"]


def test_relative_tolerance_passes():
    result = evaluate_financial_results({"x": "1000"}, {"x": "1001"}, relative_tolerance="0.001")
    assert result["passed"] is True


def test_missing_result_fails():
    result = evaluate_financial_results({"x": "1"}, {})
    assert "MISSING_RESULT:x" in result["failures"]


def test_unexpected_result_fails():
    result = evaluate_financial_results({"x": "1"}, {"x": "1", "y": "2"})
    assert "UNEXPECTED_RESULT:y" in result["failures"]


def test_unit_mismatch_fails():
    result = evaluate_financial_results({"revenue": "1"}, {"revenue": "1"},
        expected_units={"revenue": "SAR"}, actual_units={"revenue": "USD"})
    assert "UNIT_MISMATCH:revenue" in result["failures"]


def test_period_mismatch_fails():
    result = evaluate_financial_results({"revenue": "1"}, {"revenue": "1"},
        expected_periods={"revenue": "FY2025"}, actual_periods={"revenue": "FY2024"})
    assert "PERIOD_MISMATCH:revenue" in result["failures"]


def test_decimal_is_used_without_binary_float_rounding():
    result = evaluate_financial_results({"x": "0.3"}, {"x": 0.1 + 0.2})
    assert result["passed"] is False


def test_non_finite_result_rejected():
    with pytest.raises(FinancialEvaluationError, match="finite"):
        evaluate_financial_results({"x": "1"}, {"x": "NaN"})


def test_bool_is_not_numeric():
    with pytest.raises(FinancialEvaluationError):
        evaluate_financial_results({"x": "1"}, {"x": True})


def test_negative_tolerance_rejected():
    with pytest.raises(FinancialEvaluationError, match="negative"):
        evaluate_financial_results({"x": "1"}, {"x": "1"}, absolute_tolerance="-0.1")


def test_empty_expected_rejected():
    with pytest.raises(FinancialEvaluationError, match="at least one"):
        evaluate_financial_results({}, {"x": "1"})
