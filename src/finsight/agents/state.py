from __future__ import annotations

from typing import Any, TypedDict


class AgentGraphState(TypedDict, total=False):
    run_id: str
    request: dict[str, Any]
    planned_agents: list[str]
    agent_results: list[dict[str, Any]]
    tool_events: list[dict[str, Any]]
    report: dict[str, Any]
    status: str
    warnings: list[str]
    errors: list[str]
    started_at: str
    finished_at: str
