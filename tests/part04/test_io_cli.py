import json
from pathlib import Path

import pytest

from finsight.analytics.cli import main
from finsight.analytics.io import load_processed_jsonl, write_json_exclusive
from finsight.analytics.models import AnalyticsInputError


def _row(metric, value, statement, period_start, period_end, period_kind="duration", period_type="annual"):
    return {
        "company_id": "ACME", "company_name": "Acme", "period_end": period_end,
        "period_start": period_start, "period_kind": period_kind, "period_type": period_type,
        "fiscal_year": 2024, "fiscal_period": "FY", "statement_type": statement,
        "metric_name": metric, "metric_value": str(value), "currency": "USD", "unit": "USD",
        "scale": 0, "source_id": "synthetic-demo", "source_version": "1", "is_synthetic": True,
    }


def test_load_processed_jsonl_and_analyse_via_cli(tmp_path: Path):
    root = tmp_path / "project"
    data = root / "data" / "processed" / "synthetic-demo"
    data.mkdir(parents=True)
    input_file = data / "facts.jsonl"
    rows = [
        _row("revenue", 100, "income_statement", "2024-01-01", "2024-12-31"),
        _row("net_income", 10, "income_statement", "2024-01-01", "2024-12-31"),
    ]
    input_file.write_text("\n".join(json.dumps(row) for row in rows) + "\n", encoding="utf-8")
    output_rel = Path("data/exports/analytics/report.json")
    assert main(["analyze", "--root", str(root), "--input", str(input_file.relative_to(root)), "--output", str(output_rel)]) == 0
    payload = json.loads((root / output_rel).read_text(encoding="utf-8"))
    assert payload["status"] == "completed"
    assert payload["database"] == "NOT_CONNECTED"
    assert payload["network"] == "NOT_USED"


def test_output_writer_refuses_overwrite(tmp_path: Path):
    path = tmp_path / "report.json"
    write_json_exclusive(path, {"one": 1})
    with pytest.raises(FileExistsError):
        write_json_exclusive(path, {"two": 2})


def test_cli_rejects_path_outside_project_root(tmp_path: Path):
    root = tmp_path / "project"
    root.mkdir()
    outside = tmp_path / "outside.jsonl"
    outside.write_text("{}\n", encoding="utf-8")
    assert main(["analyze", "--root", str(root), "--input", str(outside), "--output", "report.json"]) == 2


def test_jsonl_line_error_is_reported(tmp_path: Path):
    path = tmp_path / "facts.jsonl"
    path.write_text("not-json\n", encoding="utf-8")
    with pytest.raises(AnalyticsInputError, match="line 1"):
        load_processed_jsonl(path)


def test_metric_catalog_covers_all_mvp_metrics():
    catalog_path = Path(__file__).resolve().parents[2] / "config" / "financial_analytics" / "metric_catalog.json"
    catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    names = {item["name"] for item in catalog["metrics"]}
    required = {
        "gross_profit", "gross_margin", "operating_margin", "net_margin",
        "return_on_assets", "return_on_equity", "current_ratio", "quick_ratio",
        "cash_ratio", "working_capital", "debt_ratio", "debt_to_equity", "equity_ratio",
        "asset_turnover", "inventory_turnover", "days_inventory_outstanding",
        "receivables_turnover", "days_sales_outstanding", "free_cash_flow",
        "net_cash_flow_from_three_activities", "operating_cash_flow_to_net_income",
        "revenue_growth_yoy", "gross_profit_growth_yoy", "operating_income_growth_yoy",
        "net_income_growth_yoy", "assets_growth_yoy", "operating_cash_flow_growth_yoy",
        "free_cash_flow_growth_yoy",
    }
    assert catalog["schema_version"] == 1
    assert required.issubset(names)
