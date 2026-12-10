from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from .contracts import AgentGraphVersion


class AgentGraphRegistryError(ValueError):
    pass


def graph_fingerprint(graph_definition: dict[str, Any]) -> str:
    payload = json.dumps(graph_definition, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


class AgentGraphRegistry:
    """Append-only graph-version manifest; does not execute or activate graphs."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path).resolve()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            self.path.write_text('{"schema_version":"v1","versions":[]}\n', encoding="utf-8")

    def _load(self) -> dict:
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise AgentGraphRegistryError("graph registry is unreadable") from exc
        if not isinstance(data, dict) or data.get("schema_version") != "v1" or not isinstance(data.get("versions"), list):
            raise AgentGraphRegistryError("graph registry schema is invalid")
        return data

    def register(self, definition: dict[str, Any], *, graph_id: str, version: str,
                 agent_names: list[str], tool_schema_versions: dict[str, str], description: str) -> AgentGraphVersion:
        digest = graph_fingerprint(definition)
        record = AgentGraphVersion(graph_id=graph_id, version=version, agent_names=agent_names,
                                   tool_schema_versions=tool_schema_versions,
                                   graph_config_sha256=digest, description=description)
        data = self._load()
        key = (graph_id, version)
        for row in data["versions"]:
            if (row.get("graph_id"), row.get("version")) == key:
                existing = AgentGraphVersion.model_validate(row)
                if existing == record:
                    return existing
                raise AgentGraphRegistryError("graph version is immutable; register a new version")
        data["versions"].append(record.model_dump(mode="json"))
        data["versions"].sort(key=lambda row: (row["graph_id"], row["version"]))
        temp = self.path.with_suffix(self.path.suffix + ".tmp")
        temp.write_text(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        temp.replace(self.path)
        return record

    def list_versions(self) -> list[AgentGraphVersion]:
        try:
            return [AgentGraphVersion.model_validate(row) for row in self._load()["versions"]]
        except Exception as exc:
            raise AgentGraphRegistryError("graph registry has invalid version data") from exc
