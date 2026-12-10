from finsight.llmops.integration import agent_run_metadata, evaluation_report_metadata


def test_agent_response_adapter_keeps_operational_metadata_only():
    raw = {"run_id": "run-1", "status": "completed", "duration_ms": 12,
           "question": "private question", "response": "private answer",
           "agent_results": [{"agent_name": "risk"}],
           "tool_events": [{"status": "succeeded"}, {"status": "failed"}], "retry_count": 1}
    result = agent_run_metadata(raw)
    assert result["agent_count"] == 1 and result["tool_event_count"] == 2
    assert "question" not in result and "response" not in result


def test_agent_metadata_counts_failures():
    result = agent_run_metadata({"agent_results": [], "tool_events": [{"status": "blocked"}]})
    assert result["failed_tool_event_count"] == 1


def test_evaluation_report_adapter_is_summary_only():
    report = {"dataset_id": "golden", "dataset_version": "v1", "case_count": 4,
              "passed_cases": 3, "failed_cases": 1, "metrics": {"accuracy": 0.75},
              "findings": ["one"], "outcomes": [{"answer": "must not copy"}]}
    result = evaluation_report_metadata(report)
    assert result["case_count"] == 4 and result["findings_count"] == 1
    assert "outcomes" not in result and "answer" not in result


def test_evaluation_metadata_preserves_numeric_metrics():
    result = evaluation_report_metadata({"metrics": {"latency": 42, "coverage": 0.5}})
    assert result["metrics"] == {"latency": 42.0, "coverage": 0.5}
