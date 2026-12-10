from __future__ import annotations

from typing import Any

from .collector import EventCollector


def monitoring_events_from_agent_response(response: Any) -> list:
    """Convert Part 09 tool events to metadata-only monitoring events."""
    raw = response if isinstance(response, dict) else response.model_dump(mode="json")
    run_id = raw.get("run_id")
    events = raw.get("tool_events", []) or []
    collector = EventCollector()
    return [collector.from_agent_tool_event(item, correlation_id=run_id) for item in events]
