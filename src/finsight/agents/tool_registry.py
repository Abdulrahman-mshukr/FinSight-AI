from __future__ import annotations

import hashlib
import json
import threading
import time
from dataclasses import dataclass
from typing import Any, Callable, Type

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from .contracts import ToolEvent
from .exceptions import ToolInvocationError, ToolRegistrationError
from .policies import AgentPolicy, DEFAULT_POLICY, ToolPermission


class ToolPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    payload: dict[str, Any] = Field(default_factory=dict)


def _canonical_bytes(value: Any) -> bytes:
    try:
        return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise ValueError("tool input/output must be finite JSON-compatible data") from exc


@dataclass(frozen=True, slots=True)
class ToolDefinition:
    name: str
    description: str
    handler: Callable[[dict[str, Any]], Any]
    input_model: Type[BaseModel] = ToolPayload
    permission: ToolPermission = ToolPermission.COMPUTE
    allowed_agents: frozenset[str] = frozenset()
    timeout_seconds: float = 20.0
    max_output_bytes: int = 500_000


@dataclass(frozen=True, slots=True)
class ToolExecution:
    output: Any
    event: ToolEvent


class ToolRegistry:
    """Explicit allowlist for read-only and deterministic calculation tools."""

    def __init__(self, policy: AgentPolicy = DEFAULT_POLICY) -> None:
        self.policy = policy
        self._definitions: dict[str, ToolDefinition] = {}

    @property
    def names(self) -> tuple[str, ...]:
        return tuple(sorted(self._definitions))

    def register(self, definition: ToolDefinition) -> None:
        if not definition.name or not definition.name.replace("_", "").isalnum() or definition.name.lower() != definition.name:
            raise ToolRegistrationError("Tool name must be lowercase snake_case")
        if definition.name in self._definitions:
            raise ToolRegistrationError(f"Tool already registered: {definition.name}")
        if not callable(definition.handler):
            raise ToolRegistrationError("Tool handler must be callable")
        if not definition.allowed_agents:
            raise ToolRegistrationError("Every tool must declare at least one allowed agent")
        if not isinstance(definition.input_model, type) or not issubclass(definition.input_model, BaseModel):
            raise ToolRegistrationError("input_model must be a Pydantic BaseModel")
        self.policy.assert_permission(definition.permission)
        if definition.timeout_seconds <= 0 or definition.timeout_seconds > 120:
            raise ToolRegistrationError("Tool timeout must be between 0 and 120 seconds")
        if definition.max_output_bytes < 1024 or definition.max_output_bytes > self.policy.max_tool_output_bytes:
            raise ToolRegistrationError("Tool max_output_bytes exceeds policy or is too small")
        self._definitions[definition.name] = definition

    def get(self, name: str) -> ToolDefinition:
        try:
            return self._definitions[name]
        except KeyError as exc:
            raise ToolInvocationError("TOOL_NOT_REGISTERED", f"Tool is not registered: {name}") from exc

    def invoke(self, name: str, agent_name: str, raw_payload: dict[str, Any]) -> ToolExecution:
        definition = self.get(name)
        started = time.perf_counter()
        try:
            input_hash = hashlib.sha256(_canonical_bytes(raw_payload)).hexdigest()
        except ValueError as exc:
            invalid_hash = hashlib.sha256(b"invalid-json-input").hexdigest()
            event = ToolEvent(tool_name=name, agent_name=agent_name, permission=definition.permission.value,
                              status="blocked", input_sha256=invalid_hash, elapsed_ms=0,
                              error_code="INPUT_INVALID")
            raise ToolInvocationError("INPUT_INVALID", "Tool input must be finite JSON-compatible data", event) from exc
        if agent_name not in definition.allowed_agents:
            event = ToolEvent(tool_name=name, agent_name=agent_name, permission=definition.permission.value,
                              status="blocked", input_sha256=input_hash, elapsed_ms=0, error_code="AGENT_NOT_ALLOWED")
            raise ToolInvocationError("AGENT_NOT_ALLOWED", "Agent is not allowed to invoke this tool", event)
        try:
            self.policy.assert_permission(definition.permission)
            validated = definition.input_model.model_validate({"payload": raw_payload})
            payload = validated.model_dump(mode="python")["payload"]
            input_bytes = _canonical_bytes(payload)
            if len(input_bytes) > self.policy.max_tool_input_bytes:
                event = ToolEvent(tool_name=name, agent_name=agent_name, permission=definition.permission.value,
                                  status="blocked", input_sha256=input_hash, elapsed_ms=0,
                                  error_code="INPUT_TOO_LARGE")
                raise ToolInvocationError("INPUT_TOO_LARGE", "Tool input exceeds the configured byte limit", event)
        except ValidationError as exc:
            event = ToolEvent(tool_name=name, agent_name=agent_name, permission=definition.permission.value,
                              status="blocked", input_sha256=input_hash, elapsed_ms=0, error_code="INPUT_VALIDATION_FAILED")
            raise ToolInvocationError("INPUT_VALIDATION_FAILED", "Tool input did not pass schema validation", event) from exc
        except (ValueError, TypeError) as exc:
            event = ToolEvent(tool_name=name, agent_name=agent_name, permission=definition.permission.value,
                              status="blocked", input_sha256=input_hash, elapsed_ms=0, error_code="INPUT_INVALID")
            raise ToolInvocationError("INPUT_INVALID", str(exc), event) from exc

        outcome: dict[str, Any] = {}
        finished = threading.Event()

        def _run() -> None:
            try:
                outcome["value"] = definition.handler(payload)
            except BaseException as exc:  # captured inside the worker; never leaks a traceback to users
                outcome["error"] = exc
            finally:
                finished.set()

        worker = threading.Thread(target=_run, name=f"finsight-tool-{name}", daemon=True)
        worker.start()
        worker.join(definition.timeout_seconds)
        elapsed_ms = max(0, int((time.perf_counter() - started) * 1000))
        if worker.is_alive():
            event = ToolEvent(tool_name=name, agent_name=agent_name, permission=definition.permission.value,
                              status="timed_out", input_sha256=input_hash, elapsed_ms=elapsed_ms,
                              error_code="TOOL_TIMEOUT")
            raise ToolInvocationError("TOOL_TIMEOUT", "Tool exceeded its execution timeout", event)
        if "error" in outcome:
            error = outcome["error"]
            event = ToolEvent(tool_name=name, agent_name=agent_name, permission=definition.permission.value,
                              status="failed", input_sha256=input_hash, elapsed_ms=elapsed_ms,
                              error_code=type(error).__name__.upper())
            raise ToolInvocationError(event.error_code or "TOOL_FAILED", "Tool execution failed", event) from error
        output = outcome.get("value")
        try:
            output_bytes = _canonical_bytes(output)
        except ValueError as exc:
            event = ToolEvent(tool_name=name, agent_name=agent_name, permission=definition.permission.value,
                              status="failed", input_sha256=input_hash, elapsed_ms=elapsed_ms,
                              error_code="OUTPUT_NOT_JSON")
            raise ToolInvocationError("OUTPUT_NOT_JSON", "Tool returned an invalid JSON-compatible output", event) from exc
        if len(output_bytes) > definition.max_output_bytes:
            event = ToolEvent(tool_name=name, agent_name=agent_name, permission=definition.permission.value,
                              status="failed", input_sha256=input_hash, elapsed_ms=elapsed_ms,
                              error_code="OUTPUT_TOO_LARGE")
            raise ToolInvocationError("OUTPUT_TOO_LARGE", "Tool output exceeds the configured byte limit", event)
        output_hash = hashlib.sha256(output_bytes).hexdigest()
        event = ToolEvent(tool_name=name, agent_name=agent_name, permission=definition.permission.value,
                          status="succeeded", input_sha256=input_hash, output_sha256=output_hash,
                          elapsed_ms=elapsed_ms)
        return ToolExecution(output=output, event=event)
