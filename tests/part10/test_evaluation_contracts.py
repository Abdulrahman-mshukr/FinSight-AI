import pytest
from pydantic import ValidationError

from finsight.evaluation.contracts import EvaluationCase, EvaluationDataset, EvaluationObservation, EvaluationReport


def test_evaluation_case_rejects_blank_id():
    with pytest.raises(ValidationError):
        EvaluationCase(case_id=" ", task_category="runtime", dataset_version="1")


def test_financial_case_requires_expected_values():
    with pytest.raises(ValidationError, match="expected_numeric_results"):
        EvaluationCase(case_id="x", task_category="financial", dataset_version="1")


def test_retrieval_case_requires_expected_chunk_ids():
    with pytest.raises(ValidationError, match="expected_chunk_ids"):
        EvaluationCase(case_id="x", task_category="retrieval", dataset_version="1")


def test_agent_case_requires_expected_agent_or_tool():
    with pytest.raises(ValidationError, match="expected_agents or expected_tools"):
        EvaluationCase(case_id="x", task_category="agent_workflow", dataset_version="1")


def test_identifier_lists_must_be_unique():
    with pytest.raises(ValidationError, match="unique"):
        EvaluationCase(case_id="x", task_category="retrieval", dataset_version="1", expected_chunk_ids=["a", "a"])


def test_dataset_rejects_duplicate_case_ids():
    case = EvaluationCase(case_id="x", task_category="runtime", dataset_version="1")
    with pytest.raises(ValidationError, match="unique"):
        EvaluationDataset(dataset_id="d", version="1", description="d", cases=[case, case])


def test_dataset_requires_case_version_match():
    case = EvaluationCase(case_id="x", task_category="runtime", dataset_version="2")
    with pytest.raises(ValidationError, match="must match"):
        EvaluationDataset(dataset_id="d", version="1", description="d", cases=[case])


def test_observation_rejects_supported_claims_over_total():
    with pytest.raises(ValidationError, match="may not exceed"):
        EvaluationObservation(claim_count=1, supported_claim_count=2)


def test_report_enforces_consistent_counts():
    with pytest.raises(ValidationError, match="must equal case_count"):
        EvaluationReport(dataset_id="d", dataset_version="1", dataset_sha256="0"*64,
                         started_at="x", finished_at="x", case_count=1, passed_cases=1,
                         failed_cases=0, outcomes=[])


def test_unknown_contract_fields_are_rejected():
    with pytest.raises(ValidationError):
        EvaluationObservation(unknown_raw_prompt="do not store this")


def test_observation_rejects_boolean_as_financial_number():
    with pytest.raises(ValidationError, match="numeric string or finite number"):
        EvaluationObservation(actual_numeric_results={"revenue": True})


def test_observation_rejects_non_finite_float_result():
    with pytest.raises(ValidationError, match="must be finite"):
        EvaluationObservation(actual_numeric_results={"revenue": float("nan")})
