import json
import pytest
from pydantic import ValidationError

from finsight.evaluation.datasets import DatasetRegistryError, EvaluationDatasetRegistry, dataset_sha256


def test_registry_loads_synthetic_json_dataset(tmp_path):
    path = tmp_path / "dataset.json"
    path.write_text(json.dumps({
        "dataset_id": "d", "version": "1", "description": "synthetic",
        "synthetic_only": True, "cases": [{"case_id": "c", "task_category": "runtime", "dataset_version": "1"}]
    }), encoding="utf-8")
    dataset, digest = EvaluationDatasetRegistry().load(path)
    assert dataset.dataset_id == "d"
    assert len(digest) == 64


def test_registry_rejects_missing_file(tmp_path):
    with pytest.raises(DatasetRegistryError, match="does not exist"):
        EvaluationDatasetRegistry().load(tmp_path / "missing.json")


def test_registry_rejects_invalid_json(tmp_path):
    path = tmp_path / "bad.json"
    path.write_text("{bad", encoding="utf-8")
    with pytest.raises(DatasetRegistryError, match="schema validation"):
        EvaluationDatasetRegistry().load(path)


def test_registry_rejects_non_synthetic_dataset(tmp_path):
    path = tmp_path / "real.json"
    path.write_text(json.dumps({
        "dataset_id": "d", "version": "1", "description": "not synthetic",
        "synthetic_only": False,
        "cases": [{"case_id": "c", "task_category": "runtime", "dataset_version": "1"}]
    }), encoding="utf-8")
    with pytest.raises(DatasetRegistryError, match="synthetic-only"):
        EvaluationDatasetRegistry().load(path)


def test_dataset_hash_is_stable_for_same_model(synthetic_dataset):
    assert dataset_sha256(synthetic_dataset) == dataset_sha256(synthetic_dataset)


def test_dataset_hash_changes_when_content_changes(synthetic_dataset):
    before = dataset_sha256(synthetic_dataset)
    modified = synthetic_dataset.model_copy(update={"description": "changed"})
    assert before != dataset_sha256(modified)


def test_registry_mapping_validation(synthetic_dataset):
    mapped, digest = EvaluationDatasetRegistry().validate_mapping(synthetic_dataset.model_dump(mode="json"))
    assert mapped.version == "test-1"
    assert len(digest) == 64


def test_registry_rejects_nan_in_canonical_json():
    from finsight.evaluation.datasets import canonical_json_bytes
    with pytest.raises(DatasetRegistryError, match="finite"):
        canonical_json_bytes({"value": float("nan")})
