from __future__ import annotations

import hashlib
import json
from decimal import Decimal
from pathlib import Path
from typing import Any

from .models import DCFValuationRequest, ValuationInputError


def load_valuation_request(path: Path) -> tuple[DCFValuationRequest, str]:
    input_path = Path(path).resolve()
    if not input_path.is_file():
        raise FileNotFoundError(f"DCF input JSON not found: {input_path}")
    raw = input_path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    try:
        payload: Any = json.loads(raw.decode("utf-8-sig"), parse_float=Decimal)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValuationInputError(f"invalid DCF input JSON: {exc}") from exc
    return DCFValuationRequest.from_mapping(payload), digest


def write_json_exclusive(path: Path, payload: dict[str, Any]) -> Path:
    target = Path(path).resolve()
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(payload, stream, ensure_ascii=False, indent=2, sort_keys=True)
        stream.write("\n")
        stream.flush()
    return target
