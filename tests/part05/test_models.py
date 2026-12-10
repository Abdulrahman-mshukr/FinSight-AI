from decimal import Decimal

import pytest

from finsight.valuation.models import DCFValuationRequest, ValuationInputError


def test_valid_payload_creates_typed_request(dcf_payload):
    request = DCFValuationRequest.from_mapping(dcf_payload)
    assert request.company_id == "ACME"
    assert request.currency == "SAR"
    assert request.monetary_scale == "millions"
    assert request.share_scale == "million_shares"
    assert request.scenarios[0].forecast[0].fcff == Decimal("100")
    assert request.is_synthetic is True


def test_binary_float_is_rejected(copied_payload):
    copied_payload["scenarios"][0]["wacc"] = 0.10
    with pytest.raises(ValuationInputError, match="binary floats"):
        DCFValuationRequest.from_mapping(copied_payload)


def test_wacc_must_exceed_terminal_growth(copied_payload):
    copied_payload["scenarios"][0]["wacc"] = "0.03"
    copied_payload["scenarios"][0]["terminal_growth_rate"] = "0.03"
    with pytest.raises(ValuationInputError, match="WACC must be greater"):
        DCFValuationRequest.from_mapping(copied_payload)


def test_wacc_must_be_positive(copied_payload):
    copied_payload["scenarios"][0]["wacc"] = "0"
    with pytest.raises(ValuationInputError, match="WACC must be greater than zero"):
        DCFValuationRequest.from_mapping(copied_payload)


def test_fcfe_is_not_silently_accepted(copied_payload):
    copied_payload["methodology"]["forecast_cash_flow_basis"] = "FCFE"
    with pytest.raises(ValuationInputError, match="supports FCFF only"):
        DCFValuationRequest.from_mapping(copied_payload)


def test_forecast_years_must_be_consecutive(copied_payload):
    copied_payload["scenarios"][0]["forecast"][1]["fiscal_year"] = 2029
    with pytest.raises(ValuationInputError, match="consecutive and ascending"):
        DCFValuationRequest.from_mapping(copied_payload)


def test_forecast_must_be_after_valuation_year(copied_payload):
    copied_payload["scenarios"][0]["forecast"][0]["fiscal_year"] = 2026
    with pytest.raises(ValuationInputError, match="must be after the valuation year"):
        DCFValuationRequest.from_mapping(copied_payload)


def test_share_scale_must_match_monetary_scale(copied_payload):
    copied_payload["share_scale"] = "shares"
    with pytest.raises(ValuationInputError, match="share_scale must be"):
        DCFValuationRequest.from_mapping(copied_payload)


def test_zero_diluted_shares_are_rejected(copied_payload):
    copied_payload["diluted_shares"] = "0"
    with pytest.raises(ValuationInputError, match="greater than zero"):
        DCFValuationRequest.from_mapping(copied_payload)


def test_negative_equity_bridge_adjustment_is_rejected(copied_payload):
    copied_payload["equity_bridge"]["total_debt"] = "-10"
    with pytest.raises(ValuationInputError, match="must be non-negative"):
        DCFValuationRequest.from_mapping(copied_payload)


def test_duplicate_scenario_ids_are_rejected(copied_payload):
    copied_payload["scenarios"][1]["scenario_id"] = "base"
    with pytest.raises(ValuationInputError, match="duplicate scenario_id"):
        DCFValuationRequest.from_mapping(copied_payload)
