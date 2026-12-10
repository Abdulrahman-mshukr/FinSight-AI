from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from .contracts import EvaluationDataset


class DatasetRegistryError(ValueError):
    pass


def canonical_json_bytes(value: Any) -> bytes:
    try:
        return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise DatasetRegistryError("dataset must be finite JSON-compatible data") from exc


def dataset_sha256(dataset: EvaluationDataset | dict[str, Any]) -> str:
    value = dataset.model_dump(mode="json") if isinstance(dataset, EvaluationDataset) else dataset
    return hashlib.sha256(canonical_json_bytes(value)).hexdigest()


class EvaluationDatasetRegistry:
    """Loads and validates versioned local datasets; it never fetches remote content."""

    def load(self, path: str | Path) -> tuple[EvaluationDataset, str]:
        source = Path(path)
        if not source.is_file():
            raise DatasetRegistryError(f"evaluation dataset does not exist: {source}")
        try:
            raw = json.loads(source.read_text(encoding="utf-8"))
            dataset = EvaluationDataset.model_validate(raw)
        except (json.JSONDecodeError, ValidationError) as exc:
            raise DatasetRegistryError("evaluation dataset failed schema validation") from exc
        if not dataset.synthetic_only:
            raise DatasetRegistryError("Part 10 local registry accepts synthetic-only datasets in this implementation")
        return dataset, dataset_sha256(dataset)

    def validate_mapping(self, raw: dict[str, Any]) -> tuple[EvaluationDataset, str]:
        try:
            dataset = EvaluationDataset.model_validate(raw)
        except ValidationError as exc:
            raise DatasetRegistryError("evaluation dataset failed schema validation") from exc
        if not dataset.synthetic_only:
            raise DatasetRegistryError("dataset is not marked synthetic_only")
        return dataset, dataset_sha256(dataset)
