from __future__ import annotations

from datetime import date, timedelta

import pytest

from finsight.risk.models import RiskAnalysisRequest


@pytest.fixture
def valid_payload():
    start = date(2026, 1, 1)
    observations = []
    value = 100000.0
    for index in range(80):
        # Deterministic synthetic path with modest volatility and two drawdown shocks.
        ret = 0.0002 + 0.006 * __import__("math").sin(index * 0.71) - 0.003 * __import__("math").cos(index * 0.19)
        if index in (28, 54):
            ret -= 0.035
        value *= 1.0 + ret
        observed = start + timedelta(days=index)
        observations.append({"date": observed.isoformat(), "value": f"{value:.8f}"})
    return {
        "schema_version": 1,
        "series_id": "SYN-TEST-001",
        "series_name": "Synthetic Test NAV",
        "series_kind": "PORTFOLIO_NAV",
        "currency": "SAR",
        "frequency": "DAILY",
        "observations": observations,
        "confidence_levels": [0.95, 0.99],
        "forecast_horizon": 5,
        "backtest_fraction": 0.25,
        "var_lookback": 30,
        "is_synthetic": True,
    }


@pytest.fixture
def valid_request(valid_payload):
    return RiskAnalysisRequest.from_dict(valid_payload)
