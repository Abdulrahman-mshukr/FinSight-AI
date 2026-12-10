from __future__ import annotations

import json
import hashlib
from pathlib import Path

import pytest

from finsight.rag.contracts import DocumentMetadata, FinancialChunk, ParsedPage


@pytest.fixture
def synthetic_project(tmp_path: Path) -> Path:
    registry = tmp_path / "config" / "financial_data"
    registry.mkdir(parents=True)
    payload = {
        "schema_version": 1,
        "sources": [{
            "source_id": "synthetic-demo", "display_name": "Synthetic demonstration dataset",
            "source_type": "synthetic", "rights_status": "approved",
            "allowed_use": "internal_testing_only",
            "attribution": "Synthetic fixture generated locally.",
            "source_url": "not-applicable://generated-locally",
            "retrieval_method": "locally-generated-test-document",
            "license_or_terms": "Synthetic test data; no third-party dataset.",
            "approved_by": "project-owner", "approval_reference": "TEST-ONLY",
            "notes": "Unit-test fixture only.",
            "permitted_actions": ["local_test_ingestion", "local_archive", "local_normalization"],
        }, {
            "source_id": "user-upload-pending", "display_name": "User upload pending",
            "source_type": "user_upload", "rights_status": "pending",
            "allowed_use": "pending_review", "attribution": "Pending",
            "source_url": "not-yet-provided://pending", "retrieval_method": "manual-upload",
            "license_or_terms": "Pending", "approved_by": "", "approval_reference": "",
            "notes": "Pending test source", "permitted_actions": [],
        }],
    }
    (registry / "source_registry.json").write_text(json.dumps(payload), encoding="utf-8")
    return tmp_path


@pytest.fixture
def sample_document() -> DocumentMetadata:
    digest = hashlib.sha256(b"synthetic financial report").hexdigest()
    return DocumentMetadata(
        document_id="doc-001", title="Synthetic Annual Report", source_id="synthetic-demo",
        file_sha256=digest, original_filename="annual.txt", media_type="text/plain",
        issuer="Example Holdings", company_id="EXAMPLE", ticker="EXM",
        period="FY2025", fiscal_year=2025, fiscal_period="FY", currency="USD",
        unit="USD millions", language="en-GB", is_synthetic=True,
    )


@pytest.fixture
def sample_chunks(sample_document: DocumentMetadata) -> tuple[FinancialChunk, ...]:
    return (
        FinancialChunk(
            chunk_id="chunk-1", document_id=sample_document.document_id, chunk_index=0,
            chunk_type="text", content="Revenue increased to USD 120 million in FY2025.",
            page_number=2, section="Financial highlights", table_title=None,
            source_file_hash=sample_document.file_sha256, issuer=sample_document.issuer,
            company_id=sample_document.company_id, fiscal_year=2025, fiscal_period="FY",
            currency="USD", unit="USD millions", language="en-GB", is_synthetic=True,
        ),
        FinancialChunk(
            chunk_id="chunk-2", document_id=sample_document.document_id, chunk_index=1,
            chunk_type="table", content="TABLE: Revenue\nYear | Revenue\n2025 | 120",
            page_number=3, section="Income statement", table_title="Revenue",
            table_headers=("Year", "Revenue"), source_file_hash=sample_document.file_sha256,
            issuer=sample_document.issuer, company_id=sample_document.company_id,
            fiscal_year=2025, fiscal_period="FY", currency="USD", unit="USD millions",
            language="en-GB", is_synthetic=True,
        ),
    )
