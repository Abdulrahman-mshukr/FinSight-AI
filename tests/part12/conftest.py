from __future__ import annotations

from datetime import date
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace

import pytest

from finsight.rag.contracts import DocumentMetadata, FinancialChunk, RankedChunk
from finsight.research_reporting.contracts import (
    EvidenceBundle,
    EvidenceReference,
    FinancialFact,
    FinancialFactPack,
    ResearchRequest,
    ResearchScopePolicy,
)


@pytest.fixture
def scope_policy():
    return ResearchScopePolicy(
        approved_company_ids=["SYNTH-001"],
        approved_source_ids=["synthetic-demo"],
        allow_synthetic_test_data=True,
    )


@pytest.fixture
def research_request():
    return ResearchRequest(
        report_type="company_research",
        subject="Synthetic Example Ltd",
        company_id="SYNTH-001",
        period_start=date(2025, 1, 1),
        period_end=date(2025, 12, 31),
        locale="en-GB",
    )


@pytest.fixture
def sample_evidence_reference():
    return EvidenceReference(
        evidence_id="chunk-001",
        source_id="synthetic-demo",
        company_id="SYNTH-001",
        document_id="doc-001",
        document_title="Synthetic Annual Report",
        file_sha256=sha256(b"synthetic report").hexdigest(),
        page_number=4,
        section="Financial performance",
        issuer="Synthetic Example Ltd",
        period="FY2025",
        currency="GBP",
        unit="millions",
        quoted_span="Revenue for the illustrative period was 125.0 million GBP.",
        retrieval_score=0.91,
        is_synthetic=True,
    )


@pytest.fixture
def evidence_bundle(sample_evidence_reference):
    return EvidenceBundle(query="Synthetic Example Ltd revenue", evidence=[sample_evidence_reference])


@pytest.fixture
def sample_fact():
    return FinancialFact(
        fact_id="fact-revenue-2025",
        metric_name="Revenue",
        value="125.0",
        currency="GBP",
        unit="millions",
        period="FY2025",
        evidence_ids=["chunk-001"],
    )


@pytest.fixture
def fact_pack(sample_fact):
    return FinancialFactPack(facts=[sample_fact])


@pytest.fixture
def fake_rag_service():
    from finsight.rag.contracts import DocumentMetadata, FinancialChunk, RankedChunk

    document = DocumentMetadata(
        document_id="doc-001", title="Synthetic Annual Report", source_id="synthetic-demo",
        file_sha256=sha256(b"synthetic report").hexdigest(), original_filename="annual.txt",
        media_type="text/plain", issuer="Synthetic Example Ltd", company_id="SYNTH-001",
        period="FY2025", currency="GBP", unit="millions", language="en", is_synthetic=True,
    )
    chunk = FinancialChunk(
        chunk_id="chunk-001", document_id="doc-001", chunk_index=0, chunk_type="text",
        content="Revenue for the illustrative period was 125.0 million GBP.", page_number=4,
        section="Financial performance", table_title=None, source_file_hash=document.file_sha256,
        issuer=document.issuer, company_id=document.company_id, currency="GBP", unit="millions",
        language="en", is_synthetic=True,
    )

    class FakeRag:
        def __init__(self):
            self._documents = {document.document_id: document}
            self.calls = []

        def retrieve(self, query, *, metadata_filters=None):
            self.calls.append((query, metadata_filters))
            return [RankedChunk(chunk=chunk, score=0.91)]

    return FakeRag()
