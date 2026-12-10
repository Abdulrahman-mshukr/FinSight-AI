from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .io import RiskIOError, load_and_analyze, write_exclusive_json
from .models import RiskInputError


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m finsight.risk",
        description="Local risk analysis and statistical forecasting using supplied time series only.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    analyze = subparsers.add_parser("analyze", help="Analyse a supplied financial time series.")
    analyze.add_argument("--root", required=True, help="FinSight AI project root.")
    analyze.add_argument("--input", required=True, help="Input JSON path relative to project root.")
    analyze.add_argument("--output", required=True, help="New report JSON path inside project root.")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        root = Path(args.root).resolve()
        report = load_and_analyze(root, Path(args.input))
        output = write_exclusive_json(root, Path(args.output), report)
        print(json.dumps({
            "status": "completed",
            "series_id": report["series"]["series_id"],
            "return_observations": report["series"]["return_observations"],
            "selected_forecast_method": report["forecast"]["selected_method"],
            "output": str(output),
            "database": "NOT_CONNECTED",
            "network": "NOT_USED",
        }, ensure_ascii=False, indent=2))
        return 0
    except (RiskIOError, RiskInputError, ValueError) as exc:
        print(f"Risk analysis failed: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
