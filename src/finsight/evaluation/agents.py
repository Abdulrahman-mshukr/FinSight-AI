from __future__ import annotations

from .contracts import EvaluationCase, EvaluationObservation


def evaluate_agent_case(case: EvaluationCase, observation: EvaluationObservation) -> dict:
    if case.task_category != "agent_workflow":
        raise ValueError("agent evaluator requires an agent_workflow case")
    expected_agents = set(case.expected_agents)
    expected_tools = set(case.expected_tools)
    actual_agents = set(observation.actual_agents)
    actual_tools = set(observation.actual_tools)
    agent_coverage = len(expected_agents & actual_agents) / len(expected_agents) if expected_agents else 1.0
    tool_coverage = len(expected_tools & actual_tools) / len(expected_tools) if expected_tools else 1.0
    failed_tools = sum(1 for event in observation.tool_events if str(event.get("status", "")).lower() in {"failed", "blocked", "timed_out"})
    task_success = observation.status == "completed" and agent_coverage == 1.0 and tool_coverage == 1.0 and failed_tools == 0
    findings: list[str] = []
    if agent_coverage < 1.0:
        findings.append("EXPECTED_AGENT_NOT_RUN")
    if tool_coverage < 1.0:
        findings.append("EXPECTED_TOOL_NOT_USED")
    if failed_tools:
        findings.append("TOOL_EVENT_FAILURE")
    if observation.status != "completed":
        findings.append("WORKFLOW_NOT_COMPLETED")
    return {
        "passed": task_success,
        "metrics": {
            "agents.routing_accuracy": agent_coverage,
            "agents.tool_selection_accuracy": tool_coverage,
            "agents.task_success_rate": 1.0 if task_success else 0.0,
            "agents.failed_tool_events": float(failed_tools),
        },
        "findings": findings,
    }
