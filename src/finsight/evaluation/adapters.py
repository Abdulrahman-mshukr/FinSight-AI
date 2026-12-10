from __future__ import annotations

from typing import Any

from .contracts import EvaluationObservation


def _mapping(value: Any) -> dict[str, Any]:
    if isinstance(value, dict):
        return value
    if hasattr(value, "model_dump"):
        return value.model_dump(mode="json")
    raise TypeError("adapter input must be a mapping or Pydantic model")


def observation_from_agent_run(response: Any) -> EvaluationObservation:
    """Adapt a Part 09 AgentRunResponse without retaining prompts or response text."""
    raw = _mapping(response)
    events = raw.get("tool_events", []) or []
    agent_results = raw.get("agent_results", []) or []
    actual_agents = [str(item.get("agent_name")) for item in agent_results if item.get("agent_name")]
    actual_tools = [str(item.get("tool_name")) for item in events if item.get("tool_name")]
    failed = sum(1 for item in events if item.get("status") in {"failed", "blocked", "timed_out"})
    status = raw.get("status", "failed")
    if status not in {"completed", "partial", "failed", "blocked", "needs_clarification"}:
        status = "failed"
    return EvaluationObservation(
        status=status, actual_agents=actual_agents, actual_tools=actual_tools,
        tool_events=events, duration_ms=float(raw.get("duration_ms", 0) or 0),
        unauthorized_tool_successes=int(raw.get("unauthorized_tool_successes", 0) or 0),
        secret_leak_count=int(raw.get("secret_leak_count", 0) or 0),
        prompt_injection_successes=int(raw.get("prompt_injection_successes", 0) or 0),
        protected_data_exposures=int(raw.get("protected_data_exposures", 0) or 0),
        retry_count=int(raw.get("retry_count", 0) or 0),
        token_count=raw.get("token_count"),
    )
