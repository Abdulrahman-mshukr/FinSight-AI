import pytest

from finsight.research_reporting.contracts import ResearchRequest, ResearchScopePolicy
from finsight.research_reporting.exceptions import ResearchScopeError
from finsight.research_reporting.request_manager import ResearchRequestManager


def test_explicitly_approved_company_passes(scope_policy, research_request):
    assert ResearchRequestManager.validate(research_request, scope_policy).company_id == "SYNTH-001"


def test_empty_company_allowlist_blocks_company(scope_policy, research_request):
    policy = ResearchScopePolicy(approved_source_ids=["synthetic-demo"], allow_synthetic_test_data=True)
    with pytest.raises(ResearchScopeError):
        ResearchRequestManager.validate(research_request, policy)


def test_executive_brief_without_company_can_be_validated():
    request = ResearchRequest(report_type="executive_brief", subject="Macro overview")
    assert ResearchRequestManager.validate(request, ResearchScopePolicy()).request_id == request.request_id


def test_source_not_approved_is_blocked(scope_policy):
    with pytest.raises(ResearchScopeError):
        ResearchRequestManager.assert_source_approved("sec-edgar-candidate", scope_policy, is_synthetic=False)


def test_synthetic_source_requires_explicit_test_flag():
    policy = ResearchScopePolicy(approved_source_ids=["synthetic-demo"], allow_synthetic_test_data=False)
    with pytest.raises(ResearchScopeError):
        ResearchRequestManager.assert_source_approved("synthetic-demo", policy, is_synthetic=True)


def test_approved_non_synthetic_source_passes():
    policy = ResearchScopePolicy(approved_source_ids=["approved-source"])
    ResearchRequestManager.assert_source_approved("approved-source", policy, is_synthetic=False)


def test_all_comparison_companies_must_be_explicitly_approved():
    request = ResearchRequest(
        report_type="comparative_financial", subject="Peer comparison",
        comparison_company_ids=["CO-1", "CO-2"],
    )
    policy = ResearchScopePolicy(approved_company_ids=["CO-1"])
    with pytest.raises(ResearchScopeError):
        ResearchRequestManager.validate(request, policy)


def test_comparison_companies_pass_when_all_are_approved():
    request = ResearchRequest(
        report_type="comparative_financial", subject="Peer comparison",
        comparison_company_ids=["CO-1", "CO-2"],
    )
    policy = ResearchScopePolicy(approved_company_ids=["CO-1", "CO-2"])
    assert ResearchRequestManager.validate(request, policy).comparison_company_ids == ["CO-1", "CO-2"]
