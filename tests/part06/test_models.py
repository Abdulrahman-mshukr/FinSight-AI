from __future__ import annotations

from decimal import Decimal
import pytest

from finsight.portfolio.models import PortfolioInputError, PortfolioRequest


def test_valid_portfolio_creates_typed_request(portfolio_payload):
    request = PortfolioRequest.from_mapping(portfolio_payload)
    assert request.portfolio_id == "TEST-PORT"
    assert len(request.instruments) == 2
    assert request.transactions[1].quantity == Decimal("10")


def test_binary_float_is_rejected(portfolio_payload):
    portfolio_payload["opening_cash"] = 1.25
    with pytest.raises(PortfolioInputError, match="binary floats"):
        PortfolioRequest.from_mapping(portfolio_payload)


def test_non_finite_decimal_is_rejected(portfolio_payload):
    portfolio_payload["opening_cash"] = "NaN"
    with pytest.raises(PortfolioInputError, match="finite"):
        PortfolioRequest.from_mapping(portfolio_payload)


def test_multi_currency_instrument_is_rejected(portfolio_payload):
    portfolio_payload["instruments"][0]["currency"] = "USD"
    with pytest.raises(PortfolioInputError, match="multi-currency"):
        PortfolioRequest.from_mapping(portfolio_payload)


def test_duplicate_instrument_symbols_are_rejected(portfolio_payload):
    portfolio_payload["instruments"].append(dict(portfolio_payload["instruments"][0]))
    with pytest.raises(PortfolioInputError, match="symbols must be unique"):
        PortfolioRequest.from_mapping(portfolio_payload)


def test_duplicate_transaction_ids_are_rejected(portfolio_payload):
    portfolio_payload["transactions"].append(dict(portfolio_payload["transactions"][0]))
    with pytest.raises(PortfolioInputError, match="transaction_id"):
        PortfolioRequest.from_mapping(portfolio_payload)


def test_transactions_must_be_chronological(portfolio_payload):
    portfolio_payload["transactions"][0], portfolio_payload["transactions"][1] = portfolio_payload["transactions"][1], portfolio_payload["transactions"][0]
    with pytest.raises(PortfolioInputError, match="chronological"):
        PortfolioRequest.from_mapping(portfolio_payload)


def test_future_transaction_is_rejected(portfolio_payload):
    portfolio_payload["transactions"][-1]["date"] = "2027-01-01"
    with pytest.raises(PortfolioInputError, match="after as_of_date"):
        PortfolioRequest.from_mapping(portfolio_payload)


def test_buy_requires_symbol_quantity_and_price(portfolio_payload):
    portfolio_payload["transactions"][1].pop("price")
    with pytest.raises(PortfolioInputError, match="requires positive quantity and price"):
        PortfolioRequest.from_mapping(portfolio_payload)


def test_cash_transaction_requires_amount(portfolio_payload):
    portfolio_payload["transactions"][0].pop("amount")
    with pytest.raises(PortfolioInputError, match="requires a positive amount"):
        PortfolioRequest.from_mapping(portfolio_payload)


def test_duplicate_prices_are_rejected(portfolio_payload):
    portfolio_payload["market_prices"].append(dict(portfolio_payload["market_prices"][0]))
    with pytest.raises(PortfolioInputError, match="at most one price"):
        PortfolioRequest.from_mapping(portfolio_payload)


def test_future_market_price_is_rejected(portfolio_payload):
    portfolio_payload["market_prices"][0]["date"] = "2027-01-01"
    with pytest.raises(PortfolioInputError, match="after as_of_date"):
        PortfolioRequest.from_mapping(portfolio_payload)


def test_performance_start_must_precede_as_of(portfolio_payload):
    portfolio_payload["performance"]["start_date"] = "2026-12-31"
    with pytest.raises(PortfolioInputError, match="must be before"):
        PortfolioRequest.from_mapping(portfolio_payload)
