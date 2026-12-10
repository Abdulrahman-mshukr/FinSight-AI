import pytest

from finsight.research_reporting.contracts import (
    EvidenceBundle, FinancialFactPack, ReportClaim, ReportDraft, ReportSection, ResearchRequest,
)
from finsight.research_reporting.exceptions import EvidenceInferencePermissionError, ResearchScopeError
from finsight.research_reporting.service import ResearchReportingService


def test_create_report_completed_when_material_claims_are_supported(scope_policy, research_request, evidence_bundle, fact_pack):
    service = ResearchReportingService(scope_policy)
    draft = ReportDraft(
        executive_summary="Revenue was 125.0 million GBP in the synthetic example.",
        executive_summary_claim_ids=["c1"],
        sections=[ReportSection(section_id="overview", title="Overview", body="A source-grounded summary.", claim_ids=["c1"])],
        claims=[ReportClaim(claim_id="c1", text="Revenue was 125.0 million GBP.", claim_type="disclosed_fact", evidence_ids=["chunk-001"])],
    )
    report = service.create_report(research_request, draft, evidence_bundle, fact_pack)
    assert report.status == "completed"
    assert len(report.citations) == 1


def test_create_report_partial_when_material_claim_unsupported(scope_policy, research_request, evidence_bundle, fact_pack):
    service = ResearchReportingService(scope_policy)
    draft = ReportDraft(claims=[ReportClaim(claim_id="c1", text="Unsupported claim.", claim_type="disclosed_fact")])
    report = service.create_report(research_request, draft, evidence_bundle, fact_pack)
    assert report.status == "partial"
    assert "unsupported" in report.claims[0].support_status


def test_create_report_blocked_when_no_evidence_or_facts(scope_policy, research_request):
    service = ResearchReportingService(scope_policy)
    report = service.create_report(research_request, ReportDraft(), EvidenceBundle(query="empty"), FinancialFactPack())
    assert report.status == "blocked"


def test_service_blocks_company_not_approved(research_request, evidence_bundle, fact_pack):
    service = ResearchReportingService(scope_policy=__import__("finsight.research_reporting.contracts", fromlist=["ResearchScopePolicy"]).ResearchScopePolicy())
    with pytest.raises(ResearchScopeError):
        service.create_report(research_request, ReportDraft(), evidence_bundle, fact_pack)


def test_service_blocks_synthetic_evidence_when_policy_disallows(scope_policy, research_request, evidence_bundle, fact_pack):
    from finsight.research_reporting.contracts import ResearchScopePolicy
    policy = ResearchScopePolicy(approved_company_ids=["SYNTH-001"], approved_source_ids=["synthetic-demo"])
    with pytest.raises(ValueError):
        ResearchReportingService(policy).create_report(research_request, ReportDraft(), evidence_bundle, fact_pack)


def test_service_rejects_fact_evidence_not_in_bundle(scope_policy, research_request, sample_fact):
    from finsight.research_reporting.contracts import EvidenceBundle, FinancialFactPack, FinancialFact
    from finsight.research_reporting.exceptions import ClaimValidationError
    bad_fact = FinancialFact(fact_id="bad", metric_name="Revenue", value="1", period="FY2025", evidence_ids=["missing"])
    with pytest.raises(ClaimValidationError):
        ResearchReportingService(scope_policy).create_report(
            research_request, ReportDraft(), EvidenceBundle(query="q"), FinancialFactPack(facts=[bad_fact]),
        )


def test_retrieve_evidence_builds_period_scoped_query(scope_policy, research_request, fake_rag_service):
    service = ResearchReportingService(scope_policy)
    with pytest.raises(EvidenceInferencePermissionError):
        service.retrieve_evidence(research_request, fake_rag_service)
    assert fake_rag_service.calls == []
    bundle = service.retrieve_evidence(research_request, fake_rag_service, allow_embedding_inference=True)
    query, filters = fake_rag_service.calls[0]
    assert "2025-01-01" in query and "2025-12-31" in query
    assert filters == {"company_id": "SYNTH-001"}


def test_service_does_not_start_agent_or_provider_calls(scope_policy):
    service = ResearchReportingService(scope_policy)
    assert not hasattr(service, "agent_service")
    assert not hasattr(service, "provider")


def test_report_is_partial_when_required_sections_are_missing(scope_policy, evidence_bundle, fact_pack):
    from finsight.research_reporting.contracts import ResearchRequest
    request = ResearchRequest(
        report_type="executive_brief", subject="Synthetic overview", required_sections=["risks", "conclusion"],
    )
    report = ResearchReportingService(scope_policy).create_report(request, ReportDraft(), evidence_bundle, fact_pack)
    assert report.status == "partial"
    assert any("Missing required report sections" in item for item in report.limitations)


def test_unlinked_narrative_forces_partial_status(scope_policy, research_request, evidence_bundle, fact_pack):
    draft = ReportDraft(executive_summary="Unlinked narrative text.")
    report = ResearchReportingService(scope_policy).create_report(research_request, draft, evidence_bundle, fact_pack)
    assert report.status == "partial"
    assert any("not linked to validated claim identifiers" in item for item in report.limitations)


def test_service_rejects_evidence_for_a_different_company(scope_policy, research_request, fact_pack):
    from finsight.research_reporting.contracts import EvidenceBundle, EvidenceReference
    from hashlib import sha256
    wrong_company_evidence = EvidenceBundle(evidence=[EvidenceReference(
        evidence_id="wrong-chunk", source_id="synthetic-demo", company_id="OTHER-CO",
        document_id="doc-other", document_title="Other company report",
        file_sha256=sha256(b"other").hexdigest(), page_number=1, quoted_span="Other-company figure.",
        is_synthetic=True,
    )], query="wrong company")
    from finsight.research_reporting.exceptions import ClaimValidationError
    # The existing fact pack references chunk-001, so use an empty pack to isolate the company gate.
    with pytest.raises(ValueError, match="outside the request scope"):
        ResearchReportingService(scope_policy).create_report(
            research_request, ReportDraft(), wrong_company_evidence, FinancialFactPack(),
        )


def test_comparison_retrieval_marks_missing_company_evidence_partial(scope_policy, fake_rag_service):
    from finsight.research_reporting.contracts import ResearchRequest, ReportDraft, FinancialFactPack
    request = ResearchRequest(
        report_type="comparative_financial", subject="Peer comparison",
        comparison_company_ids=["SYNTH-001", "SYNTH-002"],
    )
    policy = scope_policy.model_copy(update={"approved_company_ids": ["SYNTH-001", "SYNTH-002"]})
    service = ResearchReportingService(policy)
    evidence = service.retrieve_evidence(request, fake_rag_service, allow_embedding_inference=True)
    assert [filters for _, filters in fake_rag_service.calls] == [
        {"company_id": "SYNTH-001"}, {"company_id": "SYNTH-002"},
    ]
    assert "MISSING_COMPARISON_COMPANY_EVIDENCE" in evidence.warnings
    report = service.create_report(request, ReportDraft(), evidence, FinancialFactPack())
    assert report.status == "partial"
