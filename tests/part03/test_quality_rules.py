from decimal import Decimal
from datetime import date
from pathlib import Path

import pytest

from finsight.ingestion.contracts import FinancialFact, Provenance
from finsight.ingestion.quality_rules import (
    check_balance_sheet_equation, check_balance_sheet_facts, load_quality_policy, reconcile_counts, validate_fact_set, validate_period_sequence,
)


def _fact(value: str, *, period_end: str = "2024-12-31", unit: str = "USD", metric: str = "revenue"):
    return FinancialFact(
        company_id="0000000001", company_name="Example", metric_name=metric,
        metric_value=Decimal(value), currency="USD", unit=unit, period_kind="duration",
        period_type="annual", period_start=date(int(period_end[:4]), 1, 1), period_end=date.fromisoformat(period_end),
        provenance=Provenance.now("test-source", external_record_id=f"x-{value}"),
    )


def test_reconcile_counts_requires_exact_balance():
    reconcile_counts(5, 3, 2)
    with pytest.raises(ValueError, match="must equal"):
        reconcile_counts(5, 3, 1)


def test_balance_sheet_equation_uses_caller_tolerance():
    assert check_balance_sheet_equation(Decimal("100"), Decimal("60"), Decimal("40")) is None
    issue = check_balance_sheet_equation(Decimal("110"), Decimal("60"), Decimal("40"), Decimal("1"))
    assert issue and issue.code == "balance_sheet_out_of_balance"


def test_unit_and_currency_inconsistency_is_reported_as_warning():
    issues = validate_fact_set([_fact("10", unit="USD"), _fact("10", unit="shares")])
    assert any(issue.code == "unit_currency_inconsistency" and issue.severity == "warning" for issue in issues)


def test_outliers_are_flagged_but_not_deleted():
    facts = [_fact(str(value), period_end=f"202{index}-12-31") for index, value in enumerate([10, 11, 9, 10, 12, 10000])]
    issues = validate_fact_set(facts)
    assert any(issue.code == "statistical_outlier_review" for issue in issues)
    assert len(facts) == 6


def test_period_overlap_is_detected_for_duration_facts():
    first = _fact("10", period_end="2024-06-30")
    second = FinancialFact(
        company_id="0000000001", company_name="Example", metric_name="revenue", metric_value=Decimal("6"),
        currency="USD", unit="USD", period_kind="duration", period_type="quarterly",
        period_start=date(2024, 4, 1), period_end=date(2024, 9, 30),
        provenance=Provenance.now("test-source", external_record_id="period-2"),
    )
    issues = validate_period_sequence([first, second])
    assert any(issue.code == "period_overlap" for issue in issues)


def test_balance_sheet_fact_check_skips_incomparable_units():
    base = _fact("100", metric="assets")
    liabilities = FinancialFact(
        company_id=base.company_id, company_name=base.company_name, metric_name="liabilities",
        metric_value=Decimal("50"), currency="USD", unit="USD", period_kind="duration",
        period_type="annual", period_start=base.period_start, period_end=base.period_end,
        provenance=Provenance.now("test-source"),
    )
    equity = FinancialFact(
        company_id=base.company_id, company_name=base.company_name, metric_name="stockholders_equity",
        metric_value=Decimal("50"), currency="SAR", unit="SAR", period_kind="duration",
        period_type="annual", period_start=base.period_start, period_end=base.period_end,
        provenance=Provenance.now("test-source"),
    )
    issue = check_balance_sheet_facts([base, liabilities, equity])
    assert issue and issue.code == "balance_sheet_inputs_not_comparable"


def test_period_gap_is_reported_without_filling_missing_values():
    first = _fact("10", period_end="2023-12-31")
    second = _fact("12", period_end="2025-12-31")
    issues = validate_period_sequence([first, second])
    assert any(issue.code == "missing_period_coverage" for issue in issues)


def test_quality_policy_loads_safe_warning_only_defaults(project_root: Path):
    policy = load_quality_policy(project_root)
    assert policy["outlier_review"]["automatic_removal"] is False
    assert policy["period_coverage"]["forward_fill"] is False
    assert policy["balance_sheet"]["default_tolerance_in_reported_base_units"] == "0"
