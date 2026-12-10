from decimal import Decimal

import pytest

from finsight.analytics import AnalyticsInputError, FinancialAnalyticsEngine
from finsight.analytics.models import FinancialFactRecord
from .conftest import fact


def annual_report(annual_facts):
    reports = FinancialAnalyticsEngine().analyze(annual_facts)
    assert len(reports) == 1
    return reports[0]


def test_income_statement_margins_and_growth(annual_facts):
    report = annual_report(annual_facts)
    current = next(row for row in report.periods if row.fiscal_year == 2024)
    assert current.metrics["gross_margin"].value == Decimal("0.6")
    assert current.metrics["operating_margin"].value == Decimal("0.2")
    assert current.metrics["net_margin"].value == Decimal("0.15")
    assert current.metrics["revenue_growth_yoy"].value == Decimal("0.25")
    assert current.metrics["net_income_growth_yoy"].value == Decimal("0.25")


def test_liquidity_leverage_and_working_capital(annual_facts):
    current = next(row for row in annual_report(annual_facts).periods if row.fiscal_year == 2024)
    assert current.metrics["current_ratio"].value == Decimal("2")
    assert current.metrics["quick_ratio"].value == Decimal("1.52")
    assert current.metrics["cash_ratio"].value == Decimal("0.6")
    assert current.metrics["debt_ratio"].value == Decimal("0.6")
    assert current.metrics["debt_to_equity"].value == Decimal("1.5")
    assert current.metrics["equity_ratio"].value == Decimal("0.4")
    assert current.metrics["working_capital"].value == Decimal("250")


def test_average_balance_efficiency_and_returns(annual_facts):
    current = next(row for row in annual_report(annual_facts).periods if row.fiscal_year == 2024)
    assert current.metrics["return_on_assets"].value == Decimal("0.1666666666666666666666666666666667")
    assert current.metrics["return_on_equity"].value == Decimal("0.4285714285714285714285714285714286")
    assert current.metrics["asset_turnover"].value == Decimal("1.111111111111111111111111111111111")
    assert current.metrics["inventory_turnover"].value == Decimal("3.636363636363636363636363636363636")
    assert current.metrics["days_inventory_outstanding"].value is not None
    assert current.metrics["receivables_turnover"].value == Decimal("8")
    assert current.metrics["days_sales_outstanding"].value == Decimal("45.75")


def test_cash_flow_metrics(annual_facts):
    current = next(row for row in annual_report(annual_facts).periods if row.fiscal_year == 2024)
    assert current.metrics["free_cash_flow"].value == Decimal("130")
    assert current.metrics["net_cash_flow_from_three_activities"].value == Decimal("90")
    assert current.metrics["operating_cash_flow_to_net_income"].value == Decimal("1.2")


def test_gross_profit_can_be_derived_when_source_does_not_report_it(annual_facts):
    facts = [row for row in annual_facts if not (row.metric_name == "gross_profit" and row.period_end.year == 2024)]
    current = next(row for row in annual_report(facts).periods if row.fiscal_year == 2024)
    assert current.metrics["gross_profit"].value == Decimal("600")
    assert current.metrics["gross_margin"].value == Decimal("0.6")


def test_duplicate_metric_in_same_statement_scope_is_rejected(annual_facts):
    facts = annual_facts + [annual_facts[-1]]
    with pytest.raises(AnalyticsInputError, match="ambiguous duplicate metric"):
        FinancialAnalyticsEngine().analyze(facts)


def test_zero_denominator_is_not_computed(annual_facts):
    facts = [row for row in annual_facts if not (row.metric_name == "current_liabilities" and row.period_end.year == 2024)]
    from .conftest import fact
    facts.append(fact("current_liabilities", 0, statement="balance_sheet", start=None, end="2024-12-31", fiscal_year=2024))
    current = next(row for row in annual_report(facts).periods if row.fiscal_year == 2024)
    assert current.metrics["current_ratio"].status == "not_computable"
    assert current.metrics["current_ratio"].reason == "denominator is zero"


def test_balance_sheet_mismatch_is_warning_not_source_mutation(annual_facts):
    facts = [row for row in annual_facts if not (row.metric_name == "stockholders_equity" and row.period_end.year == 2024)]
    facts.append(fact("stockholders_equity", 390, statement="balance_sheet", start=None, end="2024-12-31", fiscal_year=2024))
    current = next(row for row in annual_report(facts).periods if row.fiscal_year == 2024)
    assert "balance_sheet_equation_difference:10" in current.warnings
    assert current.statements["balance_sheet"]["stockholders_equity"] == "390"


def test_input_source_values_are_not_mutated(annual_facts):
    before = [row.reported_value for row in annual_facts]
    FinancialAnalyticsEngine().analyze(annual_facts)
    assert [row.reported_value for row in annual_facts] == before


def test_conflicting_company_names_within_same_source_scope_are_rejected(annual_facts):
    from dataclasses import replace
    changed = list(annual_facts)
    changed[0] = replace(changed[0], company_name="Different Company Name")
    with pytest.raises(AnalyticsInputError, match="conflicting company_name"):
        FinancialAnalyticsEngine().analyze(changed)


def test_other_statement_facts_alone_do_not_produce_an_empty_success():
    only_other = [fact("unmapped_metric", 10, statement="other", start="2024-01-01", end="2024-12-31")]
    with pytest.raises(AnalyticsInputError, match="no supported"):
        FinancialAnalyticsEngine().analyze(only_other)
