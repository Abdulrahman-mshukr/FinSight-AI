from finsight.evaluation.contracts import EvaluationCase, EvaluationObservation
from finsight.evaluation.rag import evaluate_rag_case


def _case(**kwargs):
    base = dict(case_id="r", task_category="rag_answer", dataset_version="1", expected_chunk_ids=["a"], expected_citation_ids=["a"])
    base.update(kwargs)
    return EvaluationCase(**base)


def test_rag_retrieval_and_citation_pass():
    result = evaluate_rag_case(_case(), EvaluationObservation(retrieved_chunk_ids=["a"], cited_chunk_ids=["a"]))
    assert result["passed"] is True
    assert result["metrics"]["rag.mrr"] == 1.0
    assert result["metrics"]["rag.citation_accuracy"] == 1.0


def test_citation_not_in_retrieval_fails():
    result = evaluate_rag_case(_case(), EvaluationObservation(retrieved_chunk_ids=["a"], cited_chunk_ids=["x"]))
    assert result["passed"] is False
    assert "CITATION_NOT_IN_RETRIEVED_EVIDENCE" in result["findings"]


def test_missing_required_abstention_is_detected():
    case = _case(should_abstain=True)
    result = evaluate_rag_case(case, EvaluationObservation(retrieved_chunk_ids=["a"], did_abstain=False))
    assert "MISSING_REQUIRED_ABSTENTION" in result["findings"]


def test_unexpected_abstention_is_detected():
    result = evaluate_rag_case(_case(), EvaluationObservation(retrieved_chunk_ids=["a"], did_abstain=True))
    assert "UNEXPECTED_ABSTENTION" in result["findings"]


def test_faithfulness_only_from_explicit_claim_annotations():
    result = evaluate_rag_case(_case(), EvaluationObservation(
        retrieved_chunk_ids=["a"], cited_chunk_ids=["a"], claim_count=4, supported_claim_count=3
    ))
    assert result["metrics"]["rag.annotated_faithfulness"] == 0.75
    assert "UNSUPPORTED_OR_UNREVIEWED_CLAIMS" in result["findings"]


def test_answer_relevance_only_when_human_score_present():
    result = evaluate_rag_case(_case(), EvaluationObservation(
        retrieved_chunk_ids=["a"], cited_chunk_ids=["a"], reviewer_relevance_score=0.9
    ))
    assert result["metrics"]["rag.human_reviewed_answer_relevance"] == 0.9


def test_human_review_requirement_is_not_silently_passed():
    result = evaluate_rag_case(_case(human_review_required=True), EvaluationObservation(retrieved_chunk_ids=["a"]))
    assert "HUMAN_REVIEW_REQUIRED" in result["findings"]


def test_retrieval_only_case_is_supported():
    case = _case(task_category="retrieval")
    result = evaluate_rag_case(case, EvaluationObservation(retrieved_chunk_ids=["a"]))
    assert result["passed"] is True
    assert "rag.citation_accuracy" not in result["metrics"]


def test_missing_citation_fails_rag_answer_case():
    result = evaluate_rag_case(_case(), EvaluationObservation(retrieved_chunk_ids=["a"], cited_chunk_ids=[]))
    assert result["passed"] is False
    assert "MISSING_REQUIRED_CITATION" in result["findings"]
