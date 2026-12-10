from contextlib import contextmanager

from finsight.research_reporting.contracts import ReportDraft
from finsight.research_reporting.llmops_adapter import Part11LLMOpsAdapter
from finsight.research_reporting.service import ResearchReportingService


class FakeRecorder:
    def __init__(self):
        self.seen = []

    @contextmanager
    def span(self, component, operation, *, tags=None):
        self.seen.append((component, operation, tags or {}))
        yield


def test_part11_references_are_metadata_only():
    references = Part11LLMOpsAdapter.references(model_id="local-model", model_revision="r1", prompt_id="reporting", prompt_version="v1")
    assert references.model_id == "local-model"
    assert references.prompt_version == "v1"


def test_part11_metadata_trace_records_only_safe_counts(scope_policy, research_request, evidence_bundle, fact_pack):
    recorder = FakeRecorder()
    report = ResearchReportingService(scope_policy, trace_recorder=recorder).create_report(
        research_request, ReportDraft(executive_summary="PRIVATE CONTENT MUST NOT ENTER TAGS"), evidence_bundle, fact_pack,
    )
    assert recorder.seen
    tags = recorder.seen[0][2]
    assert tags["report_id"] == report.report_id
    assert "PRIVATE CONTENT MUST NOT ENTER TAGS" not in repr(tags)


def test_part11_adapter_does_not_require_a_model_or_provider():
    refs = Part11LLMOpsAdapter.references()
    assert refs.model_id is None
    assert refs.prompt_id is None


def test_part11_adapter_verifies_prompt_through_read_only_registry(tmp_path):
    from hashlib import sha256
    from pathlib import Path
    from finsight.llmops.contracts import PromptDescriptor
    from finsight.llmops.prompt_registry import PromptRegistry

    prompt_root = tmp_path / "prompts"
    prompt_root.mkdir()
    content = "Use only supplied facts and cite each material claim."
    (prompt_root / "reporting.md").write_text(content, encoding="utf-8")
    descriptor = PromptDescriptor(
        prompt_id="part12-reporting", version="v1", agent_name="reporting", locale="en-GB",
        purpose="Test-only report template", template_relative_path="reporting.md",
        content_sha256=sha256(content.encode("utf-8")).hexdigest(), change_note="Synthetic unit test.",
    )
    assert Part11LLMOpsAdapter.verify_prompt(PromptRegistry(prompt_root), descriptor) is True


def test_part11_adapter_rejects_prompt_hash_mismatch(tmp_path):
    from finsight.llmops.contracts import PromptDescriptor
    from finsight.llmops.prompt_registry import PromptRegistry

    prompt_root = tmp_path / "prompts"
    prompt_root.mkdir()
    (prompt_root / "reporting.md").write_text("different content", encoding="utf-8")
    descriptor = PromptDescriptor(
        prompt_id="part12-reporting", version="v1", agent_name="reporting", locale="en-GB",
        purpose="Test-only report template", template_relative_path="reporting.md",
        content_sha256="a" * 64, change_note="Synthetic unit test.",
    )
    assert Part11LLMOpsAdapter.verify_prompt(PromptRegistry(prompt_root), descriptor) is False
