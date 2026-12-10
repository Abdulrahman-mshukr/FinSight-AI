from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from .exceptions import AgentPolicyError


class ToolPermission(str, Enum):
    READ_ONLY = "read_only"
    COMPUTE = "compute"
    EXTERNAL_WRITE = "external_write"


@dataclass(frozen=True, slots=True)
class AgentPolicy:
    allow_external_side_effects: bool = False
    allow_arbitrary_sql: bool = False
    allow_shell: bool = False
    allow_arbitrary_python: bool = False
    max_parallel_tools: int = 2
    default_tool_timeout_seconds: float = 20.0
    max_tool_input_bytes: int = 1_000_000
    max_tool_output_bytes: int = 500_000
    max_tasks_per_run: int = 6

    def __post_init__(self) -> None:
        if self.allow_external_side_effects or self.allow_arbitrary_sql or self.allow_shell or self.allow_arbitrary_python:
            raise AgentPolicyError("Part 09 policy must deny external side effects, arbitrary SQL, shell and arbitrary Python")
        if self.max_parallel_tools != 2:
            raise AgentPolicyError("Part 09 V1 uses deterministic sequential execution; max_parallel_tools must remain 2 or less")
        if self.default_tool_timeout_seconds <= 0:
            raise AgentPolicyError("default_tool_timeout_seconds must be positive")
        if self.max_tool_input_bytes < 1024 or self.max_tool_output_bytes < 1024:
            raise AgentPolicyError("tool byte limits are too small")
        if not 1 <= self.max_tasks_per_run <= 6:
            raise AgentPolicyError("max_tasks_per_run must be between 1 and 6")

    def assert_permission(self, permission: ToolPermission) -> None:
        if permission is ToolPermission.EXTERNAL_WRITE:
            raise AgentPolicyError("External side-effect tools are disabled in Part 09 V1")
        if permission not in {ToolPermission.READ_ONLY, ToolPermission.COMPUTE}:
            raise AgentPolicyError("Unsupported tool permission")


DEFAULT_POLICY = AgentPolicy()
