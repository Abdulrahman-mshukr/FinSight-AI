import hashlib
import json
from pathlib import Path

from finsight.risk.cli import main
from finsight.risk.io import RiskIOError, load_and_analyze, write_exclusive_json


def test_load_input_records_sha256(tmp_path: Path, valid_payload):
    source = tmp_path / "input.json"
    source.write_text(json.dumps(valid_payload), encoding="utf-8")
    report = load_and_analyze(tmp_path, source)
    expected = hashlib.sha256(source.read_bytes()).hexdigest()
    assert report["provenance"]["input_sha256"] == expected


def test_output_is_created_exclusively(tmp_path: Path):
    target = write_exclusive_json(tmp_path, Path("temp/report.json"), {"status": "ok"})
    assert json.loads(target.read_text(encoding="utf-8"))["status"] == "ok"


def test_existing_output_is_never_overwritten(tmp_path: Path):
    target = tmp_path / "report.json"
    target.write_text('{"original": true}', encoding="utf-8")
    try:
        write_exclusive_json(tmp_path, target, {"changed": True})
        assert False, "Expected RiskIOError"
    except RiskIOError:
        pass
    assert json.loads(target.read_text(encoding="utf-8")) == {"original": True}


def test_output_path_escape_is_rejected(tmp_path: Path):
    try:
        write_exclusive_json(tmp_path, Path("../escape.json"), {"x": 1})
        assert False, "Expected RiskIOError"
    except RiskIOError:
        pass


def test_input_path_escape_is_rejected(tmp_path: Path):
    try:
        load_and_analyze(tmp_path, Path("../not-inside.json"))
        assert False, "Expected RiskIOError"
    except RiskIOError:
        pass


def test_cli_help_returns_zero():
    import pytest
    with pytest.raises(SystemExit) as exc:
        main(["--help"])
    assert exc.value.code == 0


def test_cli_creates_risk_report_inside_root(tmp_path: Path, valid_payload):
    source = tmp_path / "input.json"
    source.write_text(json.dumps(valid_payload), encoding="utf-8")
    output = "temp/result.json"
    code = main([
        "analyze", "--root", str(tmp_path),
        "--input", str(source), "--output", output,
    ])
    assert code == 0
    result = json.loads((tmp_path / output).read_text(encoding="utf-8"))
    assert result["status"] == "completed"


def test_cli_rejects_output_outside_root(tmp_path: Path, valid_payload):
    source = tmp_path / "input.json"
    source.write_text(json.dumps(valid_payload), encoding="utf-8")
    code = main([
        "analyze", "--root", str(tmp_path),
        "--input", str(source), "--output", "../outside.json",
    ])
    assert code == 2
