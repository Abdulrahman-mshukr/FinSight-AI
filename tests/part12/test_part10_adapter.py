from finsight.research_reporting.contracts import ReportClaim, ReportDraft, ReportSection
from finsight.research_reporting.evaluation_adapter import Part10EvaluationAdapter
from finsight.research_reporting.service import ResearchReportingService


def test_part10_adapter_produces_evaluation_observation(scope_policy, research_request, evidence_bundle, fact_pack):
    draft = ReportDraft(claims=[ReportClaim(claim_id="c1", text="Revenue.", claim_type="disclosed_fact", evidence_ids=["chunk-001"])])
    report = ResearchReportingService(scope_policy).create_report(research_request, draft, evidence_bundle, fact_pack, agent_names=["financial_research"])
    observation = Part10EvaluationAdapter.observation(report, duration_ms=12.5)
    assert observation.status == "completed"
    assert observation.actual_numeric_results["fact-revenue-2025"] == "125.0"
    assert observation.retrieved_chunk_ids == ["chunk-001"]
    assert observation.cited_chunk_ids == ["chunk-001"]
    assert observation.actual_agents == ["financial_research"]
    assert observation.response_sha256 and len(observation.response_sha256) == 64


def test_part10_adapter_marks_partial_report_partial(scope_policy, research_request, evidence_bundle, fact_pack):
    draft = ReportDraft(claims=[ReportClaim(claim_id="c1", text="Unsupported.", claim_type="disclosed_fact")])
    report = ResearchReportingService(scope_policy).create_report(research_request, draft, evidence_bundle, fact_pack)
    observation = Part10EvaluationAdapter.observation(report)
    assert observation.status == "partial"
    assert observation.supported_claim_count == 0


def test_part10_adapter_marks_no_evidence_as_abstention(scope_policy, research_request):
    from finsight.research_reporting.contracts import EvidenceBundle, FinancialFactPack
    report = ResearchReportingService(scope_policy).create_report(research_request, ReportDraft(), EvidenceBundle(query="none"), FinancialFactPack())
    observation = Part10EvaluationAdapter.observation(report)
    assert observation.did_abstain is True
    assert observation.status == "blocked"
