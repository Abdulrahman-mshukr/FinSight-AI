from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable

_SOURCE_ID_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{1,79}$")
_ALLOWED_RIGHTS = {"approved", "pending", "rejected"}
_ALLOWED_ACTIONS = {
    "local_test_ingestion",
    "local_user_upload",
    "local_database_storage",
    "local_archive",
    "local_normalization",
    "external_api_retrieval",
    "redistribution",
    "model_training",
    "commercial_use",
}
INGESTION_ACTIONS = frozenset(
    {"local_test_ingestion", "local_archive", "local_normalization"}
)
USER_UPLOAD_ACTIONS = frozenset(
    {"local_user_upload", "local_archive", "local_normalization"}
)


class SourceRegistryError(ValueError):
    """Raised when source registration or approval metadata is invalid."""


@dataclass(frozen=True)
class SourceCard:
    source_id: str
    display_name: str
    source_type: str
    rights_status: str
    allowed_use: str
    attribution: str
    source_url: str
    retrieval_method: str
    license_or_terms: str
    approved_by: str
    approval_reference: str
    notes: str
    permitted_actions: tuple[str, ...]

    @classmethod
    def from_mapping(cls, value: dict[str, Any]) -> "SourceCard":
        if not isinstance(value, dict):
            raise SourceRegistryError("Source card must be a JSON object")

        string_fields = (
            "source_id", "display_name", "source_type", "rights_status",
            "allowed_use", "attribution", "source_url", "retrieval_method",
            "license_or_terms", "approved_by", "approval_reference", "notes",
        )
        missing = [
            key for key in string_fields
            if not isinstance(value.get(key), str) or not value[key].strip()
        ]

        raw_status = value.get("rights_status")
        rights_status = raw_status.strip().lower() if isinstance(raw_status, str) else ""
        if rights_status in {"pending", "rejected"}:
            missing = [key for key in missing if key not in {"approved_by", "approval_reference"}]
        if missing:
            raise SourceRegistryError(
                "Source card has missing or blank fields: " + ", ".join(missing)
            )
        if rights_status not in _ALLOWED_RIGHTS:
            raise SourceRegistryError(f"Unsupported rights_status: {rights_status}")

        permitted = value.get("permitted_actions")
        if not isinstance(permitted, list) or any(
            not isinstance(item, str) or not item.strip() for item in permitted
        ):
            raise SourceRegistryError("permitted_actions must be a list of non-empty strings")
        normalized_actions = tuple(item.strip() for item in permitted)
        if len(set(normalized_actions)) != len(normalized_actions):
            raise SourceRegistryError("permitted_actions contains duplicate entries")
        unknown_actions = sorted(set(normalized_actions) - _ALLOWED_ACTIONS)
        if unknown_actions:
            raise SourceRegistryError(
                "Unsupported permitted action(s): " + ", ".join(unknown_actions)
            )
        if rights_status != "approved" and normalized_actions:
            raise SourceRegistryError(
                "Pending or rejected sources must not declare permitted actions"
            )
        if rights_status == "approved" and not normalized_actions:
            raise SourceRegistryError(
                "An approved source must declare at least one permitted action"
            )

        length_limits = {"display_name": 200, "source_type": 60, "approved_by": 200, "approval_reference": 200}
        for field, maximum in length_limits.items():
            if len(value[field].strip()) > maximum:
                raise SourceRegistryError(f"{field} exceeds its maximum database length of {maximum} characters")

        source_id = value["source_id"].strip()
        if not _SOURCE_ID_RE.fullmatch(source_id):
            raise SourceRegistryError(
                "source_id must use 2-80 lowercase letters, digits, dots, underscores, or hyphens"
            )

        normalized = {key: value[key].strip() for key in string_fields}
        normalized["rights_status"] = rights_status
        normalized["permitted_actions"] = normalized_actions
        return cls(**normalized)

    def require_approved(self, required_actions: Iterable[str] = ()) -> None:
        if self.rights_status != "approved":
            raise SourceRegistryError(
                f"Source '{self.source_id}' is '{self.rights_status}', not approved; ingestion is blocked."
            )
        if not self.allowed_use or not self.attribution or not self.license_or_terms:
            raise SourceRegistryError(
                "An approved source must record allowed use, attribution, and license/terms."
            )
        if not self.approved_by or not self.approval_reference:
            raise SourceRegistryError(
                "An approved source must record approver and approval reference."
            )
        requested = set(required_actions)
        unknown = requested - _ALLOWED_ACTIONS
        if unknown:
            raise SourceRegistryError(
                "Unsupported requested action(s): " + ", ".join(sorted(unknown))
            )
        missing_actions = requested - set(self.permitted_actions)
        if missing_actions:
            raise SourceRegistryError(
                "Source is not approved for required action(s): "
                + ", ".join(sorted(missing_actions))
            )


def load_source_card(project_root: Path, source_id: str) -> SourceCard:
    registry_path = project_root / "config" / "financial_data" / "source_registry.json"
    if not registry_path.is_file():
        raise SourceRegistryError(f"Source registry not found: {registry_path}")
    try:
        document = json.loads(registry_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise SourceRegistryError(f"Cannot read source registry: {exc}") from exc
    if not isinstance(document, dict) or document.get("schema_version") != 1:
        raise SourceRegistryError("Unsupported or malformed source registry document")
    sources = document.get("sources")
    if not isinstance(sources, list):
        raise SourceRegistryError("Unsupported or malformed source registry document")
    matches = [
        item for item in sources
        if isinstance(item, dict) and item.get("source_id") == source_id
    ]
    if len(matches) != 1:
        raise SourceRegistryError(
            f"Expected exactly one registry entry for '{source_id}', found {len(matches)}"
        )
    return SourceCard.from_mapping(matches[0])
