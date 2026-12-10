from __future__ import annotations

import copy
import pytest


@pytest.fixture
def portfolio_payload():
    return {
        "schema_version": 1,
        "portfolio": {"portfolio_id": "TEST-PORT", "portfolio_name": "Synthetic Test Portfolio"},
        "as_of_date": "2026-12-31",
        "currency": "SAR",
        "opening_cash": "0",
        "instruments": [
            {"symbol": "AAA", "name": "Alpha Equity", "asset_class": "EQUITY", "sector": "Industrials", "currency": "SAR"},
            {"symbol": "BBB", "name": "Beta Fund", "asset_class": "ETF", "sector": "Technology", "currency": "SAR"},
        ],
        "transactions": [
            {"transaction_id": "T01", "date": "2026-01-01", "type": "DEPOSIT", "amount": "10000"},
            {"transaction_id": "T02", "date": "2026-01-03", "type": "BUY", "symbol": "AAA", "quantity": "10", "price": "100", "fees": "10"},
            {"transaction_id": "T03", "date": "2026-02-01", "type": "BUY", "symbol": "BBB", "quantity": "20", "price": "50", "fees": "5"},
            {"transaction_id": "T04", "date": "2026-03-01", "type": "DIVIDEND", "symbol": "AAA", "amount": "100"},
            {"transaction_id": "T05", "date": "2026-04-01", "type": "INTEREST", "amount": "20"},
            {"transaction_id": "T06", "date": "2026-05-01", "type": "FEE", "amount": "15"},
        ],
        "market_prices": [
            {"symbol": "AAA", "date": "2026-12-31", "price": "120"},
            {"symbol": "BBB", "date": "2026-12-31", "price": "55"},
        ],
        "performance": {"start_date": "2026-01-01", "beginning_market_value": "0"},
        "provenance": {"prepared_by": "FinSight tests", "assumption_notes": "Synthetic test fixture.", "is_synthetic": True},
    }


@pytest.fixture
def copied_portfolio_payload(portfolio_payload):
    return copy.deepcopy(portfolio_payload)
