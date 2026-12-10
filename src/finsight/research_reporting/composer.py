from __future__ import annotations

from .contracts import (
    EvidenceBundle,
    FinancialFactPack,
    LLMOpsReferences,
    ReportArtifact,
    ReportDraft,
    ReportStatus,
    ResearchRequest,
    ValidatedClaim,
)


_TITLES = {
    "en-GB": {
        "company_research": "Company Research Report",
        "financial_performance": "Financial Performance Report",
        "financial_statement_analysis": "Financial Statement Analysis",
        "valuation_dcf": "Valuation and DCF Report",
        "portfolio_analysis": "Portfolio Analysis Report",
        "risk_assessment": "Risk Assessment Report",
        "forecasting": "Forecasting Report",
        "comparative_financial": "Comparative Financial Report",
        "executive_brief": "Executive Research Brief",
    },
    "ar-SA": {
        "company_research": "تقرير بحث الشركة",
        "financial_performance": "تقرير الأداء المالي",
        "financial_statement_analysis": "تحليل القوائم المالية",
        "valuation_dcf": "تقرير التقييم والتدفقات النقدية المخصومة",
        "portfolio_analysis": "تقرير تحليل المحفظة",
        "risk_assessment": "تقرير تقييم المخاطر",
        "forecasting": "تقرير التوقعات المالية",
        "comparative_financial": "تقرير المقارنة المالية",
        "executive_brief": "موجز البحث التنفيذي",
    },
}


class ReportComposer:
    """Deterministic report assembler. Text synthesis is supplied by the caller."""

    @staticmethod
    def compose(
        request: ResearchRequest,
        draft: ReportDraft,
        fact_pack: FinancialFactPack,
        evidence: EvidenceBundle,
        claims: list[ValidatedClaim],
        *,
        agent_names: list[str] | None = None,
        llmops: LLMOpsReferences | None = None,
        additional_limitations: list[str] | None = None,
    ) -> ReportArtifact:
        unsupported_material = [item for item in claims if item.support_status == "unsupported" and item.claim.material]
        review_claims = [item for item in claims if item.support_status == "review_required"]
        no_evidence = not evidence.evidence
        unlinked_narrative = bool(draft.executive_summary.strip() and not draft.executive_summary_claim_ids) or any(
            bool(section.body.strip()) and not section.claim_ids for section in draft.sections
        )
        section_keys = {value for section in draft.sections for value in (section.section_id, section.title)}
        missing_required_sections = [name for name in request.required_sections if name not in section_keys]
        missing_comparison_evidence = "MISSING_COMPARISON_COMPANY_EVIDENCE" in evidence.warnings
        if no_evidence and not claims and not fact_pack.facts:
            status: ReportStatus = "blocked"
        elif unsupported_material or review_claims or no_evidence or unlinked_narrative or missing_required_sections or missing_comparison_evidence:
            status = "partial"
        else:
            status = "completed"

        limitations = list(draft.limitations)
        limitations.extend(additional_limitations or [])
        if no_evidence:
            limitations.append("No approved source evidence was available for this report.")
        if unsupported_material:
            limitations.append("One or more material claims are not supported by validated evidence or calculation references.")
        if review_claims:
            limitations.append("One or more non-material claims require human review.")
        if unlinked_narrative:
            limitations.append("One or more narrative passages are not linked to validated claim identifiers; human review is required.")
        if missing_required_sections:
            limitations.append("Missing required report sections: " + ", ".join(missing_required_sections))
        if missing_comparison_evidence:
            limitations.append("One or more comparison companies have no approved retrieved evidence; comparative conclusions are incomplete.")
        if evidence.excluded_injection_ids:
            limitations.append("Evidence flagged for prompt injection was excluded from the report.")

        warnings = list(draft.warnings) + list(evidence.warnings)
        return ReportArtifact(
            request=request,
            status=status,
            title=f"{_TITLES[request.locale][request.report_type]} — {request.subject}",
            executive_summary=draft.executive_summary,
            executive_summary_claim_ids=draft.executive_summary_claim_ids,
            sections=draft.sections,
            facts=fact_pack.facts,
            claims=claims,
            citations=evidence.evidence,
            limitations=sorted(set(limitations)),
            warnings=sorted(set(warnings)),
            agent_names=agent_names or [],
            llmops=llmops or LLMOpsReferences(),
        )
