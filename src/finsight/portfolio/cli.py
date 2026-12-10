from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .engine import PortfolioAnalyticsEngine
from .io import load_portfolio_request, write_json_exclusive
from .models import PortfolioInputError


def _inside_root(root: Path, value: Path, label: str) -> Path:
    candidate = value if value.is_absolute() else root / value
    resolved = candidate.resolve()
    try:
        resolved.relative_to(root.resolve())
    except ValueError as exc:
        raise PortfolioInputError(f"{label} must remain inside the FinSight AI project root") from exc
    return resolved


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m finsight.portfolio",
        description="Local deterministic portfolio analytics using supplied transactions and prices only.",
    )
    sub = parser.add_subparsers(dest="command", required=True)
    analyze = sub.add_parser("analyze", help="Analyse a portfolio JSON input and write a new report JSON")
    analyze.add_argument("--root", type=Path, required=True, help="FinSight AI project root")
    analyze.add_argument("--input", type=Path, required=True, help="Portfolio input JSON inside the project root")
    analyze.add_argument("--output", type=Path, required=True, help="New report JSON path inside the project root; existing files are never overwritten")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        root = args.root.resolve()
        if not root.is_dir():
            raise PortfolioInputError(f"project root does not exist: {root}")
        input_path = _inside_root(root, args.input, "input")
        output_path = _inside_root(root, args.output, "output")
        if input_path == output_path:
            raise PortfolioInputError("input and output paths must be different")
        request, input_sha256 = load_portfolio_request(input_path)
        report = PortfolioAnalyticsEngine().analyze(request, input_sha256=input_sha256)
        written = write_json_exclusive(output_path, report)
        print(json.dumps({
            "status": "completed",
            "portfolio_id": request.portfolio_id,
            "position_count": report["summary"]["position_count"],
            "total_portfolio_value": report["summary"]["total_portfolio_value"],
            "output": str(written),
            "database": "NOT_CONNECTED",
            "network": "NOT_USED",
        }, ensure_ascii=False, indent=2))
        return 0
    except (OSError, ValueError, PortfolioInputError) as exc:
        print(json.dumps({"status": "error", "error": str(exc)}, ensure_ascii=False, indent=2), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
