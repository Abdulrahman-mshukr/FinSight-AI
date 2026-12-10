import json
import pytest
from finsight.llmops.storage import LocalJsonlStore, JsonlStoreError


def test_append_and_read_jsonl(temp_root):
    store = LocalJsonlStore(temp_root)
    store.append("events/test.jsonl", {"value": 1})
    assert store.read("events/test.jsonl") == [{"value": 1}]


def test_missing_jsonl_returns_empty(temp_root):
    assert LocalJsonlStore(temp_root).read("missing.jsonl") == []


def test_absolute_path_rejected(temp_root):
    with pytest.raises(JsonlStoreError):
        LocalJsonlStore(temp_root).resolve(str(temp_root / "x.jsonl"))


def test_parent_traversal_rejected(temp_root):
    with pytest.raises(JsonlStoreError):
        LocalJsonlStore(temp_root).resolve("../escape.jsonl")


def test_blank_path_rejected(temp_root):
    with pytest.raises(JsonlStoreError):
        LocalJsonlStore(temp_root).resolve(" ")


def test_non_mapping_record_rejected(temp_root):
    with pytest.raises(JsonlStoreError):
        LocalJsonlStore(temp_root).append("x.jsonl", "not a mapping")


def test_non_finite_json_rejected(temp_root):
    with pytest.raises(JsonlStoreError):
        LocalJsonlStore(temp_root).append("x.jsonl", {"x": float("nan")})


def test_malformed_jsonl_detected(temp_root):
    store = LocalJsonlStore(temp_root)
    target = store.resolve("x.jsonl")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("{bad}\n", encoding="utf-8")
    with pytest.raises(JsonlStoreError):
        store.read("x.jsonl")
