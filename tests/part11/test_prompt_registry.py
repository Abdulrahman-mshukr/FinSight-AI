import hashlib
import pytest
from finsight.llmops.prompt_registry import PromptRegistry, PromptRegistryError
from finsight.llmops.contracts import PromptDescriptor


def descriptor(root, content="approved template"):
    (root / "agent.v1.md").write_text(content, encoding="utf-8")
    digest = hashlib.sha256(content.encode("utf-8")).hexdigest()
    return PromptDescriptor(prompt_id="agent", version="v1", agent_name="risk", locale="en-GB", purpose="risk prompt", template_relative_path="agent.v1.md", content_sha256=digest, change_note="initial")


def test_prompt_load_verifies_hash(prompt_root):
    item = descriptor(prompt_root)
    assert PromptRegistry(prompt_root).load(item) == "approved template"


def test_prompt_tampering_is_detected(prompt_root):
    item = descriptor(prompt_root)
    (prompt_root / "agent.v1.md").write_text("modified", encoding="utf-8")
    with pytest.raises(PromptRegistryError):
        PromptRegistry(prompt_root).load(item)


def test_prompt_path_traversal_rejected():
    with pytest.raises(Exception):
        PromptDescriptor(prompt_id="p", version="v1", agent_name="risk", locale="en-GB", purpose="x", template_relative_path="../secret.md", content_sha256="0"*64, change_note="x")


def test_missing_prompt_rejected(prompt_root):
    item = PromptDescriptor(prompt_id="p", version="v1", agent_name="risk", locale="en-GB", purpose="x", template_relative_path="absent.md", content_sha256="0"*64, change_note="x")
    with pytest.raises(PromptRegistryError):
        PromptRegistry(prompt_root).load(item)


def test_prompt_verify_returns_false_on_hash_mismatch(prompt_root):
    item = descriptor(prompt_root)
    (prompt_root / "agent.v1.md").write_text("tampered", encoding="utf-8")
    assert PromptRegistry(prompt_root).verify(item) is False


def test_prompt_file_is_not_modified_by_registry(prompt_root):
    item = descriptor(prompt_root)
    before = (prompt_root / "agent.v1.md").read_bytes()
    PromptRegistry(prompt_root).load(item)
    assert (prompt_root / "agent.v1.md").read_bytes() == before


def test_prompt_descriptor_rejects_absolute_path():
    with pytest.raises(Exception):
        PromptDescriptor(prompt_id="p", version="v1", agent_name="risk", locale="en-GB", purpose="x", template_relative_path="C:/secret.md", content_sha256="0"*64, change_note="x")
