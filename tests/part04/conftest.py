from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest

from finsight.analytics.models import FinancialFactRecord


def fact(metric, value, *, statement, start, end, period_type="annual", fiscal_year=2024, fiscal_period="FY", currency="USD", unit="USD", scale=0, source="fixture-source", version="v1", synthetic=False):
    return FinancialFactRecord(
        company_id="ACME",
        company_name="Acme Synthetic Holdings",
        metric_name=metric,
        reported_value=Decimal(str(value)),
        currency=currency,
        unit=unit,
        period_kind="instant" if start is None else "duration",
        period_type="instant" if start is None else period_type,
        period_start=date.fromisoformat(start) if start else None,
        period_end=date.fromisoformat(end),
        fiscal_year=fiscal_year,
        fiscal_period=fiscal_period,
        scale=scale,
        statement_type=statement,
        source_id=source,
        source_version=version,
        external_record_id=f"{metric}:{end}:{source}",
        original_concept=None,
        original_label=metric,
        source_uri=None,
        mapping_version="fixture-v1",
        is_synthetic=synthetic,
    )


@pytest.fixture
def annual_facts():
    rows = []
    # Opening balance sheet for the 2024 financial year.
    for metric, value in {
        "assets": 800, "liabilities": 500, "stockholders_equity": 300,
        "current_assets": 400, "current_liabilities": 200, "cash_and_equivalents": 100,
        "inventory": 100, "accounts_receivable": 120,
    }.items():
        rows.append(fact(metric, value, statement="balance_sheet", start=None, end="2023-12-31", fiscal_year=2023))
    # Prior-year income and cash-flow statements, used only for YoY matching.
    for metric, value in {"revenue": 800, "cost_of_revenue": 320, "gross_profit": 480, "operating_income": 160, "net_income": 120}.items():
        rows.append(fact(metric, value, statement="income_statement", start="2023-01-01", end="2023-12-31", fiscal_year=2023))
    for metric, value in {"operating_cash_flow": 140, "investing_cash_flow": -50, "financing_cash_flow": -10, "capital_expenditure": 40}.items():
        rows.append(fact(metric, value, statement="cash_flow", start="2023-01-01", end="2023-12-31", fiscal_year=2023))
    # Closing balance sheet for the 2024 financial year.
    for metric, value in {
        "assets": 1000, "liabilities": 600, "stockholders_equity": 400,
        "current_assets": 500, "current_liabilities": 250, "cash_and_equivalents": 150,
        "inventory": 120, "accounts_receivable": 130,
    }.items():
        rows.append(fact(metric, value, statement="balance_sheet", start=None, end="2024-12-31", fiscal_year=2024))
    for metric, value in {"revenue": 1000, "cost_of_revenue": 400, "gross_profit": 600, "operating_income": 200, "net_income": 150}.items():
        rows.append(fact(metric, value, statement="income_statement", start="2024-01-01", end="2024-12-31", fiscal_year=2024))
    for metric, value in {"operating_cash_flow": 180, "investing_cash_flow": -70, "financing_cash_flow": -20, "capital_expenditure": 50}.items():
        rows.append(fact(metric, value, statement="cash_flow", start="2024-01-01", end="2024-12-31", fiscal_year=2024))
    return rows
