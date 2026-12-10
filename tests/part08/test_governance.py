import pytest

from finsight.rag.governance import DocumentGovernanceError, authorize_document_ingestion


def test_synthetic_source_is_authorized_for_internal_test_only(synthetic_project):
    card, synthetic = authorize_document_ingestion(synthetic_project, "synthetic-demo")
    assert card.source_id == "synthetic-demo"
    assert synthetic is True


def test_pending_user_upload_is_blocked(synthetic_project):
    with pytest.raises(DocumentGovernanceError, match="pending"):
        authorize_document_ingestion(synthetic_project, "user-upload-pending")


def test_unknown_source_is_blocked(synthetic_project):
    with pytest.raises(DocumentGovernanceError, match="found 0"):
        authorize_document_ingestion(synthetic_project, "not-registered")


def test_non_document_source_type_is_blocked(synthetic_project):
    import json
    path = synthetic_project / "config" / "financial_data" / "source_registry.json"
    data = json.loads(path.read_text())
    item = dict(data["sources"][0])
    item["source_id"] = "other-source"
    item["source_type"] = "regulatory_public_data"
    data["sources"].append(item)
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(DocumentGovernanceError, match="not enabled"):
        authorize_document_ingestion(synthetic_project, "other-source")
