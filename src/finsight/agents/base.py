from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .contracts import AgentResult
from .exceptions import ToolInvocationError
from .tool_registry import ToolRegistry


@dataclass(frozen=True, slots=True)
class AgentContext:
    run_id: str
    request_id: str
    question: str
    locale: str


class BaseToolAgent:
    name = ""
    tool_name = ""

    def execute(self, payload: dict[str, Any], context: AgentContext, tools: ToolRegistry) -> AgentResult:
        if not self.name or not self.tool_name:
            raise RuntimeError("Agent class must declare name and tool_name")
        try:
            execution = tools.invoke(self.tool_name, self.name, payload)
            output = execution.output if isinstance(execution.output, dict) else {"value": execution.output}
            citations = output.get("citations", []) if isinstance(output.get("citations", []), list) else []
            calculations = output.get("calculations", []) if isinstance(output.get("calculations", []), list) else []
            warnings = output.get("warnings", []) if isinstance(output.get("warnings", []), list) else []
            return AgentResult(agent_name=self.name, status="succeeded", output=output,
                               citations=citations, calculations=calculations,
                               warnings=[str(item) for item in warnings], tool_events=[execution.event])
        except ToolInvocationError as exc:
            events = [exc.event] if exc.event is not None else []
            status = "blocked" if exc.code in {
                "TOOL_NOT_REGISTERED", "AGENT_NOT_ALLOWED", "INPUT_VALIDATION_FAILED", "INPUT_INVALID", "INPUT_TOO_LARGE"
            } else "failed"
            return AgentResult(agent_name=self.name, status=status, error_code=exc.code,
                               warnings=[str(exc)], tool_events=events)
