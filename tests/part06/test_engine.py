from __future__ import annotations

from decimal import Decimal, ROUND_UP, getcontext, localcontext
import pytest

from finsight.portfolio.engine import PortfolioAnalyticsEngine
from finsight.portfolio.models import PortfolioInputError, PortfolioRequest


def run(payload):
    return PortfolioAnalyticsEngine().analyze(PortfolioRequest.from_mapping(payload))


def test_reconstructs_cash_value_and_pnl(portfolio_payload):
    report = run(portfolio_payload)
    summary = report["summary"]
    assert summary["cash_balance"] == "8090"
    assert summary["invested_market_value"] == "2300"
    assert summary["total_portfolio_value"] == "10390"
    assert summary["total_open_position_cost_basis"] == "2015.00"
    assert summary["unrealized_pnl"] == "285.00"
    assert summary["dividend_income"] == "100"
    assert summary["interest_income"] == "20"
    assert summary["standalone_fees"] == "15"


def test_buy_fees_are_capitalised_into_lot_basis(portfolio_payload):
    report = run(portfolio_payload)
    aaa = next(item for item in report["positions"] if item["symbol"] == "AAA")
    assert aaa["total_cost_basis"] == "1010"
    assert aaa["average_cost_per_unit"] == "101"


def test_fifo_realised_pnl_and_sell_fees(portfolio_payload):
    portfolio_payload["transactions"].extend([
        {"transaction_id": "T07", "date": "2026-06-01", "type": "BUY", "symbol": "AAA", "quantity": "5", "price": "110", "fees": "5"},
        {"transaction_id": "T08", "date": "2026-07-01", "type": "SELL", "symbol": "AAA", "quantity": "12", "price": "130", "fees": "12"},
    ])
    portfolio_payload["market_prices"][0]["price"] = "125"
    report = run(portfolio_payload)
    assert report["summary"]["realized_pnl_fifo_after_sell_fees"] == "316"
    aaa = next(item for item in report["positions"] if item["symbol"] == "AAA")
    assert aaa["quantity"] == "3"
    assert aaa["total_cost_basis"] == "333"


def test_rejects_selling_more_than_available(portfolio_payload):
    portfolio_payload["transactions"].append({"transaction_id": "T07", "date": "2026-06-01", "type": "SELL", "symbol": "AAA", "quantity": "11", "price": "120"})
    with pytest.raises(PortfolioInputError, match="exceeds available FIFO quantity"):
        run(portfolio_payload)


def test_rejects_buy_that_exceeds_cash(portfolio_payload):
    portfolio_payload["opening_cash"] = "1"
    portfolio_payload["transactions"] = [{"transaction_id": "B1", "date": "2026-01-01", "type": "BUY", "symbol": "AAA", "quantity": "1", "price": "2"}]
    with pytest.raises(PortfolioInputError, match="insufficient cash"):
        run(portfolio_payload)


def test_requires_price_for_every_open_position(portfolio_payload):
    portfolio_payload["market_prices"].pop()
    with pytest.raises(PortfolioInputError, match="missing market price"):
        run(portfolio_payload)


def test_stale_price_is_flagged_without_refresh(portfolio_payload):
    portfolio_payload["market_prices"][0]["date"] = "2026-12-01"
    report = run(portfolio_payload)
    assert any("AAA price is 30 days old" in item for item in report["warnings"])


def test_allocation_weights_include_cash(portfolio_payload):
    report = run(portfolio_payload)
    allocation = report["allocation"]["by_asset_class"]
    assert {item["classification"] for item in allocation} == {"CASH", "EQUITY", "ETF"}
    total_weight = sum(Decimal(item["weight"]) for item in allocation)
    assert total_weight == Decimal("1")


def test_hhi_includes_cash_and_effective_number_is_reciprocal(portfolio_payload):
    report = run(portfolio_payload)
    hhi = Decimal(report["concentration"]["hhi"])
    effective = Decimal(report["concentration"]["effective_number_of_positions"])
    assert hhi > 0
    with localcontext() as ctx:
        ctx.prec = 50
        assert abs(effective - (Decimal("1") / hhi)) < Decimal("1e-48")
    assert report["concentration"]["includes_cash_as_a_separate_weight"] is True


def test_top_five_positions_are_sorted_descending(portfolio_payload):
    report = run(portfolio_payload)
    assert [row["symbol"] for row in report["concentration"]["top_five_positions"]] == ["AAA", "BBB"]


def test_zero_cash_is_warned(portfolio_payload):
    portfolio_payload["transactions"] = [
        {"transaction_id": "T1", "date": "2026-01-01", "type": "DEPOSIT", "amount": "1000"},
        {"transaction_id": "T2", "date": "2026-01-02", "type": "BUY", "symbol": "AAA", "quantity": "10", "price": "100"},
    ]
    portfolio_payload["market_prices"] = [{"symbol": "AAA", "date": "2026-12-31", "price": "100"}]
    portfolio_payload["instruments"] = portfolio_payload["instruments"][:1]
    report = run(portfolio_payload)
    assert "Portfolio has no cash balance at the as-of date." in report["warnings"]


def test_rounding_is_independent_of_ambient_decimal_context(portfolio_payload):
    original = getcontext().rounding
    try:
        getcontext().rounding = ROUND_UP
        first = run(portfolio_payload)
        getcontext().rounding = "ROUND_FLOOR"
        second = run(portfolio_payload)
    finally:
        getcontext().rounding = original
    assert first["summary"] == second["summary"]
    assert first["positions"] == second["positions"]


def test_missing_performance_is_not_computable(portfolio_payload):
    portfolio_payload["performance"] = None
    report = run(portfolio_payload)
    assert report["performance"]["status"] == "not_computable"


def test_synthetic_provenance_is_preserved(portfolio_payload):
    report = run(portfolio_payload)
    assert report["portfolio"]["is_synthetic"] is True
    assert report["provenance"]["automatic_price_retrieval"] is False
