from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .engine import FinancialAnalyticsEngine
from .io import load_processed_jsonl, write_json_exclusive
from .models import AnalyticsInputError


def _inside_root(root: Path, value: Path, label: str) -> Path:
    candidate = value if value.is_absolute() else root / value
    resolved = candidate.resolve()
    try:
        resolved.relative_to(root.resolve())
    except ValueError as exc:
        raise AnalyticsInputError(f"{label} must remain inside the FinSight AI project root") from exc
    return resolved


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m finsight.analytics",
        description="Local deterministic Financial Analytics engine (no database/network access).",
    )
    sub = parser.add_subparsers(dest="command", required=True)
    analyze = sub.add_parser("analyze", help="Analyse a Part 03 processed financial-facts JSONL file")
    analyze.add_argument("--root", type=Path, required=True, help="FinSight AI project root")
    analyze.add_argument("--input", type=Path, required=True, help="Path relative to project root, e.g. data/processed/<source>/<sha>.jsonl")
    analyze.add_argument("--output", type=Path, required=True, help="New JSON report path relative to project root; existing files are never overwritten")
    analyze.add_argument("--company-id", default=None, help="Optional exact company_id filter")
    analyze.add_argument("--balance-sheet-tolerance", default="0", help="Non-negative Decimal tolerance in base currency units")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        root = args.root.resolve()
        if not root.is_dir():
            raise AnalyticsInputError(f"project root does not exist: {root}")
        input_path = _inside_root(root, args.input, "input")
        output_path = _inside_root(root, args.output, "output")
        facts = load_processed_jsonl(input_path)
        if args.company_id:
            facts = [fact for fact in facts if fact.company_id == args.company_id]
            if not facts:
                raise AnalyticsInputError(f"no processed facts match company_id={args.company_id!r}")
        reports = FinancialAnalyticsEngine(balance_sheet_tolerance=args.balance_sheet_tolerance).analyze(facts)
        payload = {
            "status": "completed",
            "engine_version": "financial-analytics-v1.0.0",
            "input_file": str(input_path.relative_to(root)),
            "reports": [report.to_dict() for report in reports],
            "database": "NOT_CONNECTED",
            "network": "NOT_USED",
        }
        written = write_json_exclusive(output_path, payload)
        print(json.dumps({"status": "completed", "report_count": len(reports), "output": str(written), "database": "NOT_CONNECTED", "network": "NOT_USED"}, ensure_ascii=False, indent=2))
        return 0
    except (OSError, ValueError, AnalyticsInputError) as exc:
        print(json.dumps({"status": "error", "error": str(exc)}, ensure_ascii=False, indent=2), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
