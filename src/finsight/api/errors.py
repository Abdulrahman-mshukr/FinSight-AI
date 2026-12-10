"""Stable API error contract."""
from dataclasses import dataclass
from typing import Any


@dataclass
class ApiProblem(Exception):
    status_code: int
    code: str
    message: str
    details: dict[str, Any] | None = None

    def __str__(self) -> str:
        return self.message
