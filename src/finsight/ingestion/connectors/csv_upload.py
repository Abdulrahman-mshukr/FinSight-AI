from __future__ import annotations

from pathlib import Path
from typing import Any

from ..pipeline import IngestionError, ingest_csv
from ..source_registry import USER_UPLOAD_ACTIONS


class LocalCsvUploadConnector:
    """Local-only user-upload connector. Rights must be approved per source first."""

    provider_name = "Local user-provided CSV"

    def __init__(self, project_root: Path, source_id: str = "user-upload-pending") -> None:
        self.project_root = Path(project_root).resolve()
        self.source_id = source_id

    def import_file(self, input_path: Path, max_file_bytes: int = 50 * 1024 * 1024) -> dict[str, Any]:
        try:
            return ingest_csv(
                Path(input_path),
                self.project_root,
                self.source_id,
                max_file_bytes=max_file_bytes,
                required_actions=USER_UPLOAD_ACTIONS,
            )
        except IngestionError:
            raise
