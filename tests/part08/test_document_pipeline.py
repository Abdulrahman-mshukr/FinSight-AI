from pathlib import Path

import pytest

from finsight.rag.governance import DocumentGovernanceError
from finsight.rag.pipeline import DocumentIngestionError, ingest_document


def test_synthetic_document_ingestion_creates_immutable_artifacts(synthetic_project: Path, tmp_path: Path):
    source = tmp_path / "synthetic-report.txt"
    source.write_text("Synthetic Annual Report\n\nRevenue was USD 120 million in FY2025.", encoding="utf-8")
    result = ingest_document(source, synthetic_project, "synthetic-demo",
                             metadata={"issuer": "Example Holdings", "fiscal_year": 2025, "currency": "USD"})
    assert result["status"] == "completed"
    assert result["document"].is_synthetic is True
    assert result["manifest"]["chunk_count"] >= 1
    assert result["paths"]["raw"].is_file()


def test_ingestion_replay_is_idempotent(synthetic_project: Path, tmp_path: Path):
    source = tmp_path / "synthetic.txt"
    source.write_text("Synthetic revenue 120.", encoding="utf-8")
    first = ingest_document(source, synthetic_project, "synthetic-demo")
    second = ingest_document(source, synthetic_project, "synthetic-demo")
    assert first["manifest"] == second["manifest"]


def test_pending_user_upload_is_rejected_before_file_parse(synthetic_project: Path, tmp_path: Path):
    source = tmp_path / "not-even-a-file.pdf"
    source.write_bytes(b"no pdf")
    with pytest.raises(DocumentGovernanceError, match="pending"):
        ingest_document(source, synthetic_project, "user-upload-pending")


def test_non_extractable_document_is_rejected(synthetic_project: Path, tmp_path: Path):
    source = tmp_path / "empty-content.txt"
    source.write_text("\n\f\n", encoding="utf-8")
    with pytest.raises(DocumentIngestionError, match="no extractable"):
        ingest_document(source, synthetic_project, "synthetic-demo")


def test_existing_artifact_is_not_overwritten(synthetic_project: Path, tmp_path: Path):
    source = tmp_path / "synthetic.txt"
    source.write_text("Synthetic report content.", encoding="utf-8")
    first = ingest_document(source, synthetic_project, "synthetic-demo")
    first["paths"]["processed"].write_text("tampered", encoding="utf-8")
    with pytest.raises(DocumentIngestionError, match="refusing to overwrite"):
        ingest_document(source, synthetic_project, "synthetic-demo")
