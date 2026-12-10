from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from .engine import analyze
from .models import RiskAnalysisRequest


class RiskIOError(ValueError):
    pass


def _inside_root(root: Path, candidate: Path) -> Path:
    root_resolved = root.resolve()
    candidate_resolved = candidate.resolve()
    try:
        candidate_resolved.relative_to(root_resolved)
    except ValueError as exc:
        raise RiskIOError(f"Path must remain inside the project root: {candidate}") from exc
    return candidate_resolved


def load_and_analyze(root: Path, input_path: Path) -> dict[str, Any]:
    root = root.resolve()
    source = _inside_root(root, input_path if input_path.is_absolute() else root / input_path)
    if not source.is_file():
        raise RiskIOError(f"Input file does not exist: {source}")
    raw = source.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    try:
        data = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise RiskIOError(f"Input must be valid UTF-8 JSON: {exc}") from exc
    request = RiskAnalysisRequest.from_dict(data)
    report = analyze(request)
    report["provenance"]["input_sha256"] = digest
    return report


def write_exclusive_json(root: Path, output_path: Path, report: dict[str, Any]) -> Path:
    root = root.resolve()
    target = _inside_root(root, output_path if output_path.is_absolute() else root / output_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    try:
        with target.open("x", encoding="utf-8", newline="\n") as handle:
            handle.write(payload)
    except FileExistsError as exc:
        raise RiskIOError(f"Output already exists; refusing to overwrite: {target}") from exc
    return target
