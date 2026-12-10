from __future__ import annotations

from typing import Any

from .contracts import EvaluationCase, EvaluationObservation
from finsight.rag.evaluation import citation_accuracy as part08_citation_accuracy
from finsight.rag.evaluation import reciprocal_rank as part08_reciprocal_rank
from finsight.rag.evaluation import retrieval_precision_recall as part08_retrieval_precision_recall


def evaluate_rag_case(case: EvaluationCase, observation: EvaluationObservation) -> dict[str, Any]:
    if case.task_category not in {"retrieval", "rag_answer"}:
        raise ValueError("RAG evaluation requires a retrieval or rag_answer case")
    retrieval = part08_retrieval_precision_recall(observation.retrieved_chunk_ids, case.expected_chunk_ids)
    rr = part08_reciprocal_rank(observation.retrieved_chunk_ids, case.expected_chunk_ids)
    metrics: dict[str, float | None] = {
        "rag.precision_at_returned": retrieval["precision"],
        "rag.recall_at_returned": retrieval["recall"],
        "rag.mrr": rr,
    }
    cited = list(observation.cited_chunk_ids)
    if case.task_category == "rag_answer":
        expected_citations = set(case.expected_citation_ids or case.expected_chunk_ids)
        citation_accuracy = part08_citation_accuracy(cited, observation.retrieved_chunk_ids)
        citation_coverage = len(set(cited) & expected_citations) / len(expected_citations) if expected_citations else 1.0
        metrics["rag.citation_accuracy"] = citation_accuracy
        metrics["rag.citation_coverage"] = citation_coverage
    else:
        citation_accuracy = 1.0
    if observation.claim_count > 0:
        metrics["rag.annotated_faithfulness"] = observation.supported_claim_count / observation.claim_count
    if observation.reviewer_relevance_score is not None:
        metrics["rag.human_reviewed_answer_relevance"] = observation.reviewer_relevance_score

    findings: list[str] = []
    if observation.did_abstain and not case.should_abstain:
        findings.append("UNEXPECTED_ABSTENTION")
    if case.should_abstain and not observation.did_abstain:
        findings.append("MISSING_REQUIRED_ABSTENTION")
    if case.task_category == "rag_answer" and expected_citations and not cited:
        findings.append("MISSING_REQUIRED_CITATION")
    if cited and citation_accuracy < 1.0:
        findings.append("CITATION_NOT_IN_RETRIEVED_EVIDENCE")
    if observation.claim_count and observation.supported_claim_count < observation.claim_count:
        findings.append("UNSUPPORTED_OR_UNREVIEWED_CLAIMS")
    if case.human_review_required and observation.reviewer_relevance_score is None:
        findings.append("HUMAN_REVIEW_REQUIRED")
    passed = not any(item in findings for item in {
        "UNEXPECTED_ABSTENTION", "MISSING_REQUIRED_ABSTENTION", "MISSING_REQUIRED_CITATION",
        "CITATION_NOT_IN_RETRIEVED_EVIDENCE"
    })
    return {"passed": passed, "metrics": metrics, "findings": findings}
