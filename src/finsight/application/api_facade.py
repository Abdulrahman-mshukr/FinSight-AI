"""Application-level contract for API-facing domain adapters.

Concrete adapters should be supplied by a later wiring package. This module
intentionally avoids importing existing analytics, database, RAG, agent, or
reporting services at module import time.
"""
from dataclasses import dataclass
from typing import Any, Callable


@dataclass(frozen=True)
class DomainOperation:
    name: str
    handler: Callable[[dict[str, Any]], Any]
    requires_explicit_enablement: bool = False
    side_effects: bool = False


def validate_operation_binding(operation: DomainOperation) -> None:
    if operation.side_effects and not operation.requires_explicit_enablement:
        raise ValueError(
            f"Operation {operation.name!r} has side effects and must require explicit enablement."
        )
    if not callable(operation.handler):
        raise TypeError(f"Operation {operation.name!r} handler must be callable.")
