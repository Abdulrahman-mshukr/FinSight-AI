from copy import deepcopy

import pytest

from finsight.risk.models import RiskAnalysisRequest, RiskInputError


def test_valid_payload_creates_typed_request(valid_payload):
    request = RiskAnalysisRequest.from_dict(valid_payload)
    assert request.series_id == "SYN-TEST-001"
    assert request.periods_per_year == 252
    assert len(request.observations) == 80


def test_rejects_wrong_schema_version(valid_payload):
    data = deepcopy(valid_payload)
    data["schema_version"] = 2
    with pytest.raises(RiskInputError):
        RiskAnalysisRequest.from_dict(data)


def test_rejects_unsupported_series_kind(valid_payload):
    data = deepcopy(valid_payload)
    data["series_kind"] = "SPOT_PRICE"
    with pytest.raises(RiskInputError):
        RiskAnalysisRequest.from_dict(data)


def test_rejects_lowercase_currency(valid_payload):
    data = deepcopy(valid_payload)
    data["currency"] = "sar"
    with pytest.raises(RiskInputError):
        RiskAnalysisRequest.from_dict(data)


def test_rejects_invalid_currency_length(valid_payload):
    data = deepcopy(valid_payload)
    data["currency"] = "US"
    with pytest.raises(RiskInputError):
        RiskAnalysisRequest.from_dict(data)


def test_accepts_supported_frequencies(valid_payload):
    for frequency, annualization in (("DAILY", 252), ("WEEKLY", 52), ("MONTHLY", 12)):
        data = deepcopy(valid_payload)
        data["frequency"] = frequency
        assert RiskAnalysisRequest.from_dict(data).periods_per_year == annualization


def test_rejects_unsupported_frequency(valid_payload):
    data = deepcopy(valid_payload)
    data["frequency"] = "HOURLY"
    with pytest.raises(RiskInputError):
        RiskAnalysisRequest.from_dict(data)


def test_requires_at_least_40_observations(valid_payload):
    data = deepcopy(valid_payload)
    data["observations"] = data["observations"][:39]
    with pytest.raises(RiskInputError):
        RiskAnalysisRequest.from_dict(data)


def test_rejects_binary_float_observation_values(valid_payload):
    data = deepcopy(valid_payload)
    data["observations"][0]["value"] = 100.0
    with pytest.raises(RiskInputError):
        RiskAnalysisRequest.from_dict(data)


def test_rejects_non_positive_observation_values(valid_payload):
    data = deepcopy(valid_payload)
    data["observations"][0]["value"] = "0"
    with pytest.raises(RiskInputError):
        RiskAnalysisRequest.from_dict(data)


def test_rejects_non_finite_decimal_observation(valid_payload):
    data = deepcopy(valid_payload)
    data["observations"][0]["value"] = "NaN"
    with pytest.raises(RiskInputError):
        RiskAnalysisRequest.from_dict(data)


def test_rejects_bad_date(valid_payload):
    data = deepcopy(valid_payload)
    data["observations"][0]["date"] = "04-01-2026"
    with pytest.raises(RiskInputError):
        RiskAnalysisRequest.from_dict(data)


def test_rejects_unsorted_dates(valid_payload):
    data = deepcopy(valid_payload)
    data["observations"][1], data["observations"][2] = data["observations"][2], data["observations"][1]
    with pytest.raises(RiskInputError):
        RiskAnalysisRequest.from_dict(data)


def test_rejects_duplicate_dates(valid_payload):
    data = deepcopy(valid_payload)
    data["observations"][1]["date"] = data["observations"][0]["date"]
    with pytest.raises(RiskInputError):
        RiskAnalysisRequest.from_dict(data)


def test_rejects_confidence_outside_supported_range(valid_payload):
    data = deepcopy(valid_payload)
    data["confidence_levels"] = [1.0]
    with pytest.raises(RiskInputError):
        RiskAnalysisRequest.from_dict(data)


def test_rejects_duplicate_confidence_levels(valid_payload):
    data = deepcopy(valid_payload)
    data["confidence_levels"] = [0.95, 0.95]
    with pytest.raises(RiskInputError):
        RiskAnalysisRequest.from_dict(data)


def test_rejects_horizon_over_20(valid_payload):
    data = deepcopy(valid_payload)
    data["forecast_horizon"] = 21
    with pytest.raises(RiskInputError):
        RiskAnalysisRequest.from_dict(data)


def test_rejects_backtest_fraction_out_of_range(valid_payload):
    data = deepcopy(valid_payload)
    data["backtest_fraction"] = 0.9
    with pytest.raises(RiskInputError):
        RiskAnalysisRequest.from_dict(data)


def test_rejects_lookback_out_of_range(valid_payload):
    data = deepcopy(valid_payload)
    data["var_lookback"] = 10
    with pytest.raises(RiskInputError):
        RiskAnalysisRequest.from_dict(data)


def test_rejects_non_boolean_synthetic_flag(valid_payload):
    data = deepcopy(valid_payload)
    data["is_synthetic"] = "true"
    with pytest.raises(RiskInputError):
        RiskAnalysisRequest.from_dict(data)


def test_rejects_unknown_root_properties(valid_payload):
    data = deepcopy(valid_payload)
    data["unexpected"] = True
    with pytest.raises(RiskInputError):
        RiskAnalysisRequest.from_dict(data)


def test_rejects_unknown_observation_properties(valid_payload):
    data = deepcopy(valid_payload)
    data["observations"][0]["source"] = "unknown"
    with pytest.raises(RiskInputError):
        RiskAnalysisRequest.from_dict(data)


def test_rejects_non_iso_calendar_date(valid_payload):
    data = deepcopy(valid_payload)
    data["observations"][0]["date"] = "2026-W02-1"
    with pytest.raises(RiskInputError):
        RiskAnalysisRequest.from_dict(data)


def test_rejects_missing_synthetic_flag(valid_payload):
    data = deepcopy(valid_payload)
    del data["is_synthetic"]
    with pytest.raises(RiskInputError):
        RiskAnalysisRequest.from_dict(data)


def test_rejects_exponent_notation_for_values(valid_payload):
    data = deepcopy(valid_payload)
    data["observations"][0]["value"] = "1e5"
    with pytest.raises(RiskInputError):
        RiskAnalysisRequest.from_dict(data)


def test_rejects_string_confidence_level(valid_payload):
    data = deepcopy(valid_payload)
    data["confidence_levels"] = ["0.95"]
    with pytest.raises(RiskInputError):
        RiskAnalysisRequest.from_dict(data)


def test_rejects_boolean_schema_version(valid_payload):
    data = deepcopy(valid_payload)
    data["schema_version"] = True
    with pytest.raises(RiskInputError):
        RiskAnalysisRequest.from_dict(data)


def test_rejects_non_ascii_currency_code(valid_payload):
    data = deepcopy(valid_payload)
    data["currency"] = "ÅBC"
    with pytest.raises(RiskInputError):
        RiskAnalysisRequest.from_dict(data)
