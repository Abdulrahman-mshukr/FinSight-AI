from __future__ import annotations

from .contracts import AgentRunRequest
from .exceptions import AgentConfigurationError
from .planning import plan_agents


class OrchestratorAgent:
    """Deterministic in-process coordinator; it never invokes a model or tools directly."""
    name = "orchestrator"

    def plan(self, request: AgentRunRequest) -> tuple[list[str], list[str]]:
        try:
            selected = plan_agents(request)
            return selected, []
        except AgentConfigurationError as exc:
            # Unsupported task labels are converted into a safe clarification state.
            return [], [f"Task requires clarification: {exc}"]
