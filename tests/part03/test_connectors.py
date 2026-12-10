from __future__ import annotations

import json
from pathlib import Path

import httpx
import pytest

from finsight.ingestion.connectors.base import ConnectorApprovalError, JsonHttpClient, RetryPolicy
from finsight.ingestion.connectors.csv_upload import LocalCsvUploadConnector
from finsight.ingestion.connectors.sec_edgar import SecEdgarConnector


def _approve_source(project_root: Path, source_id: str, actions: list[str]) -> None:
    path = project_root / "config" / "financial_data" / "source_registry.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    item = next(entry for entry in data["sources"] if entry["source_id"] == source_id)
    item["rights_status"] = "approved"
    item["approved_by"] = "test-owner"
    item["approval_reference"] = "TEST-APPROVAL-001"
    item["permitted_actions"] = actions
    item["allowed_use"] = "test-only local validation"
    item["license_or_terms"] = "test-only terms"
    path.write_text(json.dumps(data), encoding="utf-8")


def test_user_upload_connector_is_blocked_while_source_is_pending(project_root: Path, sample_csv: Path):
    connector = LocalCsvUploadConnector(project_root)
    with pytest.raises(Exception, match="not approved"):
        connector.import_file(sample_csv)
    assert not (project_root / "data").exists()


def test_user_upload_connector_runs_only_after_explicit_test_approval(project_root: Path, sample_csv: Path):
    _approve_source(project_root, "user-upload-pending", ["local_user_upload", "local_archive", "local_normalization"])
    csv_path = sample_csv.read_text(encoding="utf-8").replace("synthetic-demo", "user-upload-pending")
    upload = sample_csv.with_name("approved-user-upload.csv")
    upload.write_text(csv_path, encoding="utf-8")
    result = LocalCsvUploadConnector(project_root).import_file(upload)
    assert result["status"] == "completed"
    assert result["rows_accepted"] == 3


def test_sec_connector_is_blocked_before_any_network_request(project_root: Path):
    calls = []
    transport = httpx.MockTransport(lambda request: (calls.append(request) or httpx.Response(200, json={"ok": True})))
    connector = SecEdgarConnector(project_root, "FinSightAI/0.1 contact: test@example.com", transport=transport)
    with pytest.raises(ConnectorApprovalError, match="not approved"):
        connector.fetch_company_facts("320193")
    assert calls == []
    connector.close()


def test_sec_cik_is_normalized_and_validated():
    assert SecEdgarConnector.normalize_cik("320193") == "0000320193"
    with pytest.raises(ValueError):
        SecEdgarConnector.normalize_cik("32ABC")
    with pytest.raises(ValueError):
        SecEdgarConnector.normalize_cik("12345678901")


def test_sec_user_agent_is_required(project_root: Path):
    with pytest.raises(ValueError, match="User-Agent"):
        SecEdgarConnector(project_root, "short")
    with pytest.raises(ValueError, match="User-Agent"):
        SecEdgarConnector(project_root, "FinSightAI/0.1 without-contact")


def test_sec_company_facts_connector_uses_official_companyfacts_path(project_root: Path):
    _approve_source(project_root, "sec-edgar-candidate", ["external_api_retrieval", "local_archive", "local_normalization"])
    requests = []
    payload = {"cik": 320193, "entityName": "Example Issuer", "facts": {}}
    def handler(request):
        requests.append(request)
        return httpx.Response(200, json=payload)
    connector = SecEdgarConnector(
        project_root, "FinSightAI/0.1 contact: test@example.com", transport=httpx.MockTransport(handler)
    )
    assert connector.fetch_company_facts("320193") == payload
    assert requests[0].url.path == "/api/xbrl/companyfacts/CIK0000320193.json"
    assert requests[0].headers["user-agent"] == "FinSightAI/0.1 contact: test@example.com"
    raw_files = list((project_root / "data" / "raw" / "sec-edgar-candidate" / "provider" / "companyfacts").glob("*.json"))
    manifests = list((project_root / "data" / "manifests" / "sec-edgar-candidate" / "provider" / "companyfacts").glob("*.json"))
    connector.fetch_company_facts("320193")
    raw_files = list((project_root / "data" / "raw" / "sec-edgar-candidate" / "provider" / "companyfacts").glob("*.json"))
    manifests = list((project_root / "data" / "manifests" / "sec-edgar-candidate" / "provider" / "companyfacts").glob("*.json"))
    assert len(raw_files) == 1 and len(manifests) == 1
    import hashlib
    assert hashlib.sha256(raw_files[0].read_bytes()).hexdigest() == raw_files[0].stem
    connector.close()


def test_sec_companyfacts_parser_preserves_period_and_filing_provenance():
    payload = {
        "cik": 320193, "entityName": "Example Issuer", "facts": {"us-gaap": {
            "Assets": {"label": "Assets", "units": {"USD": [
                {"end": "2024-12-31", "val": 1000, "fy": 2024, "fp": "FY", "form": "10-K", "filed": "2025-02-01", "accn": "0001"}
            ]}},
            "Revenues": {"label": "Revenue", "units": {"USD": [
                {"start": "2024-01-01", "end": "2024-12-31", "val": 500, "fy": 2024, "fp": "FY", "form": "10-K", "filed": "2025-02-01", "accn": "0001"}
            ]}}
        }}
    }
    facts = SecEdgarConnector.parse_company_facts(payload)
    assert len(facts) == 2
    assets = next(fact for fact in facts if fact.metric_name == "assets")
    revenue = next(fact for fact in facts if fact.metric_name == "revenue")
    assert assets.period_kind == "instant" and assets.period_type == "instant"
    assert revenue.period_kind == "duration" and revenue.period_type == "annual"
    assert assets.provenance.external_record_id.startswith("0001:")
    assert assets.provenance.published_at is not None
    assert assets.provenance.is_synthetic is False
    assert revenue.statement_type == "income_statement"


def test_retry_policy_is_bounded_and_honours_numeric_retry_after():
    policy = RetryPolicy(max_attempts=3, base_delay_seconds=0.5, max_delay_seconds=2.0)
    assert policy.delay(1) == 0.5
    assert policy.delay(2) == 1.0
    assert policy.delay(3, "10") == 2.0


def test_json_http_client_preserves_decimal_precision():
    response = httpx.Response(200, content=b'{"amount":0.12345678901234567890123456789}')
    client = JsonHttpClient(
        user_agent="FinSightAI/0.1 contact: test@example.com",
        base_url="https://example.test",
        transport=httpx.MockTransport(lambda request: response),
        sleeper=lambda _: None,
    )
    payload = client.get_json("/facts")
    from decimal import Decimal
    assert payload["amount"] == Decimal("0.12345678901234567890123456789")
    client.close()


def test_sec_six_month_ytd_fact_is_not_mislabelled_as_quarter():
    payload = {"cik": 1, "entityName": "Issuer", "facts": {"us-gaap": {
        "Revenues": {"label": "Revenue", "units": {"USD": [
            {"start": "2024-01-01", "end": "2024-06-30", "val": 100, "fy": 2024, "fp": "Q2", "form": "10-Q", "filed": "2024-08-01", "accn": "a"}
        ]}}
    }}}
    facts = SecEdgarConnector.parse_company_facts(payload)
    assert len(facts) == 1
    assert facts[0].period_type == "other"
    assert facts[0].period_start.isoformat() == "2024-01-01"


def test_sec_connector_obeys_provider_neutral_contract_and_flattening(project_root: Path):
    payload = {"cik": 320193, "entityName": "Example Issuer", "facts": {"us-gaap": {
        "Assets": {"label": "Assets", "units": {"USD": [
            {"end": "2024-12-31", "val": 1000, "fy": 2024, "fp": "FY", "form": "10-K", "filed": "2025-02-01", "accn": "0001"}
        ]}}
    }}}
    connector = SecEdgarConnector(project_root, "FinSightAI/0.1 contact: test@example.com", transport=httpx.MockTransport(lambda request: httpx.Response(200, json=payload)))
    parsed = connector.parse(payload)
    normalized = connector.normalize(parsed)
    assert len(normalized) == 1
    assert connector.validate(normalized) == []
    rows = connector.to_ingestion_rows(normalized)
    assert rows[0]["company_id"] == "0000320193"
    assert rows[0]["source_id"] == "sec-edgar-candidate"
    assert rows[0]["is_synthetic"] is False
    connector.close()


def test_sec_ingest_end_to_end_only_after_explicit_rights_and_keeps_db_unconnected(project_root: Path):
    _approve_source(project_root, "sec-edgar-candidate", [
        "external_api_retrieval", "local_archive", "local_normalization"
    ])
    payload = {
        "cik": 320193,
        "entityName": "Example Issuer",
        "facts": {"us-gaap": {
            "Assets": {"label": "Assets", "units": {"USD": [
                {"end": "2024-12-31", "val": 1000, "fy": 2024, "fp": "FY", "form": "10-K", "filed": "2025-02-01", "accn": "0001"}
            ]}},
            "Revenues": {"label": "Revenue", "units": {"USD": [
                {"start": "2024-01-01", "end": "2024-12-31", "val": 500, "fy": 2024, "fp": "FY", "form": "10-K", "filed": "2025-02-01", "accn": "0001"}
            ]}},
        }},
    }
    requests = []
    def handler(request):
        requests.append(request)
        return httpx.Response(200, json=payload)
    connector = SecEdgarConnector(
        project_root,
        "FinSightAI/0.1 contact: test@example.com",
        transport=httpx.MockTransport(handler),
        sleeper=lambda _: None,
    )
    result = connector.ingest_company_facts("320193")
    assert result["status"] == "completed"
    assert result["facts_extracted"] == 2
    assert result["database"] == "NOT_CONNECTED"
    assert len(requests) == 1
    assert result["ingestion"]["rows_accepted"] == 2
    assert (project_root / result["ingestion"]["artifact_paths"]["raw"]).is_file()
    assert result["raw_archive"]["immutable"] is True
    normalized_csv = project_root / result["normalized_csv"]
    assert normalized_csv.is_file()
    import hashlib
    normalized_sha256 = hashlib.sha256(normalized_csv.read_bytes()).hexdigest()
    assert normalized_csv.name == f"CIK0000320193-{normalized_sha256}.csv"
    assert len(normalized_csv.name) <= 82
    assert len(str(normalized_csv)) <= 240
    connector.close()


def test_sec_submissions_parser_preserves_recent_filing_identifiers():
    payload = {"filings": {"recent": {
        "accessionNumber": ["0000000001-24-000001"],
        "form": ["10-K"],
        "filingDate": ["2025-02-01"],
        "reportDate": ["2024-12-31"],
        "primaryDocument": ["annual.htm"],
    }}}
    rows = SecEdgarConnector.parse_submissions(payload)
    assert rows == [{
        "accession_number": "0000000001-24-000001",
        "form": "10-K",
        "filed_at": "2025-02-01",
        "report_period_end": "2024-12-31",
        "primary_document": "annual.htm",
    }]


def test_sec_ingestion_rows_keep_filing_date():
    payload = {"cik": 320193, "entityName": "Example", "facts": {"us-gaap": {
        "Assets": {"label": "Assets", "units": {"USD": [
            {"end": "2024-12-31", "val": 1, "filed": "2025-02-01", "accn": "accn1"}
        ]}}
    }}}
    fact = SecEdgarConnector.parse_company_facts(payload)[0]
    row = SecEdgarConnector.to_ingestion_rows([fact])[0]
    assert row["filed_at"] == "2025-02-01"
    assert row["period_kind"] == "instant"
