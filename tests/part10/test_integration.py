import json
from pathlib import Path

from finsight.evaluation.datasets import EvaluationDatasetRegistry
from finsight.evaluation.contracts import EvaluationCase, EvaluationObservation
from finsight.evaluation.rag import evaluate_rag_case
from finsight.monitoring.adapters import monitoring_events_from_agent_response


def test_packaged_synthetic_golden_dataset_is_valid():
    root = Path(__file__).resolve().parents[2]
    path = root / "datasets" / "evaluation" / "golden_cases.synthetic.json"
    dataset, digest = EvaluationDatasetRegistry().load(path)
    assert dataset.dataset_id == "finsight-part10-smoke-golden"
    assert len(dataset.cases) == 9
    assert len(digest) == 64


def test_packaged_policy_has_no_unapproved_numeric_thresholds():
    root = Path(__file__).resolve().parents[2]
    policy = json.loads((root / "config" / "evaluation" / "evaluation_policy.json").read_text(encoding="utf-8"))
    assert policy["minimum_metrics"] == {}
    assert policy["maximum_metrics"] == {}
    assert policy["regression_tolerances"] == {}


def test_rag_evaluator_reuses_part08_metric_contract():
    case = EvaluationCase(case_id="r1", task_category="retrieval", dataset_version="1", expected_chunk_ids=["a", "b"])
    observation = EvaluationObservation(retrieved_chunk_ids=["x", "b"], cited_chunk_ids=["b"])
    result = evaluate_rag_case(case, observation)
    assert result["metrics"]["rag.recall_at_returned"] == 0.5
    assert result["metrics"]["rag.mrr"] == 0.5


def test_part09_tool_events_adapt_to_privacy_bounded_monitoring_events():
    events = monitoring_events_from_agent_response({
        "run_id": "run-123",
        "question": "do not capture this question",
        "report": {"answer": "do not capture this answer"},
        "tool_events": [{"tool_name": "calculate_risk_metrics", "agent_name": "risk",
                         "permission": "compute", "status": "succeeded", "elapsed_ms": 42,
                         "input_sha256": "a" * 64, "output_sha256": "b" * 64}],
    })
    assert len(events) == 1
    event = events[0]
    assert event.correlation_id == "run-123"
    assert event.operation == "calculate_risk_metrics"
    assert "question" not in event.model_dump()
    assert "answer" not in event.model_dump()


def test_policy_agent_tool_allowlist_matches_part09_adapter_contract():
    root = Path(__file__).resolve().parents[2]
    policy = json.loads((root / "config" / "evaluation" / "evaluation_policy.json").read_text(encoding="utf-8"))
    assert policy["agent_tool_allowlist_version"] == "part09-v1"
    assert policy["agent_tool_allowlist"]["search_documents"] == {
        "agents": ["financial_research"], "permission": "read_only"
    }
