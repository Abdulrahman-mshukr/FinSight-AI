from decimal import Decimal, ROUND_HALF_EVEN, ROUND_UP, getcontext, localcontext

from finsight.valuation.engine import DCFValuationEngine
from finsight.valuation.models import DCFValuationRequest


def _calculate(payload):
    return DCFValuationEngine().calculate(DCFValuationRequest.from_mapping(payload))


def test_calculates_scenarios_enterprise_and_equity_values(dcf_payload):
    report = _calculate(dcf_payload)
    assert report["status"] == "completed"
    assert len(report["scenarios"]) == 2
    base = report["scenarios"][0]
    assert Decimal(base["present_value_explicit_fcff"]) > 0
    assert Decimal(base["terminal_value"]) > 0
    with localcontext() as ctx:
        ctx.prec = 50
        ctx.rounding = ROUND_HALF_EVEN
        assert Decimal(base["enterprise_value"]) == Decimal(base["present_value_explicit_fcff"]) + Decimal(base["present_value_terminal_value"])
        assert Decimal(base["equity_value"]) == Decimal(base["enterprise_value"]) + Decimal("150") - Decimal("400")
        assert Decimal(base["value_per_share"]) == Decimal(base["equity_value"]) / Decimal("120")


def test_discount_periods_and_terminal_value_are_explicit(dcf_payload):
    base = _calculate(dcf_payload)["scenarios"][0]
    periods = base["forecast_periods"]
    assert [item["period"] for item in periods] == [1, 2, 3]
    assert [item["fiscal_year"] for item in periods] == [2027, 2028, 2029]
    with localcontext() as ctx:
        ctx.prec = 50
        ctx.rounding = ROUND_HALF_EVEN
        assert Decimal(periods[0]["discount_factor"]) == Decimal("1") / Decimal("1.10")
        assert Decimal(base["terminal_fcff"]) == Decimal("121") * Decimal("1.03")
        assert Decimal(base["terminal_value"]) == Decimal(base["terminal_fcff"]) / Decimal("0.07")


def test_sensitivity_contains_nine_cells_and_base_case(dcf_payload):
    base = _calculate(dcf_payload)["scenarios"][0]
    cells = base["sensitivity_analysis"]["cells"]
    assert len(cells) == 9
    center = next(cell for cell in cells if Decimal(cell["wacc"]) == Decimal("0.10") and Decimal(cell["terminal_growth_rate"]) == Decimal("0.03"))
    assert center["status"] == "computed"
    assert center["enterprise_value"] == base["enterprise_value"]
    assert center["value_per_share"] == base["value_per_share"]


def test_invalid_sensitivity_combinations_are_marked_not_computable(copied_payload):
    copied_payload["scenarios"][0]["wacc"] = "0.006"
    copied_payload["scenarios"][0]["terminal_growth_rate"] = "0.001"
    copied_payload["sensitivity"]["wacc_step"] = "0.01"
    copied_payload["sensitivity"]["terminal_growth_step"] = "0.01"
    base = _calculate(copied_payload)["scenarios"][0]
    statuses = [cell["status"] for cell in base["sensitivity_analysis"]["cells"]]
    assert "not_computable" in statuses
    assert "computed" in statuses


def test_negative_fcff_is_not_silently_changed(copied_payload):
    copied_payload["scenarios"][0]["forecast"][0]["fcff"] = "-20"
    base = _calculate(copied_payload)["scenarios"][0]
    assert base["forecast_periods"][0]["fcff"] == "-20"
    assert any("negative" in warning.lower() for warning in base["warnings"])


def test_rounding_is_independent_of_ambient_decimal_context(dcf_payload):
    context = getcontext()
    original = context.rounding
    try:
        context.rounding = ROUND_HALF_EVEN
        first = _calculate(dcf_payload)
        context.rounding = ROUND_UP
        second = _calculate(dcf_payload)
    finally:
        context.rounding = original
    assert first == second
    assert first["calculation_policy"]["rounding_mode"] == "ROUND_HALF_EVEN"


def test_synthetic_status_and_provenance_are_preserved(dcf_payload):
    report = _calculate(dcf_payload)
    assert report["valuation"]["is_synthetic"] is True
    assert report["provenance"]["prepared_by"] == "FinSight AI synthetic demonstration"
    assert report["provenance"]["historical_data_references"] == ["synthetic-fixture-v1"]


def test_negative_equity_value_is_reported_with_warning(copied_payload):
    copied_payload["equity_bridge"]["total_debt"] = "999999"
    base = _calculate(copied_payload)["scenarios"][0]
    assert Decimal(base["equity_value"]) < 0
    assert any("equity value is negative" in warning.lower() for warning in base["warnings"])
