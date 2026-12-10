from __future__ import annotations

import json
from pathlib import Path

import pytest

from finsight.ingestion.source_registry import (
    INGESTION_ACTIONS,
    SourceCard,
    SourceRegistryError,
    load_source_card,
)


def test_synthetic_source_is_approved_only_for_local_test_actions(project_root: Path):
    card = load_source_card(project_root, "synthetic-demo")
    card.require_approved(INGESTION_ACTIONS)
    with pytest.raises(SourceRegistryError, match="not approved for required action"):
        card.require_approved({"local_database_storage"})


def test_pending_source_cannot_declare_permitted_actions(project_root: Path):
    path = project_root / "config" / "financial_data" / "source_registry.json"
    document = json.loads(path.read_text(encoding="utf-8"))
    document["sources"][1]["permitted_actions"] = ["local_archive"]
    path.write_text(json.dumps(document), encoding="utf-8")
    with pytest.raises(SourceRegistryError, match="Pending or rejected"):
        load_source_card(project_root, "user-upload-pending")


def test_approved_source_requires_approval_identity_and_reference(project_root: Path):
    path = project_root / "config" / "financial_data" / "source_registry.json"
    document = json.loads(path.read_text(encoding="utf-8"))
    document["sources"][0]["approval_reference"] = ""
    path.write_text(json.dumps(document), encoding="utf-8")
    with pytest.raises(SourceRegistryError, match="missing or blank fields"):
        load_source_card(project_root, "synthetic-demo")


def test_unknown_permitted_action_is_rejected(project_root: Path):
    path = project_root / "config" / "financial_data" / "source_registry.json"
    document = json.loads(path.read_text(encoding="utf-8"))
    document["sources"][0]["permitted_actions"].append("everything")
    path.write_text(json.dumps(document), encoding="utf-8")
    with pytest.raises(SourceRegistryError, match="Unsupported permitted action"):
        load_source_card(project_root, "synthetic-demo")


def test_source_rights_status_is_normalized():
    raw = {
        "source_id": "sample-source",
        "display_name": "Sample",
        "source_type": "synthetic",
        "rights_status": " APPROVED ",
        "allowed_use": "internal testing",
        "attribution": "local",
        "source_url": "local://sample",
        "retrieval_method": "local",
        "license_or_terms": "local test",
        "approved_by": "owner",
        "approval_reference": "REF-1",
        "notes": "test only",
        "permitted_actions": ["local_test_ingestion"],
    }
    card = SourceCard.from_mapping(raw)
    assert card.rights_status == "approved"


def test_source_identity_fields_match_database_limits():
    raw = {
        "source_id": "sample-source",
        "display_name": "X" * 201,
        "source_type": "synthetic",
        "rights_status": "approved",
        "allowed_use": "internal testing",
        "attribution": "local",
        "source_url": "local://sample",
        "retrieval_method": "local",
        "license_or_terms": "local test",
        "approved_by": "owner",
        "approval_reference": "REF-1",
        "notes": "test only",
        "permitted_actions": ["local_test_ingestion"],
    }
    with pytest.raises(SourceRegistryError, match="display_name exceeds"):
        SourceCard.from_mapping(raw)
