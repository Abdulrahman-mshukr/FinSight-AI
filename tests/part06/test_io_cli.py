from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys

import pytest

from finsight.portfolio.io import load_portfolio_request, write_json_exclusive
from finsight.portfolio.models import PortfolioInputError
from finsight.portfolio.engine import PortfolioAnalyticsEngine


def test_load_input_records_sha256(tmp_path, portfolio_payload):
    path = tmp_path / "input.json"
    path.write_text(json.dumps(portfolio_payload), encoding="utf-8")
    request, digest = load_portfolio_request(path)
    assert request.portfolio_id == "TEST-PORT"
    assert len(digest) == 64


def test_output_is_exclusive(tmp_path):
    output = tmp_path / "report.json"
    write_json_exclusive(output, {"status": "completed"})
    with pytest.raises(FileExistsError):
        write_json_exclusive(output, {"status": "replacement"})
    assert json.loads(output.read_text(encoding="utf-8"))["status"] == "completed"


def test_cli_help_contains_analyze():
    result = subprocess.run([sys.executable, "-m", "finsight.portfolio", "--help"], capture_output=True, text=True)
    assert result.returncode == 0
    assert "analyze" in result.stdout


def test_cli_creates_portfolio_report_inside_project_root(tmp_path, portfolio_payload):
    root = tmp_path
    (root / "config/portfolio").mkdir(parents=True)
    (root / "config/portfolio/input.json").write_text(json.dumps(portfolio_payload), encoding="utf-8")
    result = subprocess.run([
        sys.executable, "-m", "finsight.portfolio", "analyze", "--root", str(root),
        "--input", "config/portfolio/input.json", "--output", "temp/report.json"
    ], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    report = json.loads((root / "temp/report.json").read_text(encoding="utf-8"))
    assert report["status"] == "completed"


def test_cli_rejects_paths_outside_project_root(tmp_path):
    root = tmp_path / "root"
    root.mkdir()
    outside = tmp_path / "outside.json"
    outside.write_text("{}", encoding="utf-8")
    result = subprocess.run([
        sys.executable, "-m", "finsight.portfolio", "analyze", "--root", str(root),
        "--input", str(outside), "--output", "temp/report.json"
    ], capture_output=True, text=True)
    assert result.returncode == 2
    assert "inside the FinSight AI project root" in result.stderr
