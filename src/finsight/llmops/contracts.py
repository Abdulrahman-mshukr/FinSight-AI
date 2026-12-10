from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Literal
from uuid import uuid4
import math

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", validate_assignment=True)


ModelStatus = Literal["candidate", "validated", "approved", "deprecated"]
ReleaseState = Literal["draft", "validated", "evaluated", "security_reviewed", "approved", "released", "rolled_back"]
ArtifactType = Literal["model", "prompt", "agent_graph"]


class ModelDescriptor(StrictModel):
    model_id: str = Field(min_length=1, max_length=120)
    model_name: str = Field(min_length=1, max_length=200)
    provider: Literal["local_ollama"] = "local_ollama"
    model_revision: str = Field(min_length=1, max_length=120)
    category: Literal["chat", "embedding"]
    quantization: str | None = Field(default=None, max_length=80)
    context_window: int | None = Field(default=None, gt=0, le=2_000_000)
    dimensions: int | None = Field(default=None, gt=0, le=8192)
    capabilities: list[str] = Field(default_factory=list, max_length=20)
    model_license: str = Field(default="UNVERIFIED", min_length=1, max_length=200)
    license_url: str | None = Field(default=None, max_length=500)
    weights_sha256: str | None = Field(default=None, pattern=r"^[0-9a-fA-F]{64}$")
    artifact_relative_path: str | None = Field(default=None, max_length=500)
    status: ModelStatus = "candidate"
    notes: str = Field(default="", max_length=1000)
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    @field_validator("model_id", "model_name", "model_revision", "model_license")
    @classmethod
    def strip_required(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("required text must not be blank")
        return value

    @field_validator("capabilities")
    @classmethod
    def unique_capabilities(cls, values: list[str]) -> list[str]:
        cleaned = [item.strip() for item in values]
        if any(not item for item in cleaned) or len(cleaned) != len(set(cleaned)):
            raise ValueError("capabilities must be non-empty and unique")
        return cleaned

    @model_validator(mode="after")
    def category_dimension(self) -> "ModelDescriptor":
        if self.category == "embedding" and self.dimensions is None:
            raise ValueError("embedding models require an explicit dimensions value")
        if self.category == "chat" and self.dimensions is not None:
            raise ValueError("chat models must not declare embedding dimensions")
        if self.artifact_relative_path:
            parts = self.artifact_relative_path.replace(chr(92), "/").split("/")
            if self.artifact_relative_path.startswith("/") or self.artifact_relative_path.startswith(chr(92)) or ":" in parts[0] or ".." in parts:
                raise ValueError("artifact_relative_path must be a safe relative path")
        return self


class PromptDescriptor(StrictModel):
    prompt_id: str = Field(min_length=1, max_length=120)
    version: str = Field(pattern=r"^v[1-9][0-9]*$")
    agent_name: str = Field(min_length=1, max_length=100)
    locale: Literal["en-GB", "ar-SA"]
    purpose: str = Field(min_length=1, max_length=500)
    template_relative_path: str = Field(min_length=1, max_length=500)
    content_sha256: str = Field(pattern=r"^[0-9a-fA-F]{64}$")
    input_schema_version: str = "v1"
    output_schema_version: str = "v1"
    safety_constraints: list[str] = Field(default_factory=list, max_length=30)
    change_note: str = Field(min_length=1, max_length=500)
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    @field_validator("prompt_id", "agent_name", "purpose", "change_note")
    @classmethod
    def strip_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("text fields must not be blank")
        return value

    @field_validator("template_relative_path")
    @classmethod
    def safe_relative_path(cls, value: str) -> str:
        parts = value.replace(chr(92), "/").split("/")
        if value.startswith("/") or value.startswith(chr(92)) or ":" in parts[0] or ".." in parts:
            raise ValueError("template path must remain relative to prompt root")
        return value


class AgentGraphVersion(StrictModel):
    graph_id: str = Field(min_length=1, max_length=120)
    version: str = Field(pattern=r"^v[1-9][0-9]*$")
    agent_names: list[str] = Field(min_length=1, max_length=40)
    tool_schema_versions: dict[str, str] = Field(default_factory=dict)
    graph_config_sha256: str = Field(pattern=r"^[0-9a-fA-F]{64}$")
    description: str = Field(min_length=1, max_length=500)
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    @model_validator(mode="after")
    def unique_agents(self) -> "AgentGraphVersion":
        if len(self.agent_names) != len(set(self.agent_names)):
            raise ValueError("agent_names must be unique")
        return self


class ExperimentRecord(StrictModel):
    run_id: str = Field(default_factory=lambda: str(uuid4()), min_length=1, max_length=100)
    experiment_name: str = Field(min_length=1, max_length=160)
    started_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    finished_at: str | None = None
    model_id: str | None = None
    model_revision: str | None = None
    prompt_id: str | None = None
    prompt_version: str | None = None
    graph_id: str | None = None
    graph_version: str | None = None
    dataset_id: str | None = None
    dataset_version: str | None = None
    parameters: dict[str, Any] = Field(default_factory=dict)
    metrics: dict[str, float] = Field(default_factory=dict)
    status: Literal["succeeded", "failed", "blocked", "cancelled"] = "succeeded"
    duration_ms: float = Field(default=0, ge=0)
    input_tokens: int | None = Field(default=None, ge=0)
    output_tokens: int | None = Field(default=None, ge=0)
    retry_count: int = Field(default=0, ge=0)
    response_sha256: str | None = Field(default=None, pattern=r"^[0-9a-fA-F]{64}$")
    artifact_refs: list[str] = Field(default_factory=list, max_length=50)

    @field_validator("experiment_name")
    @classmethod
    def nonblank_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("experiment_name must not be blank")
        return value

    @field_validator("metrics")
    @classmethod
    def finite_metrics(cls, value: dict[str, float]) -> dict[str, float]:
        for key, number in value.items():
            if not key.strip() or not math.isfinite(float(number)):
                raise ValueError("metric names must be nonblank and values finite")
        return value

    @model_validator(mode="after")
    def finish_order(self) -> "ExperimentRecord":
        if self.finished_at and self.finished_at < self.started_at:
            raise ValueError("finished_at must not precede started_at")
        return self


class TraceSpan(StrictModel):
    trace_id: str = Field(min_length=1, max_length=100)
    span_id: str = Field(default_factory=lambda: str(uuid4()), min_length=1, max_length=100)
    parent_span_id: str | None = Field(default=None, max_length=100)
    component: str = Field(min_length=1, max_length=100)
    operation: str = Field(min_length=1, max_length=160)
    started_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    finished_at: str | None = None
    duration_ms: float = Field(default=0, ge=0)
    status: Literal["succeeded", "failed", "blocked", "cancelled"] = "succeeded"
    error_code: str | None = Field(default=None, pattern=r"^[A-Z0-9_]{1,100}$")
    tags: dict[str, Any] = Field(default_factory=dict)


class ProviderHealth(StrictModel):
    provider: str
    endpoint: str
    available: bool
    checked_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    status_code: int | None = None
    detail_code: str | None = None


class UsageEstimate(StrictModel):
    duration_ms: float = Field(ge=0)
    input_tokens: int | None = Field(default=None, ge=0)
    output_tokens: int | None = Field(default=None, ge=0)
    total_tokens: int | None = Field(default=None, ge=0)
    peak_memory_mb: float | None = Field(default=None, ge=0)
    average_cpu_percent: float | None = Field(default=None, ge=0, le=100)
    energy_kwh: float | None = Field(default=None, ge=0)
    external_api_cost: float = Field(default=0, ge=0)
    energy_cost: float | None = Field(default=None, ge=0)
    currency: str | None = Field(default=None, pattern=r"^[A-Z]{3}$")

    @model_validator(mode="after")
    def cost_currency_pair(self) -> "UsageEstimate":
        if self.energy_cost is not None and not self.currency:
            raise ValueError("currency is required when energy_cost is supplied")
        if self.external_api_cost != 0:
            raise ValueError("paid external API cost is prohibited by the local-only policy")
        return self


class ResourceUsage(StrictModel):
    duration_ms: float = Field(ge=0)
    input_tokens: int | None = Field(default=None, ge=0)
    output_tokens: int | None = Field(default=None, ge=0)
    peak_memory_mb: float | None = Field(default=None, ge=0)
    average_cpu_percent: float | None = Field(default=None, ge=0, le=100)
    average_power_watts: float | None = Field(default=None, ge=0)


class ReleaseArtifact(StrictModel):
    release_id: str = Field(default_factory=lambda: str(uuid4()), min_length=1, max_length=100)
    artifact_type: ArtifactType
    artifact_id: str = Field(min_length=1, max_length=120)
    artifact_version: str = Field(min_length=1, max_length=80)
    artifact_sha256: str = Field(pattern=r"^[0-9a-fA-F]{64}$")
    state: ReleaseState = "draft"
    evaluation_report_id: str | None = None
    evaluation_passed: bool = False
    security_reviewed: bool = False
    human_approval_ref: str | None = None
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class ReleaseEvent(StrictModel):
    event_id: str = Field(default_factory=lambda: str(uuid4()))
    release_id: str
    event_type: Literal["candidate_registered", "validated", "evaluated", "security_reviewed", "approved", "released", "rolled_back"]
    occurred_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    report_id: str | None = None
    passed: bool | None = None
    approval_ref: str | None = None
    rollback_target: str | None = None
    note: str = ""
