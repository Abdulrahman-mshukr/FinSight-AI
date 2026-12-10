from __future__ import annotations

import hashlib
import json
from typing import Any

from finsight.evaluation.contracts import CaseEvaluation, EvaluationCase, EvaluationObservation
from finsight.evaluation.runner import evaluate_case

from .contracts import ReportArtifact


class Part10EvaluationAdapter:
    """Maps a Part 12 artifact into the existing Part 10 transient observation contract."""

    @staticmethod
    def observation(report: ReportArtifact, *, duration_ms: float = 0.0) -> EvaluationObservation:
        actual_values = {fact.fact_id: format(fact.value, "f") for fact in report.facts}
        units = {fact.fact_id: fact.unit for fact in report.facts if fact.unit}
        periods = {fact.fact_id: fact.period for fact in report.facts}
        retrieved_ids = [item.evidence_id for item in report.citations]
        cited_ids = sorted({
            identifier
            for identifier in (
                [ref for claim in report.claims for ref in claim.claim.evidence_ids]
                + [ref for fact in report.facts for ref in fact.evidence_ids]
            )
        })
        supported = sum(1 for item in report.claims if item.support_status == "supported")
        did_abstain = report.status == "blocked"
        status = {"completed": "completed", "partial": "partial", "blocked": "blocked"}[report.status]
        canonical = json.dumps(report.model_dump(mode="json"), ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
        return EvaluationObservation(
            status=status,
            actual_numeric_results=actual_values,
            actual_units=units,
            actual_periods=periods,
            retrieved_chunk_ids=retrieved_ids,
            cited_chunk_ids=cited_ids,
            actual_agents=report.agent_names,
            did_abstain=did_abstain,
            claim_count=len(report.claims),
            supported_claim_count=supported,
            duration_ms=duration_ms,
            response_sha256=digest,
        )

    @classmethod
    def evaluate_case(
        cls, report: ReportArtifact, case: EvaluationCase, *, duration_ms: float = 0.0,
        agent_tool_allowlist: dict | None = None,
    ) -> CaseEvaluation:
        observation = cls.observation(report, duration_ms=duration_ms)
        return evaluate_case(case, observation, duration_ms, agent_tool_allowlist=agent_tool_allowlist)
