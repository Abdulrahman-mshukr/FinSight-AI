from __future__ import annotations

from pathlib import Path

from finsight.ingestion.source_registry import (
    SourceCard, SourceRegistryError, USER_UPLOAD_ACTIONS, load_source_card,
)


class DocumentGovernanceError(PermissionError):
    """Document processing is not permitted by the project's source registry."""


def authorize_document_ingestion(project_root: str | Path, source_id: str) -> tuple[SourceCard, bool]:
    try:
        card = load_source_card(Path(project_root), source_id)
        if card.source_type == "synthetic":
            card.require_approved({"local_test_ingestion", "local_archive", "local_normalization"})
            if card.allowed_use != "internal_testing_only":
                raise DocumentGovernanceError("Synthetic document source is not restricted to internal testing")
            return card, True
        if card.source_type == "user_upload":
            card.require_approved(USER_UPLOAD_ACTIONS)
            return card, False
        raise DocumentGovernanceError("This document source type is not enabled for Part 08 ingestion")
    except SourceRegistryError as exc:
        raise DocumentGovernanceError(str(exc)) from exc
