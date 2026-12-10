import json
import pytest

from finsight.monitoring import (
    EventCollector, LocalEventStoreError, LocalJsonlEventStore, MonitoringEvent,
    aggregate_events, redact_text, redact_value, scan_for_secrets,
)
from finsight.monitoring.adapters import monitoring_events_from_agent_response


def test_sensitive_keys_are_redacted_recursively():
    value = redact_value({"api_key": "secret", "nested": {"password": "abc", "count": 2}})
    assert value["api_key"] == "[REDACTED]"
    assert value["nested"]["password"] == "[REDACTED]"
    assert value["nested"]["count"] == 2


def test_secret_assignment_pattern_is_redacted():
    assert "topsecret" not in redact_text("password=topsecret")


def test_bearer_token_pattern_is_redacted():
    assert "abcdef1234567890" not in redact_text("Authorization: Bearer abcdef1234567890")


def test_aws_key_pattern_is_redacted():
    assert "AKIA1234567890ABCDEF" not in redact_text("AKIA1234567890ABCDEF")


def test_secret_scanner_detects_common_patterns():
    assert scan_for_secrets("api_key=abcdef") == 1


def test_text_is_truncated():
    assert redact_text("x" * 2500).endswith("…[TRUNCATED]")


def test_collector_redacts_tags():
    event = EventCollector().create({
        "component": "agent", "operation": "tool", "status": "succeeded",
        "tags": {"api_key": "never-store", "agent": "risk"}
    })
    assert event.tags["api_key"] == "[REDACTED]"
    assert event.tags["agent"] == "risk"


def test_collector_rejects_raw_prompt_field():
    with pytest.raises(Exception):
        EventCollector().create({
            "component": "agent", "operation": "run", "status": "succeeded",
            "raw_prompt": "sensitive"
        })


def test_event_contract_rejects_negative_duration():
    with pytest.raises(Exception):
        MonitoringEvent(component="x", operation="y", status="succeeded", duration_ms=-1)


def test_local_store_appends_and_reads(tmp_path):
    store = LocalJsonlEventStore(tmp_path)
    event = EventCollector().create({"component": "agent", "operation": "run", "status": "succeeded"})
    path = store.append("events/2026-12.jsonl", event)
    assert path.is_file()
    assert store.read("events/2026-12.jsonl") == [event]


def test_local_store_append_only_writes_multiple_lines(tmp_path):
    store = LocalJsonlEventStore(tmp_path)
    event = MonitoringEvent(component="agent", operation="run", status="succeeded")
    store.append("events.jsonl", event)
    store.append("events.jsonl", event)
    assert len(store.read("events.jsonl")) == 2


def test_local_store_rejects_absolute_path(tmp_path):
    store = LocalJsonlEventStore(tmp_path)
    event = MonitoringEvent(component="agent", operation="run", status="succeeded")
    with pytest.raises(LocalEventStoreError):
        store.append(str(tmp_path / "outside.jsonl"), event)


def test_local_store_rejects_path_traversal(tmp_path):
    store = LocalJsonlEventStore(tmp_path)
    event = MonitoringEvent(component="agent", operation="run", status="succeeded")
    with pytest.raises(LocalEventStoreError):
        store.append("../outside.jsonl", event)


def test_local_store_missing_file_returns_empty(tmp_path):
    assert LocalJsonlEventStore(tmp_path).read("missing.jsonl") == []


def test_aggregation_counts_and_percentiles():
    events = [
        MonitoringEvent(component="api", operation="run", status="succeeded", duration_ms=10),
        MonitoringEvent(component="api", operation="run", status="failed", duration_ms=20, error_code="E1", retry_count=1),
        MonitoringEvent(component="api", operation="run", status="succeeded", duration_ms=30, token_count=50),
    ]
    result = aggregate_events(events)
    assert result["event_count"] == 3
    assert result["success_rate"] == pytest.approx(2/3)
    assert result["failure_count"] == 1
    assert result["latency_p95_ms"] == 30
    assert result["total_retries"] == 1
    assert result["error_counts"] == {"E1": 1}


def test_aggregation_empty_set_is_safe():
    result = aggregate_events([])
    assert result["event_count"] == 0
    assert result["latency_p95_ms"] is None


def test_agent_tool_event_adapter_excludes_hashes_and_raw_content():
    events = monitoring_events_from_agent_response({
        "run_id": "r", "question": "secret question",
        "tool_events": [{"tool_name": "search_documents", "agent_name": "financial_research",
                         "permission": "read_only", "status": "succeeded", "input_sha256": "x"*64,
                         "output_sha256": "y"*64, "elapsed_ms": 5}]
    })
    assert len(events) == 1
    assert events[0].correlation_id == "r"
    assert "input_sha256" not in events[0].model_dump()


def test_direct_monitoring_event_redacts_tags_too():
    event = MonitoringEvent(component="agent", operation="run", status="succeeded", tags={"password": "raw-secret"})
    assert event.tags["password"] == "[REDACTED]"


def test_monitoring_metadata_rejects_non_finite_float():
    with pytest.raises(ValueError, match="non-finite"):
        redact_value({"metric": float("nan")})


def test_prompt_and_portfolio_tag_values_are_redacted():
    value = redact_value({"prompt": "private query", "portfolio_summary": "sensitive holdings"})
    assert value["prompt"] == "[REDACTED]"
    assert value["portfolio_summary"] == "[REDACTED]"
