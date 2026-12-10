from __future__ import annotations

from typing import Any

from .base import BaseToolAgent
from .exceptions import AgentConfigurationError


class AgentRegistry:
    def __init__(self) -> None:
        self._agents: dict[str, Any] = {}

    @property
    def names(self) -> tuple[str, ...]:
        return tuple(self._agents)

    def register(self, agent: Any) -> None:
        name = getattr(agent, "name", None)
        if not isinstance(name, str) or not name:
            raise AgentConfigurationError("Registered agent must have a stable name")
        if name in self._agents:
            raise AgentConfigurationError(f"Agent already registered: {name}")
        supported_interfaces = ("execute", "compose", "plan")
        if not any(callable(getattr(agent, interface, None)) for interface in supported_interfaces):
            raise AgentConfigurationError("Registered agent must expose execute, compose or plan")
        self._agents[name] = agent

    def get(self, name: str) -> Any:
        try:
            return self._agents[name]
        except KeyError as exc:
            raise AgentConfigurationError(f"Agent is not registered: {name}") from exc
