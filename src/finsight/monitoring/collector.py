from __future__ import annotations

from typing import Any, Mapping

from .events import MonitoringEvent
from .redaction import redact_value


class EventCollector:
    """Creates privacy-filtered operational events; raw prompts and answers are not accepted."""

    def create(self, payload: Mapping[str, Any]) -> MonitoringEvent:
        if not isinstance(payload, Mapping):
            raise TypeError("monitoring event payload must be a mapping")
        cleaned = dict(payload)
        tags = cleaned.get("tags", {})
        cleaned["tags"] = redact_value(tags if isinstance(tags, Mapping) else {})
        # Fail closed if a caller attempts to inject unknown/raw-content fields.
        return MonitoringEvent.model_validate(cleaned)

    def from_agent_tool_event(self, event: Any, *, correlation_id: str | None = None) -> MonitoringEvent:
        raw = event if isinstance(event, dict) else event.model_dump(mode="json")
        status = raw.get("status", "failed")
        if status not in {"succeeded", "partial", "failed", "blocked", "timed_out", "cancelled"}:
            status = "failed"
        return self.create({
            "correlation_id": correlation_id,
            "component": "agent_tool",
            "operation": str(raw.get("tool_name", "unknown_tool")),
            "status": status,
            "duration_ms": raw.get("elapsed_ms", 0),
            "error_code": raw.get("error_code"),
            "tags": {"agent_name": raw.get("agent_name"), "permission": raw.get("permission")},
        })
