from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from .contracts import AgentRunRequest, AgentRunResponse, AgentResult
from .engine_adapters import build_default_tool_registry
from .exceptions import AgentConfigurationError
from .graph import build_agent_graph, invoke_agent_graph
from .registry import AgentRegistry
from .reporting import ReportingAgent
from .orchestrator import OrchestratorAgent
from .specialists import (
    FinancialAnalysisAgent, FinancialResearchAgent, ForecastingAgent,
    PortfolioAgent, RiskAgent, ValuationAgent,
)
from .tool_registry import ToolRegistry


class FinancialAgentService:
    """In-process agent application service. No DB, network, or checkpoint persistence is configured."""

    def __init__(self, agents: AgentRegistry, tools: ToolRegistry) -> None:
        self.agents = agents
        self.tools = tools
        self.graph = build_agent_graph(agents, tools)

    def run(self, request: AgentRunRequest | dict[str, Any]) -> AgentRunResponse:
        validated = request if isinstance(request, AgentRunRequest) else AgentRunRequest.model_validate(request)
        started_at = datetime.now(timezone.utc).isoformat()
        run_id = str(uuid4())
        state = invoke_agent_graph(self.graph, validated, run_id=run_id)
        results = [AgentResult.model_validate(item) for item in state.get("agent_results", [])]
        report = state.get("report", {})
        status = report.get("status", state.get("status", "failed"))
        if status not in {"completed", "partial", "failed", "needs_clarification"}:
            status = "failed"
        return AgentRunResponse(
            run_id=run_id, request_id=validated.request_id, status=status,
            question=validated.question, locale=validated.locale,
            planned_agents=state.get("planned_agents", []), agent_results=results,
            tool_events=[item for result in results for item in result.tool_events],
            report=report, warnings=state.get("warnings", []), errors=state.get("errors", []),
            started_at=started_at, finished_at=state.get("finished_at", datetime.now(timezone.utc).isoformat()),
        )


def build_default_service(*, rag_service: Any | None = None, tools: ToolRegistry | None = None) -> FinancialAgentService:
    tool_registry = tools or build_default_tool_registry(rag_service=rag_service)
    agents = AgentRegistry()
    for agent in (
        OrchestratorAgent(), FinancialResearchAgent(), FinancialAnalysisAgent(),
        ValuationAgent(), PortfolioAgent(), RiskAgent(), ForecastingAgent(), ReportingAgent(),
    ):
        agents.register(agent)
    return FinancialAgentService(agents, tool_registry)
