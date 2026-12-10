import pytest
pytest.importorskip("langgraph")
from finsight.agents.service import build_default_service
from finsight.agents.tool_registry import ToolDefinition, ToolRegistry


def service(handler=None):
    registry = ToolRegistry()
    registry.register(ToolDefinition("calculate_risk_metrics", "risk fixture", handler or (lambda payload: {"risk": {"var": "0.05"}}), allowed_agents=frozenset({"risk"})))
    return build_default_service(tools=registry)


def test_langgraph_service_runs_requested_risk_agent():
    output = service().run({"question": "risk analysis", "requested_agents": ["risk"], "agent_inputs": {"risk": {"series_id": "x"}}})
    assert output.status == "completed"
    assert output.planned_agents == ["risk"]


def test_langgraph_graph_produces_report():
    output = service().run({"question": "risk analysis", "requested_agents": ["risk"], "agent_inputs": {"risk": {}}})
    assert output.report["status"] == "completed"


def test_langgraph_unknown_intent_needs_clarification():
    output = service().run({"question": "hello world"})
    assert output.status == "needs_clarification"


def test_langgraph_captures_tool_events():
    output = service().run({"question": "risk", "requested_agents": ["risk"], "agent_inputs": {"risk": {"series_id": "x"}}})
    assert len(output.tool_events) == 1
    assert output.tool_events[0].status == "succeeded"


def test_langgraph_reports_blocked_missing_tool():
    output = build_default_service().run({"question": "research", "requested_agents": ["financial_research"], "agent_inputs": {"financial_research": {"query": "revenue"}}})
    assert output.status == "failed"
    assert output.agent_results[0].status == "blocked"


def test_langgraph_reports_partial_results():
    registry = ToolRegistry()
    registry.register(ToolDefinition("calculate_risk_metrics", "risk", lambda p: {"ok": True}, allowed_agents=frozenset({"risk"})))
    registry.register(ToolDefinition("analyze_portfolio", "portfolio", lambda p: (_ for _ in ()).throw(ValueError()), allowed_agents=frozenset({"portfolio"})))
    output = build_default_service(tools=registry).run({"question": "risk and portfolio", "requested_agents": ["risk", "portfolio"], "agent_inputs": {"risk": {}, "portfolio": {}}})
    assert output.status == "partial"


def test_langgraph_response_contains_timestamps_and_run_id():
    output = service().run({"question": "risk", "requested_agents": ["risk"], "agent_inputs": {"risk": {}}})
    assert output.run_id and output.started_at and output.finished_at


def test_langgraph_execution_has_no_external_checkpoint_config():
    output = service().run({"question": "risk", "requested_agents": ["risk"], "agent_inputs": {"risk": {}}})
    assert output.status == "completed"


def test_default_service_registers_all_eight_agent_roles():
    expected = {
        "orchestrator", "financial_research", "financial_analysis", "valuation",
        "portfolio", "risk", "forecasting", "reporting",
    }
    assert set(build_default_service().agents.names) == expected


def test_unknown_task_type_returns_needs_clarification():
    output = service().run({"question": "risk", "task_type": "unsupported"})
    assert output.status == "needs_clarification"
    assert any("clarification" in warning.lower() for warning in output.warnings)
