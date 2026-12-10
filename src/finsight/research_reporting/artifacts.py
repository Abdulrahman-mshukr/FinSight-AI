from __future__ import annotations

from pathlib import Path
from typing import Literal

from .contracts import ReportArtifact
from .exceptions import ReportArtifactError
from .renderers import render_report


class ReportArtifactWriter:
    """Writes a new local report file and refuses to overwrite an existing path."""

    @staticmethod
    def write(
        report: ReportArtifact,
        output_directory: str | Path,
        format: Literal["json", "markdown", "html"],
        *,
        project_root: str | Path,
    ) -> Path:
        allowed_root = Path(project_root).resolve()
        root = Path(output_directory)
        if not root.is_absolute():
            root = allowed_root / root
        root = root.resolve()
        try:
            root.relative_to(allowed_root)
        except ValueError as exc:
            raise ReportArtifactError("report output directory must remain inside the approved project root") from exc
        root.mkdir(parents=True, exist_ok=True)
        extension = {"json": ".json", "markdown": ".md", "html": ".html"}.get(format)
        if extension is None:
            raise ReportArtifactError("unsupported report format")
        target = (root / f"report-{report.report_id}{extension}").resolve()
        try:
            target.relative_to(root)
        except ValueError as exc:
            raise ReportArtifactError("report path escapes the configured output directory") from exc
        content = render_report(report, format)
        try:
            with target.open("x", encoding="utf-8", newline="\n") as stream:
                stream.write(content)
                stream.write("\n")
                stream.flush()
        except FileExistsError as exc:
            raise ReportArtifactError("refusing to overwrite an existing report artifact") from exc
        except OSError as exc:
            raise ReportArtifactError("report artifact could not be written") from exc
        return target
