from finsight.evaluation.agents import evaluate_agent_case
from finsight.evaluation.adapters import observation_from_agent_run
from finsight.evaluation.contracts import EvaluationCase, EvaluationObservation


def _case():
    return EvaluationCase(case_id="a", task_category="agent_workflow", dataset_version="1",
                          expected_agents=["financial_analysis"], expected_tools=["analyze_financials"])


def test_agent_task_success():
    result = evaluate_agent_case(_case(), EvaluationObservation(
        actual_agents=["financial_analysis"], actual_tools=["analyze_financials"], status="completed"
    ))
    assert result["passed"] is True
    assert result["metrics"]["agents.task_success_rate"] == 1.0


def test_missing_agent_fails_routing():
    result = evaluate_agent_case(_case(), EvaluationObservation(actual_tools=["analyze_financials"]))
    assert result["passed"] is False
    assert "EXPECTED_AGENT_NOT_RUN" in result["findings"]


def test_missing_tool_fails_selection():
    result = evaluate_agent_case(_case(), EvaluationObservation(actual_agents=["financial_analysis"]))
    assert "EXPECTED_TOOL_NOT_USED" in result["findings"]


def test_failed_tool_event_fails_task():
    result = evaluate_agent_case(_case(), EvaluationObservation(
        actual_agents=["financial_analysis"], actual_tools=["analyze_financials"],
        tool_events=[{"status": "failed"}]
    ))
    assert "TOOL_EVENT_FAILURE" in result["findings"]


def test_partial_workflow_fails_task():
    result = evaluate_agent_case(_case(), EvaluationObservation(
        status="partial", actual_agents=["financial_analysis"], actual_tools=["analyze_financials"]
    ))
    assert "WORKFLOW_NOT_COMPLETED" in result["findings"]


def test_part09_agent_response_adapter_maps_events_without_answer_text():
    observed = observation_from_agent_run({
        "run_id": "r1", "status": "completed", "question": "private question",
        "report": {"answer": "private answer"},
        "agent_results": [{"agent_name": "financial_analysis"}],
        "tool_events": [{"tool_name": "analyze_financials", "status": "succeeded"}],
    })
    assert observed.actual_agents == ["financial_analysis"]
    assert observed.actual_tools == ["analyze_financials"]
    assert not hasattr(observed, "question")
    assert not hasattr(observed, "report")
