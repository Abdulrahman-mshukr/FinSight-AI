from __future__ import annotations

import json
from pathlib import Path

import pytest


@pytest.fixture

def project_root(tmp_path: Path) -> Path:
    root = tmp_path / "project"
    registry = root / "config" / "financial_data" / "source_registry.json"
    registry.parent.mkdir(parents=True)
    package_config = Path(__file__).resolve().parents[2] / "config" / "financial_data"
    package_registry = package_config / "source_registry.json"
    registry.write_text(package_registry.read_text(encoding="utf-8"), encoding="utf-8")
    (registry.parent / "company_universe.json").write_text(
        (package_config / "company_universe.json").read_text(encoding="utf-8"), encoding="utf-8"
    )
    (registry.parent / "quality_policy.json").write_text(
        (package_config / "quality_policy.json").read_text(encoding="utf-8"), encoding="utf-8"
    )
    (registry.parent / "sec_concept_map.json").write_text(
        (package_config / "sec_concept_map.json").read_text(encoding="utf-8"), encoding="utf-8"
    )
    return root


@pytest.fixture

def sample_csv(tmp_path: Path) -> Path:
    path = tmp_path / "sample-financial-facts.csv"
    rows = [
        "company_id,company_name,period_end,period_type,metric_name,metric_value,currency,unit,source_id,source_version",
        "SYN001,Synthetic One,2024-12-31,annual,revenue,1250.50,SAR,million,synthetic-demo,1",
        "SYN001,Synthetic One,2024-12-31,annual,net_income,120.25,SAR,million,synthetic-demo,1",
        "SYN002,Synthetic Two,2024-12-31,annual,revenue,875.00,SAR,million,synthetic-demo,1",
        "SYN003,Synthetic Three,not-a-date,annual,revenue,50,SAR,million,synthetic-demo,1",
    ]
    path.write_text("\n".join(rows) + "\n", encoding="utf-8")
    return path
