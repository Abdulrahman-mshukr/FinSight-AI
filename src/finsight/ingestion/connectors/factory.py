from __future__ import annotations

from pathlib import Path
from typing import Any

from .csv_upload import LocalCsvUploadConnector
from .sec_edgar import SecEdgarConnector


class ConnectorFactoryError(ValueError):
    pass


def build_connector(source_id: str, project_root: Path, **options: Any):
    """Build a source-specific connector without triggering I/O or approving rights."""
    if source_id == "user-upload-pending":
        return LocalCsvUploadConnector(project_root, source_id=source_id)
    if source_id == "sec-edgar-candidate":
        user_agent = options.pop("user_agent", "")
        return SecEdgarConnector(project_root, user_agent=user_agent, **options)
    raise ConnectorFactoryError(f"No connector is registered for source_id '{source_id}'")
