from datetime import date
from decimal import Decimal

from finsight.analytics import FinancialAnalyticsEngine
from .conftest import fact


def _quarter(year, q, start, end, revenue, source="fixture-source", currency="USD", unit="USD"):
    return [
        fact("revenue", revenue, statement="income_statement", start=start, end=end, period_type="quarterly", fiscal_year=year, fiscal_period=q, source=source, currency=currency, unit=unit),
        fact("net_income", revenue / 10, statement="income_statement", start=start, end=end, period_type="quarterly", fiscal_year=year, fiscal_period=q, source=source, currency=currency, unit=unit),
    ]


def test_quarterly_growth_matches_same_fiscal_quarter_yoy_only():
    facts = _quarter(2024, "Q2", "2024-04-01", "2024-06-30", 100)
    facts += _quarter(2025, "Q1", "2025-01-01", "2025-03-31", 125)
    facts += _quarter(2025, "Q2", "2025-04-01", "2025-06-30", 150)
    reports = FinancialAnalyticsEngine().analyze(facts)
    q2 = next(row for row in reports[0].periods if row.fiscal_year == 2025 and row.fiscal_period == "Q2")
    q1 = next(row for row in reports[0].periods if row.fiscal_year == 2025 and row.fiscal_period == "Q1")
    assert q2.metrics["revenue_growth_yoy"].value == Decimal("0.5")
    assert q1.metrics["revenue_growth_yoy"].status == "not_computable"
    assert "prior-year" in q1.metrics["revenue_growth_yoy"].reason


def test_ytd_other_period_is_not_used_as_quarter_comparator():
    facts = _quarter(2024, "Q2", "2024-04-01", "2024-06-30", 100)
    facts += _quarter(2025, "Q2", "2025-04-01", "2025-06-30", 150)
    # A six-month cumulative YTD period is classified as other and must not be selected.
    facts.append(fact("revenue", 250, statement="income_statement", start="2025-01-01", end="2025-06-30", period_type="other", fiscal_year=2025, fiscal_period="Q2"))
    report = FinancialAnalyticsEngine().analyze(facts)[0]
    q2 = next(row for row in report.periods if row.period_type == "quarterly" and row.fiscal_year == 2025)
    assert q2.metrics["revenue_growth_yoy"].value == Decimal("0.5")


def test_zero_or_negative_prior_year_base_is_not_reported_as_growth():
    facts = _quarter(2024, "Q2", "2024-04-01", "2024-06-30", 0)
    facts += _quarter(2025, "Q2", "2025-04-01", "2025-06-30", 50)
    report = FinancialAnalyticsEngine().analyze(facts)[0]
    current = next(row for row in report.periods if row.fiscal_year == 2025)
    assert current.metrics["revenue_growth_yoy"].status == "not_computable"
    assert "must be positive" in current.metrics["revenue_growth_yoy"].reason


def test_different_currencies_are_separate_reports(annual_facts):
    usd_facts = annual_facts
    sar_facts = [
        fact(row.metric_name, row.reported_value, statement=row.statement_type,
             start=row.period_start.isoformat() if row.period_start else None,
             end=row.period_end.isoformat(), period_type=row.period_type,
             fiscal_year=row.fiscal_year, fiscal_period=row.fiscal_period,
             currency="SAR", unit="SAR", source=row.source_id)
        for row in annual_facts
    ]
    reports = FinancialAnalyticsEngine().analyze(usd_facts + sar_facts)
    assert len(reports) == 2
    assert {r.periods[-1].currency for r in reports} == {"USD", "SAR"}


def test_different_sources_are_never_combined(annual_facts):
    alternate = [
        fact(row.metric_name, row.reported_value, statement=row.statement_type,
             start=row.period_start.isoformat() if row.period_start else None,
             end=row.period_end.isoformat(), period_type=row.period_type,
             fiscal_year=row.fiscal_year, fiscal_period=row.fiscal_period,
             source="second-source")
        for row in annual_facts
    ]
    reports = FinancialAnalyticsEngine().analyze(annual_facts + alternate)
    assert len(reports) == 2
    assert {report.periods[0].source_id for report in reports} == {"fixture-source", "second-source"}


def test_synthetic_and_non_synthetic_facts_are_partitioned(annual_facts):
    synthetic = [
        fact(row.metric_name, row.reported_value, statement=row.statement_type,
             start=row.period_start.isoformat() if row.period_start else None,
             end=row.period_end.isoformat(), period_type=row.period_type,
             fiscal_year=row.fiscal_year, fiscal_period=row.fiscal_period,
             source=row.source_id, version=row.source_version,
             synthetic=True)
        for row in annual_facts
    ]
    reports = FinancialAnalyticsEngine().analyze(annual_facts + synthetic)
    assert len(reports) == 2
    assert {report.periods[0].is_synthetic for report in reports} == {False, True}
