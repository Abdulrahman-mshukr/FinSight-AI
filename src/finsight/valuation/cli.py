from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .engine import DCFValuationEngine
from .io import load_valuation_request, write_json_exclusive
from .models import ValuationInputError


def _inside_root(root: Path, value: Path, label: str) -> Path:
    candidate = value if value.is_absolute() else root / value
    resolved = candidate.resolve()
    try:
        resolved.relative_to(root.resolve())
    except ValueError as exc:
        raise ValuationInputError(f"{label} must remain inside the FinSight AI project root") from exc
    return resolved


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m finsight.valuation",
        description="Local deterministic FCFF DCF valuation engine (no database/network access).",
    )
    sub = parser.add_subparsers(dest="command", required=True)
    dcf = sub.add_parser("dcf", help="Calculate DCF value from an explicit FCFF forecast and assumptions JSON")
    dcf.add_argument("--root", type=Path, required=True, help="FinSight AI project root")
    dcf.add_argument("--input", type=Path, required=True, help="Input JSON path relative to project root")
    dcf.add_argument("--output", type=Path, required=True, help="New JSON output path relative to project root; existing files are never overwritten")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        root = args.root.resolve()
        if not root.is_dir():
            raise ValuationInputError(f"project root does not exist: {root}")
        input_path = _inside_root(root, args.input, "input")
        output_path = _inside_root(root, args.output, "output")
        if input_path == output_path:
            raise ValuationInputError("input and output paths must be different")
        request, input_sha256 = load_valuation_request(input_path)
        report = DCFValuationEngine().calculate(request, input_sha256=input_sha256)
        written = write_json_exclusive(output_path, report)
        print(json.dumps({
            "status": "completed",
            "valuation_id": request.valuation_id,
            "scenario_count": len(request.scenarios),
            "output": str(written),
            "database": "NOT_CONNECTED",
            "network": "NOT_USED",
        }, ensure_ascii=False, indent=2))
        return 0
    except (OSError, ValueError, ValuationInputError) as exc:
        print(json.dumps({"status": "error", "error": str(exc)}, ensure_ascii=False, indent=2), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
