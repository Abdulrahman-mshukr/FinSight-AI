from types import SimpleNamespace

import pytest

from finsight.research_reporting.evidence import EvidenceBuilder
from finsight.research_reporting.exceptions import (
    EvidenceGovernanceError, EvidenceInferencePermissionError, EvidenceInterfaceError,
)
from finsight.research_reporting.contracts import ResearchScopePolicy


def test_evidence_builder_blocks_query_embedding_without_explicit_permission(fake_rag_service, scope_policy):
    with pytest.raises(EvidenceInferencePermissionError):
        EvidenceBuilder().build("revenue", fake_rag_service, scope_policy)
    assert fake_rag_service.calls == []


def test_evidence_builder_uses_existing_part08_retrieve(fake_rag_service, scope_policy):
    bundle = EvidenceBuilder().build(
        "revenue", fake_rag_service, scope_policy, metadata_filters={"company_id": "SYNTH-001"},
        allow_embedding_inference=True,
    )
    assert len(bundle.evidence) == 1
    assert bundle.evidence[0].evidence_id == "chunk-001"
    assert fake_rag_service.calls[0][1] == {"company_id": "SYNTH-001"}


def test_evidence_builder_preserves_page_hash_and_source(fake_rag_service, scope_policy):
    item = EvidenceBuilder().build("revenue", fake_rag_service, scope_policy, allow_embedding_inference=True).evidence[0]
    assert item.page_number == 4
    assert len(item.file_sha256) == 64
    assert item.source_id == "synthetic-demo"


def test_evidence_builder_excludes_prompt_injection_chunks(fake_rag_service, scope_policy):
    original = fake_rag_service.retrieve
    def retrieve(query, *, metadata_filters=None):
        rows = original(query, metadata_filters=metadata_filters)
        chunk = rows[0].chunk
        flagged = chunk.__class__(**{**chunk.__dict__, "contains_prompt_injection": True})
        return [rows[0].__class__(chunk=flagged, score=rows[0].score)]
    fake_rag_service.retrieve = retrieve
    bundle = EvidenceBuilder().build("revenue", fake_rag_service, scope_policy, allow_embedding_inference=True)
    assert not bundle.evidence
    assert bundle.excluded_injection_ids == ["chunk-001"]


def test_evidence_builder_blocks_unapproved_source(fake_rag_service):
    policy = ResearchScopePolicy(approved_source_ids=["another-source"], allow_synthetic_test_data=True)
    with pytest.raises(EvidenceGovernanceError):
        EvidenceBuilder().build("revenue", fake_rag_service, policy, allow_embedding_inference=True)


def test_evidence_builder_blocks_synthetic_by_default(fake_rag_service):
    policy = ResearchScopePolicy(approved_source_ids=["synthetic-demo"], allow_synthetic_test_data=False)
    with pytest.raises(EvidenceGovernanceError):
        EvidenceBuilder().build("revenue", fake_rag_service, policy, allow_embedding_inference=True)


def test_evidence_builder_rejects_missing_retrieve_interface(scope_policy):
    with pytest.raises(EvidenceInterfaceError):
        EvidenceBuilder().build("revenue", object(), scope_policy)


def test_evidence_builder_rejects_missing_document_catalogue(scope_policy):
    class NoCatalogue:
        def retrieve(self, query, *, metadata_filters=None):
            return []
    with pytest.raises(EvidenceInterfaceError):
        EvidenceBuilder().build("revenue", NoCatalogue(), scope_policy, allow_embedding_inference=True)


def test_evidence_builder_rejects_empty_query(fake_rag_service, scope_policy):
    with pytest.raises(ValueError):
        EvidenceBuilder().build(" ", fake_rag_service, scope_policy)


def test_evidence_builder_caps_evidence_count(fake_rag_service):
    policy = ResearchScopePolicy(approved_company_ids=["SYNTH-001"], approved_source_ids=["synthetic-demo"], allow_synthetic_test_data=True, max_evidence_items=1)
    bundle = EvidenceBuilder().build("revenue", fake_rag_service, policy, allow_embedding_inference=True)
    assert len(bundle.evidence) == 1
