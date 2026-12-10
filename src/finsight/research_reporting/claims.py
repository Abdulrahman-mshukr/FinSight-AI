from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from .contracts import (
    CalculationReference,
    EvidenceBundle,
    FinancialFactPack,
    ReportClaim,
    ValidatedClaim,
)


class ClaimValidator:
    """Checks explicit claim references. It does not perform semantic entailment."""

    @staticmethod
    def validate(
        claims: Iterable[ReportClaim | dict[str, Any]],
        evidence: EvidenceBundle,
        fact_pack: FinancialFactPack,
    ) -> list[ValidatedClaim]:
        evidence_ids = {item.evidence_id for item in evidence.evidence}
        calculation_ids = {item.calculation_id for item in fact_pack.calculations}
        fact_ids = {item.fact_id for item in fact_pack.facts}
        results: list[ValidatedClaim] = []
        for raw in claims:
            claim = raw if isinstance(raw, ReportClaim) else ReportClaim.model_validate(raw)
            reasons: list[str] = []
            unknown_evidence = set(claim.evidence_ids) - evidence_ids
            unknown_calculations = set(claim.calculation_ids) - calculation_ids
            if unknown_evidence:
                reasons.append("UNKNOWN_EVIDENCE_REFERENCE")
            if unknown_calculations:
                reasons.append("UNKNOWN_CALCULATION_REFERENCE")
            if claim.claim_type == "assumption":
                if not claim.assumption_basis:
                    reasons.append("ASSUMPTION_BASIS_REQUIRED")
            elif claim.claim_type == "calculated_result":
                if not claim.calculation_ids:
                    reasons.append("CALCULATION_REFERENCE_REQUIRED")
                elif not unknown_calculations:
                    referenced_calcs = [item for item in fact_pack.calculations if item.calculation_id in claim.calculation_ids]
                    input_ids = {fact_id for item in referenced_calcs for fact_id in item.input_fact_ids}
                    if input_ids and not input_ids.issubset(fact_ids):
                        reasons.append("CALCULATION_INPUT_FACT_MISSING")
            else:
                if not claim.evidence_ids:
                    reasons.append("EVIDENCE_REFERENCE_REQUIRED")
            if reasons:
                status = "unsupported" if claim.material else "review_required"
            else:
                status = "supported"
            results.append(ValidatedClaim(claim=claim, support_status=status, support_reasons=reasons))
        return results
