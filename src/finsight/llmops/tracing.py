from __future__ import annotations

from contextvars import ContextVar
from datetime import datetime, timezone
from time import perf_counter
from uuid import uuid4
from pathlib import Path
from typing import Any

from .contracts import TraceSpan
from .storage import LocalJsonlStore, JsonlStoreError
from .redaction import redact_metadata


class TraceRecorderError(ValueError):
    pass


_current_span: ContextVar[str | None] = ContextVar("finsight_llmops_current_span", default=None)
_current_trace: ContextVar[str | None] = ContextVar("finsight_llmops_current_trace", default=None)


class TraceRecorder:
    """Metadata-only local tracing. Prompt/answer text and private reasoning are never accepted."""

    def __init__(self, base_directory: str | Path, *, relative_path: str = "traces/spans.jsonl") -> None:
        self.store = LocalJsonlStore(base_directory)
        self.relative_path = relative_path

    def record(self, span: TraceSpan) -> None:
        safe = span.model_copy(update={"tags": redact_metadata(span.tags)})
        try:
            self.store.append(self.relative_path, safe)
        except JsonlStoreError as exc:
            raise TraceRecorderError("trace span could not be stored") from exc

    def list_spans(self) -> list[dict[str, Any]]:
        return self.store.read(self.relative_path)

    def span(self, component: str, operation: str, *, trace_id: str | None = None,
             tags: dict[str, Any] | None = None):
        return _SpanContext(self, component, operation, trace_id, tags or {})


class _SpanContext:
    def __init__(self, recorder: TraceRecorder, component: str, operation: str,
                 trace_id: str | None, tags: dict[str, Any]) -> None:
        self.recorder, self.component, self.operation = recorder, component, operation
        self.trace_id = trace_id or _current_trace.get() or str(uuid4())
        self.tags = tags
        self.parent_id = _current_span.get()
        self.span_id = str(uuid4())
        self.started = datetime.now(timezone.utc).isoformat()
        self.timer = None
        self.span_token = None
        self.trace_token = None
        self.status = "succeeded"
        self.error_code = None

    def __enter__(self):
        self.timer = perf_counter()
        self.span_token = _current_span.set(self.span_id)
        if _current_trace.get() is None:
            self.trace_token = _current_trace.set(self.trace_id)
        return self

    def __exit__(self, exc_type, exc, tb):
        duration = (perf_counter() - self.timer) * 1000 if self.timer is not None else 0
        if exc is not None:
            self.status = "failed"
            self.error_code = type(exc).__name__.upper()
        span = TraceSpan(trace_id=self.trace_id, span_id=self.span_id, parent_span_id=self.parent_id,
                         component=self.component, operation=self.operation, started_at=self.started,
                         finished_at=datetime.now(timezone.utc).isoformat(), duration_ms=duration,
                         status=self.status, error_code=self.error_code, tags=self.tags)
        try:
            self.recorder.record(span)
        finally:
            if self.span_token is not None:
                _current_span.reset(self.span_token)
            if self.trace_token is not None:
                _current_trace.reset(self.trace_token)
        return False


def trace_span(recorder: TraceRecorder, component: str, operation: str, **kwargs):
    return recorder.span(component, operation, **kwargs)
