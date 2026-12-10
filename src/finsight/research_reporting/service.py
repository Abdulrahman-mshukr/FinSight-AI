from __future__ import annotations

from typing import Any

from .claims import ClaimValidator
from .composer import ReportComposer
from .contracts import (
    EvidenceBundle,
    FinancialFactPack,
    LLMOpsReferences,
    ReportArtifact,
    ReportDraft,
    ResearchRequest,
    ResearchScopePolicy,
)
from .evidence import EvidenceBuilder
from .facts import FactPackBuilder
from .llmops_adapter import Part11LLMOpsAdapter
from .request_manager import ResearchRequestManager


class ResearchReportingService:
    """Coordinates request gating, evidence/fact validation and deterministic report assembly.

    This service never starts Part 09 agents, never calls a provider, and never opens a
    database. Callers explicitly supply a Part 09 result, a Part 08 service, facts and draft.
    """

    def __init__(self, scope_policy: ResearchScopePolicy, *, trace_recorder: Any | None = None) -> None:
        self.scope_policy = scope_policy
        self.trace_recorder = trace_recorder
        self.evidence_builder = EvidenceBuilder()

    def validate_request(self, request: ResearchRequest | dict) -> ResearchRequest:
        return ResearchRequestManager.validate(request, self.scope_policy)

    def retrieve_evidence(
        self, request: ResearchRequest | dict, rag_service: Any, *, allow_embedding_inference: bool = False,
    ) -> EvidenceBundle:
        validated = self.validate_request(request)
        query = f"{validated.subject} {validated.report_type}"
        if validated.period_start:
            query += f" from {validated.period_start.isoformat()}"
        if validated.period_end:
            query += f" to {validated.period_end.isoformat()}"
        company_ids = list(validated.comparison_company_ids)
        if validated.company_id:
            company_ids = [validated.company_id]
        if not company_ids:
            return self.evidence_builder.build(
                query, rag_service, self.scope_policy, allow_embedding_inference=allow_embedding_inference,
            )

        # Part 08 supports exact company_id filtering, not an IN-list. Retrieve each
        # explicitly authorised company separately, then merge the evidence deterministically.
        bundles = [
            self.evidence_builder.build(
                query, rag_service, self.scope_policy, metadata_filters={"company_id": company_id},
                allow_embedding_inference=allow_embedding_inference,
            )
            for company_id in company_ids
        ]
        evidence_by_id = {}
        excluded_ids = []
        warnings = []
        for bundle in bundles:
            for item in bundle.evidence:
                evidence_by_id.setdefault(item.evidence_id, item)
            excluded_ids.extend(bundle.excluded_injection_ids)
            warnings.extend(bundle.warnings)
        evidence = list(evidence_by_id.values())[: self.scope_policy.max_evidence_items]
        retrieved_company_ids = {item.company_id for item in evidence if item.company_id}
        missing_company_ids = set(company_ids) - retrieved_company_ids
        if missing_company_ids:
            warnings.append("MISSING_COMPARISON_COMPANY_EVIDENCE")
        return EvidenceBundle(
            query=query, evidence=evidence,
            excluded_injection_ids=list(dict.fromkeys(excluded_ids)),
            warnings=sorted(set(warnings)),
        )

    def build_fact_pack(
        self,
        facts: list[dict[str, Any]],
        calculations: list[dict[str, Any]],
        evidence: EvidenceBundle,
    ) -> FinancialFactPack:
        return FactPackBuilder.build(facts, calculations, evidence)

    def create_report(
        self,
        request: ResearchRequest | dict,
        draft: ReportDraft | dict,
        evidence: EvidenceBundle,
        fact_pack: FinancialFactPack,
        *,
        agent_names: list[str] | None = None,
        llmops: LLMOpsReferences | None = None,
        additional_limitations: list[str] | None = None,
    ) -> ReportArtifact:
        validated_request = self.validate_request(request)
        validated_draft = draft if isinstance(draft, ReportDraft) else ReportDraft.model_validate(draft)
        validated_evidence = evidence if isinstance(evidence, EvidenceBundle) else EvidenceBundle.model_validate(evidence)
        validated_facts = fact_pack if isinstance(fact_pack, FinancialFactPack) else FinancialFactPack.model_validate(fact_pack)
        evidence_ids = {item.evidence_id for item in validated_evidence.evidence}
        validated_facts = FactPackBuilder.build(validated_facts.facts, validated_facts.calculations, validated_evidence)
        if any(item.source_id not in set(self.scope_policy.approved_source_ids) for item in validated_evidence.evidence):
            raise ValueError("evidence bundle includes a source outside the approved source allowlist")
        if any(item.is_synthetic for item in validated_evidence.evidence) and not self.scope_policy.allow_synthetic_test_data:
            raise ValueError("synthetic evidence is not enabled by the active scope policy")
        if any(set(fact.evidence_ids) - evidence_ids for fact in validated_facts.facts):
            raise ValueError("fact pack contains evidence references outside this report evidence bundle")

        target_company_ids = set(validated_request.comparison_company_ids)
        if validated_request.company_id:
            target_company_ids = {validated_request.company_id}
        if target_company_ids:
            evidence_by_id = {item.evidence_id: item for item in validated_evidence.evidence}
            for item in validated_evidence.evidence:
                if item.company_id not in target_company_ids:
                    raise ValueError("evidence is missing a matching company_id or belongs to a company outside the request scope")
            calculations_by_id = {item.calculation_id: item for item in validated_facts.calculations}
            for fact in validated_facts.facts:
                calculation = calculations_by_id.get(fact.calculation_id) if fact.calculation_id else None
                fact_company_id = fact.company_id or (calculation.company_id if calculation else None)
                if validated_request.report_type == "comparative_financial" and fact_company_id not in target_company_ids:
                    raise ValueError("comparative financial facts require an explicitly approved company_id")
                if fact_company_id and fact_company_id not in target_company_ids:
                    raise ValueError("financial fact company_id is outside the request scope")
                if fact.company_id and calculation and calculation.company_id and fact.company_id != calculation.company_id:
                    raise ValueError("financial fact and calculation company_id values do not match")
                expected_company = fact_company_id or validated_request.company_id
                if expected_company:
                    for evidence_id in fact.evidence_ids:
                        evidence_item = evidence_by_id[evidence_id]
                        if evidence_item.company_id != expected_company:
                            raise ValueError("financial fact evidence belongs to a different company")
        validated_claims = ClaimValidator.validate(validated_draft.claims, validated_evidence, validated_facts)
        report = ReportComposer.compose(
            validated_request, validated_draft, validated_facts, validated_evidence, validated_claims,
            agent_names=agent_names, llmops=llmops, additional_limitations=additional_limitations,
        )
        Part11LLMOpsAdapter.record_metadata_trace(self.trace_recorder, report)
        return report
