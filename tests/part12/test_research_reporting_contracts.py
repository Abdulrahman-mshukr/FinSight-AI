from datetime import date
from decimal import Decimal

import pytest
from pydantic import ValidationError

from finsight.research_reporting.contracts import (
    FinancialFact, ResearchRequest, ResearchScopePolicy, ReportDraft, ReportSection, ReportClaim,
)


def test_research_request_defaults_to_british_english():
    request = ResearchRequest(report_type="executive_brief", subject="Market overview")
    assert request.locale == "en-GB"


def test_arabic_locale_is_accepted():
    request = ResearchRequest(report_type="executive_brief", subject="ملخص بحثي", locale="ar-SA")
    assert request.locale == "ar-SA"


@pytest.mark.parametrize("subject", ["", "   ", "All companies *", "A?B", "[A]"])
def test_invalid_or_wildcard_subject_rejected(subject):
    with pytest.raises(ValidationError):
        ResearchRequest(report_type="executive_brief", subject=subject)


def test_company_report_requires_explicit_company_id():
    with pytest.raises(ValidationError):
        ResearchRequest(report_type="company_research", subject="Example")


def test_period_end_must_not_precede_start():
    with pytest.raises(ValidationError):
        ResearchRequest(report_type="executive_brief", subject="Example", period_start=date(2025, 2, 1), period_end=date(2025, 1, 1))


def test_currency_requires_three_uppercase_letters():
    with pytest.raises(ValidationError):
        ResearchRequest(report_type="executive_brief", subject="Example", currency="gbp")


def test_duplicate_required_sections_rejected():
    with pytest.raises(ValidationError):
        ResearchRequest(report_type="executive_brief", subject="Example", required_sections=["Summary", "Summary"])


def test_financial_fact_rejects_binary_float():
    with pytest.raises(ValidationError):
        FinancialFact(fact_id="f1", metric_name="Revenue", value=10.5, period="FY2025", evidence_ids=["e1"])


def test_financial_fact_accepts_exact_decimal_string():
    fact = FinancialFact(fact_id="f1", metric_name="Revenue", value="10.50", period="FY2025", evidence_ids=["e1"])
    assert fact.value == Decimal("10.50")


def test_financial_fact_requires_provenance():
    with pytest.raises(ValidationError):
        FinancialFact(fact_id="f1", metric_name="Revenue", value="10", period="FY2025")


def test_scope_policy_rejects_wildcard_company_allowlist():
    with pytest.raises(ValidationError):
        ResearchScopePolicy(approved_company_ids=["*"])


def test_report_draft_rejects_unknown_claim_link():
    with pytest.raises(ValidationError):
        ReportDraft(sections=[ReportSection(section_id="s1", title="Overview", claim_ids=["c1"])])


def test_report_claim_rejects_duplicate_evidence_ids():
    with pytest.raises(ValidationError):
        ReportClaim(claim_id="c1", text="A claim", claim_type="disclosed_fact", evidence_ids=["e1", "e1"])


def test_comparative_financial_request_requires_two_explicit_companies():
    with pytest.raises(ValidationError):
        ResearchRequest(report_type="comparative_financial", subject="Company comparison", comparison_company_ids=["CO-1"])


def test_comparative_financial_request_rejects_wildcard_company_ids():
    with pytest.raises(ValidationError):
        ResearchRequest(
            report_type="comparative_financial", subject="Company comparison",
            comparison_company_ids=["CO-1", "*"],
        )
