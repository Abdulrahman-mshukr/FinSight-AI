from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from .ingestion.connectors.csv_upload import LocalCsvUploadConnector
from .ingestion.connectors.sec_edgar import SecEdgarConnector
from .ingestion.jobs import JobJournal
from .ingestion.pipeline import IngestionError, ingest_csv
from .ingestion.scope import DataScopeError, load_data_scope, validate_company_selection


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="finsight", description="FinSight AI local financial-data engine")
    subparsers = parser.add_subparsers(dest="command", required=True)

    ingest = subparsers.add_parser("ingest", help="Validate a local CSV for a source explicitly approved for this action")
    ingest.add_argument("--root", required=True, type=Path)
    ingest.add_argument("--input", required=True, type=Path)
    ingest.add_argument("--source-id", required=True)
    ingest.add_argument("--max-file-mb", type=int, default=50)

    upload = subparsers.add_parser("upload", help="Import a user-owned CSV only after per-file source approval")
    upload.add_argument("--root", required=True, type=Path)
    upload.add_argument("--input", required=True, type=Path)
    upload.add_argument("--source-id", default="user-upload-pending")
    upload.add_argument("--max-file-mb", type=int, default=50)

    scope = subparsers.add_parser("scope", help="Validate an explicit issuer selection against the MVP coverage policy")
    scope.add_argument("--root", required=True, type=Path)
    scope.add_argument("--market", required=True, choices=("US", "SA", "OTHER"))
    scope.add_argument("--company", required=True, nargs="+")

    job = subparsers.add_parser("job-status", help="Verify and inspect the append-only event journal for one ingestion job")
    job.add_argument("--root", required=True, type=Path)
    job.add_argument("--source-id", required=True)
    job.add_argument("--job-id", required=True)

    sec = subparsers.add_parser("sec-ingest", help="Fetch and stage one SEC issuer after explicit source approval")
    sec.add_argument("--root", required=True, type=Path)
    sec.add_argument("--cik", required=True)
    sec.add_argument("--user-agent", default=os.environ.get("FINSIGHT_SEC_USER_AGENT", ""))
    sec.add_argument("--confirm-external-fetch", action="store_true", help="Required to permit an external SEC HTTP request")

    return parser


def _write_json(value: object) -> None:
    print(json.dumps(value, ensure_ascii=False, indent=2, default=str))


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "ingest":
            result = ingest_csv(args.input, args.root, args.source_id, args.max_file_mb * 1024 * 1024)
            _write_json(result)
            return 0

        if args.command == "upload":
            connector = LocalCsvUploadConnector(args.root, args.source_id)
            result = connector.import_file(args.input, args.max_file_mb * 1024 * 1024)
            _write_json(result)
            return 0

        if args.command == "scope":
            policy = load_data_scope(args.root)
            selected = validate_company_selection(policy, args.market, args.company)
            market = policy["markets"][args.market]
            _write_json({
                "status": "selection_validated_not_source_approved",
                "market": args.market,
                "selected_company_ids": selected,
                "source_id": market.get("source_id"),
                "source_state": market.get("source_state"),
                "coverage_claim": market.get("coverage_claim"),
                "coverage_claims": policy.get("coverage_claims"),
            })
            return 0

        if args.command == "job-status":
            journal = JobJournal(args.root, args.source_id, args.job_id)
            events = journal.read_events()
            if not events:
                raise FileNotFoundError("No job journal exists for the supplied source_id/job_id")
            _write_json({"status": "verified", "event_count": len(events), "events": events})
            return 0

        if args.command == "sec-ingest":
            if not args.confirm_external_fetch:
                raise ValueError("External SEC retrieval requires the explicit --confirm-external-fetch flag")
            with SecEdgarConnector(args.root, args.user_agent) as connector:
                result = connector.ingest_company_facts(args.cik)
            _write_json(result)
            return 0
    except (IngestionError, DataScopeError, OSError, ValueError, RuntimeError) as exc:
        _write_json({"status": "error", "error": str(exc)})
        return 2
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
