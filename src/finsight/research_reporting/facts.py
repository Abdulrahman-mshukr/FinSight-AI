from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from .contracts import CalculationReference, EvidenceBundle, FinancialFact, FinancialFactPack
from .exceptions import ClaimValidationError


class FactPackBuilder:
    """Validates caller-supplied facts and calculation provenance; performs no calculations."""

    @staticmethod
    def build(
        facts: Iterable[FinancialFact | dict[str, Any]],
        calculations: Iterable[CalculationReference | dict[str, Any]],
        evidence: EvidenceBundle,
    ) -> FinancialFactPack:
        pack = FinancialFactPack(
            facts=[item if isinstance(item, FinancialFact) else FinancialFact.model_validate(item) for item in facts],
            calculations=[item if isinstance(item, CalculationReference) else CalculationReference.model_validate(item)
                          for item in calculations],
        )
        evidence_ids = {item.evidence_id for item in evidence.evidence}
        calculation_ids = {item.calculation_id for item in pack.calculations}
        fact_ids = {item.fact_id for item in pack.facts}
        for fact in pack.facts:
            unknown_evidence = set(fact.evidence_ids) - evidence_ids
            if unknown_evidence:
                raise ClaimValidationError("financial fact references evidence outside the approved evidence bundle")
            if fact.calculation_id and fact.calculation_id not in calculation_ids:
                raise ClaimValidationError("financial fact references an unknown calculation")
        for calculation in pack.calculations:
            if set(calculation.input_fact_ids) - fact_ids:
                raise ClaimValidationError("calculation references an unknown input fact")
        return pack
