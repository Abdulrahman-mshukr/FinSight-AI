from __future__ import annotations

import json
from pathlib import Path

from finsight.valuation.cli import main
from finsight.valuation.io import load_valuation_request, write_json_exclusive


def test_load_input_records_sha256_and_request(tmp_path, dcf_payload):
    path = tmp_path / "input.json"
    path.write_text(json.dumps(dcf_payload), encoding="utf-8")
    request, digest = load_valuation_request(path)
    assert request.valuation_id == "ACME-DCF-2027-BASE"
    assert len(digest) == 64


def test_output_is_exclusive(tmp_path):
    path = tmp_path / "report.json"
    write_json_exclusive(path, {"status": "completed"})
    try:
        write_json_exclusive(path, {"status": "replacement"})
    except FileExistsError:
        pass
    else:
        raise AssertionError("Existing valuation report must never be overwritten")
    assert json.loads(path.read_text(encoding="utf-8"))["status"] == "completed"


def test_cli_dcf_writes_json_report_inside_project_root(tmp_path, dcf_payload):
    input_path = tmp_path / "config" / "valuation" / "input.json"
    input_path.parent.mkdir(parents=True)
    input_path.write_text(json.dumps(dcf_payload), encoding="utf-8")
    result = main([
        "dcf", "--root", str(tmp_path),
        "--input", "config/valuation/input.json",
        "--output", "data/exports/valuation/report.json",
    ])
    assert result == 0
    output = tmp_path / "data" / "exports" / "valuation" / "report.json"
    report = json.loads(output.read_text(encoding="utf-8"))
    assert report["status"] == "completed"
    assert len(report["scenarios"]) == 2
    assert report["provenance"]["input_sha256"]


def test_cli_rejects_paths_outside_project_root(tmp_path, dcf_payload):
    input_path = tmp_path / "input.json"
    input_path.write_text(json.dumps(dcf_payload), encoding="utf-8")
    result = main([
        "dcf", "--root", str(tmp_path),
        "--input", str(input_path),
        "--output", str(tmp_path.parent / "outside.json"),
    ])
    assert result == 2
    assert not (tmp_path.parent / "outside.json").exists()
