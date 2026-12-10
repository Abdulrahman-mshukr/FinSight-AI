from __future__ import annotations

from decimal import Decimal
import pytest

from finsight.portfolio.engine import PortfolioAnalyticsEngine
from finsight.portfolio.models import PortfolioInputError, PortfolioRequest


def analyse(payload):
    return PortfolioAnalyticsEngine().analyze(PortfolioRequest.from_mapping(payload))["performance"]


def test_modified_dietz_uses_external_deposits_and_withdrawals(portfolio_payload):
    result = analyse(portfolio_payload)
    assert result["status"] == "computed"
    assert result["method"] == "MODIFIED_DIETZ"
    assert result["external_flows"][0]["signed_amount"] == "10000"
    assert Decimal(result["period_return"]) > 0


def test_start_date_flow_has_weight_one(portfolio_payload):
    result = analyse(portfolio_payload)
    assert result["external_flows"][0]["remaining_period_weight"] == "1"


def test_end_date_flow_has_weight_zero(portfolio_payload):
    portfolio_payload["transactions"].append({"transaction_id": "T07", "date": "2026-12-31", "type": "DEPOSIT", "amount": "100"})
    result = analyse(portfolio_payload)
    assert result["external_flows"][-1]["remaining_period_weight"] == "0"


def test_same_period_withdrawal_is_negative_external_flow(portfolio_payload):
    portfolio_payload["transactions"].append({"transaction_id": "T07", "date": "2026-09-01", "type": "WITHDRAWAL", "amount": "100"})
    result = analyse(portfolio_payload)
    withdrawal = next(item for item in result["external_flows"] if item["transaction_id"] == "T07")
    assert withdrawal["signed_amount"] == "-100"


def test_modified_dietz_non_positive_denominator_is_not_computable(portfolio_payload):
    portfolio_payload["transactions"] = []
    portfolio_payload["opening_cash"] = "0"
    portfolio_payload["market_prices"] = []
    portfolio_payload["instruments"] = portfolio_payload["instruments"][:1]
    portfolio_payload["performance"] = {"start_date": "2026-01-01", "beginning_market_value": "0"}
    result = analyse(portfolio_payload)
    assert result["status"] == "not_computable"


def test_performance_uses_calculated_ending_portfolio_value(portfolio_payload):
    result = analyse(portfolio_payload)
    assert result["ending_market_value"] == "10390"
