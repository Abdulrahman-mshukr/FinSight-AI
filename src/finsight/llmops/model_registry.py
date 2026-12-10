from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable

from .contracts import ModelDescriptor
from .storage import JsonlStoreError


class ModelRegistryError(ValueError):
    pass


class ModelRegistry:
    """Version-aware local model catalogue. Registration never loads model weights."""

    def __init__(self, registry_path: str | Path) -> None:
        self.path = Path(registry_path).resolve()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            self.path.write_text('{"schema_version":"v1","models":[]}\n', encoding="utf-8")

    def _load(self) -> dict:
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ModelRegistryError("model registry is unreadable") from exc
        if not isinstance(data, dict) or data.get("schema_version") != "v1" or not isinstance(data.get("models"), list):
            raise ModelRegistryError("model registry schema is invalid")
        return data

    def list_models(self) -> list[ModelDescriptor]:
        data = self._load()
        try:
            return [ModelDescriptor.model_validate(row) for row in data["models"]]
        except Exception as exc:
            raise ModelRegistryError("model registry contains an invalid record") from exc

    def get(self, model_id: str, model_revision: str | None = None) -> ModelDescriptor:
        matches = [m for m in self.list_models() if m.model_id == model_id and
                   (model_revision is None or m.model_revision == model_revision)]
        if len(matches) != 1:
            raise ModelRegistryError("model record not found or is ambiguous")
        return matches[0]

    def register(self, descriptor: ModelDescriptor) -> ModelDescriptor:
        data = self._load()
        rows = data["models"]
        for row in rows:
            if row.get("model_id") == descriptor.model_id and row.get("model_revision") == descriptor.model_revision:
                if row == descriptor.model_dump(mode="json"):
                    return descriptor
                raise ModelRegistryError("model revision is immutable; register a new revision identifier")
        rows.append(descriptor.model_dump(mode="json"))
        rows.sort(key=lambda row: (row["model_id"], row["model_revision"]))
        temp = self.path.with_suffix(self.path.suffix + ".tmp")
        temp.write_text(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        temp.replace(self.path)
        return descriptor

    def verify_artifact(self, descriptor: ModelDescriptor, artifact_root: str | Path) -> bool | None:
        if not descriptor.artifact_relative_path:
            return None
        root = Path(artifact_root).resolve()
        candidate = (root / descriptor.artifact_relative_path).resolve()
        try:
            candidate.relative_to(root)
        except ValueError as exc:
            raise ModelRegistryError("model artifact path escapes configured root") from exc
        if not candidate.is_file():
            return False
        import hashlib
        digest = hashlib.sha256(candidate.read_bytes()).hexdigest()
        return digest.lower() == (descriptor.weights_sha256 or "").lower()
