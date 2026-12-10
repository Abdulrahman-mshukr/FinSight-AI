import hashlib
import pytest
from finsight.llmops.model_registry import ModelRegistry, ModelRegistryError
from finsight.llmops.contracts import ModelDescriptor


def model(model_id="m1", revision="r1", **kw):
    values = {"model_id": model_id, "model_name": "qwen3:0.6b", "model_revision": revision, "category": "chat"}
    values.update(kw)
    return ModelDescriptor(**values)


def test_registry_initialises_empty(temp_root):
    registry = ModelRegistry(temp_root / "models.json")
    assert registry.list_models() == []


def test_register_and_get_model(temp_root):
    registry = ModelRegistry(temp_root / "models.json")
    registry.register(model())
    assert registry.get("m1", "r1").model_name == "qwen3:0.6b"


def test_register_is_idempotent_for_identical_record(temp_root):
    registry = ModelRegistry(temp_root / "models.json")
    item = model()
    registry.register(item)
    registry.register(item)
    assert len(registry.list_models()) == 1


def test_model_revision_is_immutable(temp_root):
    registry = ModelRegistry(temp_root / "models.json")
    registry.register(model())
    with pytest.raises(ModelRegistryError):
        registry.register(model(model_name="changed"))


def test_new_revision_can_be_registered(temp_root):
    registry = ModelRegistry(temp_root / "models.json")
    registry.register(model())
    registry.register(model(revision="r2"))
    assert len(registry.list_models()) == 2


def test_get_missing_model_fails(temp_root):
    registry = ModelRegistry(temp_root / "models.json")
    with pytest.raises(ModelRegistryError):
        registry.get("missing")


def test_verify_artifact_hash(tmp_path):
    artifact_root = tmp_path / "weights"
    artifact_root.mkdir()
    (artifact_root / "w.bin").write_bytes(b"weights")
    digest = hashlib.sha256(b"weights").hexdigest()
    item = model(weights_sha256=digest, artifact_relative_path="w.bin")
    assert ModelRegistry(tmp_path / "models.json").verify_artifact(item, artifact_root) is True


def test_verify_missing_artifact_is_false(tmp_path):
    item = model(weights_sha256="0" * 64, artifact_relative_path="missing.bin")
    assert ModelRegistry(tmp_path / "models.json").verify_artifact(item, tmp_path) is False


def test_model_descriptor_rejects_artifact_path_escape():
    with pytest.raises(Exception):
        model(weights_sha256="0" * 64, artifact_relative_path="../outside")


def test_registry_refuses_corrupt_schema(temp_root):
    path = temp_root / "models.json"
    path.parent.mkdir(parents=True)
    path.write_text('{"bad":true}', encoding="utf-8")
    with pytest.raises(ModelRegistryError):
        ModelRegistry(path).list_models()
