import json
import pytest
from finsight.llmops.governance import LLMOpsPolicy, LLMOpsPolicyError, load_policy


def test_default_policy_is_local_only():
    policy = LLMOpsPolicy()
    assert policy.local_only and not policy.allow_remote_endpoints


def test_policy_allows_approved_loopback_provider():
    LLMOpsPolicy().validate_provider("local_ollama_chat", "http://127.0.0.1:11434")


@pytest.mark.parametrize("url", ["https://localhost:11434", "http://example.com", "http://10.0.0.2:11434"])
def test_policy_rejects_non_loopback_url(url):
    with pytest.raises(LLMOpsPolicyError):
        LLMOpsPolicy().validate_provider("local_ollama_chat", url)


def test_policy_rejects_non_allowlisted_provider():
    with pytest.raises(LLMOpsPolicyError):
        LLMOpsPolicy().validate_provider("cloud_provider", "http://localhost:11434")


def test_policy_rejects_remote_enabled_config():
    with pytest.raises(Exception):
        LLMOpsPolicy(allow_remote_endpoints=True)


def test_policy_rejects_raw_prompt_logging():
    with pytest.raises(Exception):
        LLMOpsPolicy(allow_raw_prompt_logging=True)


def test_policy_loads_json(tmp_path):
    path = tmp_path / "policy.json"
    path.write_text(json.dumps(LLMOpsPolicy().model_dump()), encoding="utf-8")
    assert load_policy(path).require_human_release_approval


def test_policy_invalid_json_fails(tmp_path):
    path = tmp_path / "policy.json"
    path.write_text("{bad", encoding="utf-8")
    with pytest.raises(LLMOpsPolicyError):
        load_policy(path)
