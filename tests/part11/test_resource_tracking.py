import pytest
from finsight.llmops.contracts import ResourceUsage
from finsight.llmops.resources import estimate_resource_usage


def test_usage_estimate_tokens():
    result = estimate_resource_usage(ResourceUsage(duration_ms=1000, input_tokens=10, output_tokens=20))
    assert result.total_tokens == 30 and result.external_api_cost == 0


def test_energy_estimate_requires_measured_power():
    result = estimate_resource_usage(ResourceUsage(duration_ms=3_600_000))
    assert result.energy_kwh is None


def test_energy_estimate_from_power_and_duration():
    result = estimate_resource_usage(ResourceUsage(duration_ms=3_600_000, average_power_watts=100))
    assert result.energy_kwh == pytest.approx(0.1)


def test_energy_cost_only_with_explicit_tariff():
    result = estimate_resource_usage(ResourceUsage(duration_ms=3_600_000, average_power_watts=100), electricity_tariff_per_kwh=0.5, currency="SAR")
    assert result.energy_cost == pytest.approx(0.05) and result.currency == "SAR"


def test_tariff_requires_currency():
    with pytest.raises(ValueError):
        estimate_resource_usage(ResourceUsage(duration_ms=1, average_power_watts=100), electricity_tariff_per_kwh=0.5)


def test_negative_tariff_rejected():
    with pytest.raises(ValueError):
        estimate_resource_usage(ResourceUsage(duration_ms=1), electricity_tariff_per_kwh=-1, currency="SAR")


def test_energy_cost_not_invented_when_tariff_absent():
    result = estimate_resource_usage(ResourceUsage(duration_ms=1000, average_power_watts=60))
    assert result.energy_cost is None and result.currency is None


def test_external_api_cost_remains_zero():
    result = estimate_resource_usage(ResourceUsage(duration_ms=10))
    assert result.external_api_cost == 0
