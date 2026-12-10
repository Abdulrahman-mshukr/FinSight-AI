import pytest
from finsight.llmops.tracing import TraceRecorder


def test_trace_recording(temp_root):
    recorder = TraceRecorder(temp_root)
    with recorder.span("agent", "route", tags={"model_id": "m1"}):
        pass
    rows = recorder.list_spans()
    assert len(rows) == 1 and rows[0]["status"] == "succeeded"


def test_nested_spans_share_trace_and_parent(temp_root):
    recorder = TraceRecorder(temp_root)
    with recorder.span("api", "request") as parent:
        with recorder.span("agent", "invoke"):
            pass
    rows = recorder.list_spans()
    child = next(row for row in rows if row["component"] == "agent")
    assert child["trace_id"] == parent.trace_id and child["parent_span_id"] == parent.span_id


def test_trace_exception_marks_failed(temp_root):
    recorder = TraceRecorder(temp_root)
    with pytest.raises(RuntimeError):
        with recorder.span("agent", "bad"):
            raise RuntimeError("synthetic")
    assert recorder.list_spans()[0]["status"] == "failed"


def test_sensitive_trace_tags_redacted(temp_root):
    recorder = TraceRecorder(temp_root)
    with recorder.span("agent", "call", tags={"api_key": "SECRET", "safe": "ok"}):
        pass
    tags = recorder.list_spans()[0]["tags"]
    assert tags["api_key"] == "[REDACTED]" and tags["safe"] == "ok"


def test_prompt_and_reasoning_tags_redacted(temp_root):
    recorder = TraceRecorder(temp_root)
    with recorder.span("agent", "call", tags={"prompt": "raw", "chain_of_thought": "private"}):
        pass
    tags = recorder.list_spans()[0]["tags"]
    assert tags["prompt"] == "[REDACTED]" and tags["chain_of_thought"] == "[REDACTED]"


def test_span_duration_is_non_negative(temp_root):
    recorder = TraceRecorder(temp_root)
    with recorder.span("api", "measure"):
        pass
    assert recorder.list_spans()[0]["duration_ms"] >= 0


def test_trace_no_raw_prompt_field_in_contract():
    from finsight.llmops.contracts import TraceSpan
    with pytest.raises(Exception):
        TraceSpan(trace_id="t", component="a", operation="b", raw_prompt="secret")


def test_custom_trace_id_preserved(temp_root):
    recorder = TraceRecorder(temp_root)
    with recorder.span("api", "request", trace_id="trace-fixed"):
        pass
    assert recorder.list_spans()[0]["trace_id"] == "trace-fixed"
