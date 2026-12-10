import json
import hashlib
from pathlib import Path
from finsight.llmops.contracts import PromptDescriptor
from finsight.llmops.prompt_registry import PromptRegistry

PAYLOAD_ROOT = Path(__file__).resolve().parents[2]


def test_prompt_catalog_contains_all_agents_and_locales():
    data = json.loads((PAYLOAD_ROOT / "config/llmops/prompt_catalog.json").read_text(encoding="utf-8"))
    assert len(data["prompts"]) == 16
    assert set(data["locales"]) == {"en-GB", "ar-SA"}


def test_all_catalogued_prompts_verify():
    data = json.loads((PAYLOAD_ROOT / "config/llmops/prompt_catalog.json").read_text(encoding="utf-8"))
    registry = PromptRegistry(PAYLOAD_ROOT / "prompts/llmops")
    for row in data["prompts"]:
        descriptor = PromptDescriptor(**row)
        assert registry.verify(descriptor)


def test_prompt_catalog_entries_are_unique():
    data = json.loads((PAYLOAD_ROOT / "config/llmops/prompt_catalog.json").read_text(encoding="utf-8"))
    keys = [(row["prompt_id"], row["version"]) for row in data["prompts"]]
    assert len(keys) == len(set(keys))


def test_prompt_catalog_has_no_automatic_activation():
    data = json.loads((PAYLOAD_ROOT / "config/llmops/prompt_catalog.json").read_text(encoding="utf-8"))
    assert data["activation"] == "not_approved_by_default"


def test_english_and_arabic_prompt_files_are_nonempty():
    for locale in ("en-GB", "ar-SA"):
        folder = PAYLOAD_ROOT / "prompts/llmops" / locale
        assert len(list(folder.glob("*.md"))) == 8
        assert all(path.read_text(encoding="utf-8").strip() for path in folder.glob("*.md"))
