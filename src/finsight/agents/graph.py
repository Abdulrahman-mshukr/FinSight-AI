from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from .base import AgentContext
from .contracts import AgentResult, AgentRunRequest
from .exceptions import AgentConfigurationError
from .registry import AgentRegistry
from .state import AgentGraphState
from .tool_registry import ToolRegistry


def build_agent_graph(agent_registry: AgentRegistry, tool_registry: ToolRegistry):
    """Build the deterministic LangGraph workflow; no checkpointer or DB is configured."""
    try:
        from langgraph.graph import END, START, StateGraph
    except ImportError as exc:
        raise AgentConfigurationError("LangGraph is required for Part 09 orchestration and is not installed") from exc

    orchestrator = agent_registry.get("orchestrator")
    reporting = agent_registry.get("reporting")

    def plan_node(state: AgentGraphState) -> dict[str, Any]:
        request = AgentRunRequest.model_validate(state["request"])
        selected, planner_warnings = orchestrator.plan(request)
        return {
            "planned_agents": selected,
            "warnings": planner_warnings,
            "status": "planned" if selected else "needs_clarification",
        }

    def execute_node(state: AgentGraphState) -> dict[str, Any]:
        request = AgentRunRequest.model_validate(state["request"])
        run_id = state["run_id"]
        context = AgentContext(run_id=run_id, request_id=request.request_id,
                               question=request.question, locale=request.locale)
        results: list[AgentResult] = []
        events: list[dict[str, Any]] = []
        for agent_name in state.get("planned_agents", []):
            agent = agent_registry.get(agent_name)
            payload = request.agent_inputs.get(agent_name, {})
            result = agent.execute(payload, context, tool_registry)
            results.append(result)
            events.extend(item.model_dump(mode="json") for item in result.tool_events)
        return {
            "agent_results": [item.model_dump(mode="json") for item in results],
            "tool_events": events,
            "status": "executed" if results else "needs_clarification",
        }

    def validate_node(state: AgentGraphState) -> dict[str, Any]:
        raw_results = state.get("agent_results", [])
        results = [AgentResult.model_validate(item) for item in raw_results]
        warnings: list[str] = list(state.get("warnings", []))
        errors: list[str] = []
        if not results and "No specialist agent was selected for this request." not in warnings:
            warnings.append("No specialist agent was selected for this request.")
        for item in results:
            if item.status != "succeeded":
                errors.append(f"{item.agent_name}:{item.error_code or item.status}")
        if errors and len(errors) < len(results):
            status = "partial"
        elif errors:
            status = "failed"
        elif results:
            status = "completed"
        else:
            status = "needs_clarification"
        return {"status": status, "warnings": warnings, "errors": errors}

    def report_node(state: AgentGraphState) -> dict[str, Any]:
        request = AgentRunRequest.model_validate(state["request"])
        results = [AgentResult.model_validate(item) for item in state.get("agent_results", [])]
        report = reporting.compose(request.question, request.locale, results,
                                   run_id=state["run_id"], warnings=state.get("warnings", []))
        if state.get("status") == "needs_clarification":
            report["status"] = "needs_clarification"
        return {
            "report": report,
            "finished_at": datetime.now(timezone.utc).isoformat(),
        }

    builder = StateGraph(AgentGraphState)
    builder.add_node("plan", plan_node)
    builder.add_node("execute", execute_node)
    builder.add_node("validate", validate_node)
    builder.add_node("report", report_node)
    builder.add_edge(START, "plan")
    builder.add_edge("plan", "execute")
    builder.add_edge("execute", "validate")
    builder.add_edge("validate", "report")
    builder.add_edge("report", END)
    return builder.compile()


def invoke_agent_graph(graph: Any, request: AgentRunRequest, *, run_id: str | None = None) -> dict[str, Any]:
    effective_run_id = run_id or str(uuid4())
    initial: AgentGraphState = {
        "run_id": effective_run_id,
        "request": request.model_dump(mode="json"),
        "agent_results": [], "tool_events": [], "warnings": [], "errors": [],
        "started_at": datetime.now(timezone.utc).isoformat(),
    }
    return graph.invoke(initial, {"configurable": {"thread_id": effective_run_id}})
