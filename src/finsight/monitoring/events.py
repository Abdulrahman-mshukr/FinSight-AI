from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Literal
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, field_validator

from .redaction import redact_value


class MonitoringEvent(BaseModel):
    model_config = ConfigDict(extra="forbid", validate_assignment=True)

    event_id: str = Field(default_factory=lambda: str(uuid4()), min_length=1, max_length=80)
    occurred_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    correlation_id: str | None = Field(default=None, max_length=100)
    component: str = Field(min_length=1, max_length=80)
    operation: str = Field(min_length=1, max_length=100)
    status: Literal["succeeded", "partial", "failed", "blocked", "timed_out", "cancelled"]
    duration_ms: float = Field(default=0, ge=0)
    error_code: str | None = Field(default=None, max_length=100)
    retry_count: int = Field(default=0, ge=0)
    token_count: int | None = Field(default=None, ge=0)
    cpu_percent: float | None = Field(default=None, ge=0, le=100)
    memory_mb: float | None = Field(default=None, ge=0)
    tags: dict[str, Any] = Field(default_factory=dict)

    @field_validator("tags", mode="before")
    @classmethod
    def redact_tag_values(cls, value: Any) -> dict[str, Any]:
        if value is None:
            return {}
        if not isinstance(value, dict):
            raise ValueError("tags must be an object")
        return redact_value(value)

    @field_validator("component", "operation")
    @classmethod
    def nonblank_names(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("component and operation must not be blank")
        return value
