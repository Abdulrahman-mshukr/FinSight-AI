import json

from finsight.rag.config import load_rag_policy


def test_rag_policy_is_local_synthetic_only(tmp_path):
    path = tmp_path / "config" / "rag"
    path.mkdir(parents=True)
    config = {"schema_version": 1, "limits": {"max_file_bytes": 1000},
              "source_policy": {"allow_real_user_upload": False}}
    (path / "rag_policy.json").write_text(json.dumps(config), encoding="utf-8")
    loaded = load_rag_policy(tmp_path)
    assert loaded["source_policy"]["allow_real_user_upload"] is False


def test_unsupported_policy_schema_fails(tmp_path):
    import pytest
    path = tmp_path / "config" / "rag"
    path.mkdir(parents=True)
    (path / "rag_policy.json").write_text('{"schema_version":2}', encoding="utf-8")
    with pytest.raises(ValueError, match="schema"):
        load_rag_policy(tmp_path)
