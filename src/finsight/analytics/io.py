from __future__ import annotations

import json
from decimal import Decimal
from pathlib import Path
from typing import Any, Iterable

from .models import AnalyticsInputError, FinancialFactRecord


def load_processed_jsonl(path: Path) -> list[FinancialFactRecord]:
    """Load Part 03 processed JSONL. Staging accepted-record wrappers are also understood."""
    input_path = Path(path).resolve()
    if not input_path.is_file():
        raise FileNotFoundError(f"Processed financial-facts JSONL not found: {input_path}")
    records: list[FinancialFactRecord] = []
    with input_path.open("r", encoding="utf-8") as stream:
        for line_number, line in enumerate(stream, start=1):
            if not line.strip():
                continue
            try:
                row: Any = json.loads(line, parse_float=Decimal)
                if not isinstance(row, dict):
                    raise AnalyticsInputError("JSONL rows must be objects")
                if row.get("disposition") == "rejected":
                    continue
                records.append(FinancialFactRecord.from_record(row))
            except (json.JSONDecodeError, AnalyticsInputError) as exc:
                raise AnalyticsInputError(f"invalid processed JSONL at line {line_number}: {exc}") from exc
    if not records:
        raise AnalyticsInputError("the selected JSONL file contains no accepted financial facts")
    return records


def write_json_exclusive(path: Path, payload: dict[str, Any]) -> Path:
    """Write a JSON report without ever replacing an existing output file."""
    target = Path(path).resolve()
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(payload, stream, ensure_ascii=False, indent=2, sort_keys=True)
        stream.write("\n")
        stream.flush()
    return target
