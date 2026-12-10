from __future__ import annotations

from typing import Any


def _mapping(value: Any) -> dict[str, Any]:
    if isinstance(value, dict):
        return value
    if hasattr(value, "model_dump"):
        result = value.model_dump(mode="json")
        if isinstance(result, dict):
            return result
    raise TypeError("integration input must be a mapping or Pydantic model")


def agent_run_metadata(response: Any) -> dict[str, Any]:
    """Extract only bounded operational metadata from a Part 09 response."""
    raw = _mapping(response)
    agent_results = raw.get("agent_results", []) or []
    tool_events = raw.get("tool_events", []) or []
    return {
        "run_id": str(raw.get("run_id", "")),
        "status": str(raw.get("status", "unknown")),
        "duration_ms": float(raw.get("duration_ms", 0) or 0),
        "agent_count": len(agent_results),
        "tool_event_count": len(tool_events),
        "failed_tool_event_count": sum(1 for item in tool_events if item.get("status") not in {"succeeded", "partial"}),
        "retry_count": int(raw.get("retry_count", 0) or 0),
    }


def evaluation_report_metadata(report: Any) -> dict[str, Any]:
    """Extract summary-only metadata from a Part 10 EvaluationReport."""
    raw = _mapping(report)
    return {
        "dataset_id": str(raw.get("dataset_id", "")),
        "dataset_version": str(raw.get("dataset_version", "")),
        "case_count": int(raw.get("case_count", 0) or 0),
        "passed_cases": int(raw.get("passed_cases", 0) or 0),
        "failed_cases": int(raw.get("failed_cases", 0) or 0),
        "metrics": {str(k): float(v) for k, v in (raw.get("metrics", {}) or {}).items() if isinstance(v, (int, float))},
        "findings_count": len(raw.get("findings", []) or []),
    }
