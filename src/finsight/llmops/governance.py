from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from pydantic import BaseModel, ConfigDict, Field, model_validator


class LLMOpsPolicyError(ValueError):
    pass


class LLMOpsPolicy(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    local_only: bool = True
    allowed_provider_ids: list[str] = Field(default_factory=lambda: ["local_ollama_chat", "local_ollama_embedding"])
    allow_remote_endpoints: bool = False
    require_human_release_approval: bool = True
    require_passing_evaluation: bool = True
    require_security_review: bool = True
    allow_raw_prompt_logging: bool = False
    allow_hidden_reasoning_logging: bool = False
    max_trace_tag_depth: int = Field(default=8, ge=1, le=16)
    artifact_root: str = "artifacts/llmops"

    @model_validator(mode="after")
    def enforce_local_policy(self) -> "LLMOpsPolicy":
        if not self.local_only or self.allow_remote_endpoints:
            raise ValueError("FinSight AI policy requires local-only providers and endpoints")
        if self.allow_raw_prompt_logging or self.allow_hidden_reasoning_logging:
            raise ValueError("raw prompt and hidden reasoning logging must remain disabled")
        if self.require_human_release_approval and not self.require_passing_evaluation:
            raise ValueError("human approval may not bypass evaluation requirement")
        return self

    def validate_provider(self, provider_id: str, endpoint: str) -> None:
        if provider_id not in self.allowed_provider_ids:
            raise LLMOpsPolicyError("provider is not present in the local allowlist")
        parsed = urlparse(endpoint)
        if parsed.scheme != "http" or parsed.hostname not in {"localhost", "127.0.0.1", "::1"}:
            raise LLMOpsPolicyError("provider endpoint must be loopback HTTP")


def load_policy(path: str | Path) -> LLMOpsPolicy:
    try:
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
        return LLMOpsPolicy.model_validate(payload)
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        raise LLMOpsPolicyError("LLMOps policy could not be loaded or violates governance") from exc
