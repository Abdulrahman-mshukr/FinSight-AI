"""Part 13 API contract tests; use fakes only and never access project data."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SRC_ROOT = PROJECT_ROOT / "src"
STAGED_SRC = Path(__file__).resolve().parents[2] / "src"
sys.path.insert(0, str(SRC_ROOT))

# The Stage runner can set FINSIGHT_PART13_STAGE_SRC to test staged code without
# copying it over the live source tree.
import os
stage_src = os.environ.get("FINSIGHT_PART13_STAGE_SRC")
import finsight
if stage_src:
    stage_package = Path(stage_src) / "finsight"
    if stage_package.exists():
        finsight.__path__.append(str(stage_package))

from fastapi.testclient import TestClient
from finsight.api.main import create_app
from finsight.api.config import FeatureFlags
from finsight.api.service_registry import APIServiceRegistry


class APITests(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.client = TestClient(self.app)

    def test_health_is_local_and_live(self):
        response = self.client.get("/api/v1/health/live")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["data"]["status"], "live")
        self.assertEqual(response.json()["data"]["mode"], "local-only")
        self.assertIn("x-request-id", response.headers)

    def test_capabilities_keep_sensitive_features_disabled(self):
        response = self.client.get("/api/v1/system/capabilities")
        data = response.json()["data"]
        self.assertTrue(data["local_only"])
        self.assertFalse(data["features"]["agent_runs"])
        self.assertFalse(data["features"]["rag_retrieval"])
        self.assertFalse(data["features"]["report_export"])
        self.assertFalse(data["database_connections_on_startup"])

    def test_locales_bridge_arabic_config_key(self):
        response = self.client.get("/api/v1/settings/locales")
        locales = {item["locale"]: item for item in response.json()["data"]["locales"]}
        self.assertEqual(locales["en-GB"]["direction"], "ltr")
        self.assertEqual(locales["ar-SA"]["direction"], "rtl")
        self.assertEqual(locales["ar-SA"]["config_key"], "ar")

    def test_dashboard_does_not_fabricate_financial_metrics(self):
        data = self.client.get("/api/v1/dashboard/summary").json()["data"]
        self.assertIsNone(data["selected_company_count"])
        self.assertIsNone(data["approved_source_count"])
        self.assertEqual(data["metrics"], [])
        self.assertEqual(data["data_status"], "not_connected")

    def test_financial_analytics_requires_service_adapter(self):
        response = self.client.post("/api/v1/analytics/financial-statements", json={"records": [{"is_synthetic": True}]})
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["error"]["code"], "SERVICE_NOT_CONFIGURED")

    def test_financial_analytics_uses_injected_service(self):
        captured = {}
        def fake(payload):
            captured.update(payload)
            return {"record_count": len(payload["records"]), "status": "synthetic-test"}
        client = TestClient(create_app(services=APIServiceRegistry(financial_analytics=fake)))
        response = client.post("/api/v1/analytics/financial-statements", json={"records": [{"is_synthetic": True}]})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(captured["records"][0]["is_synthetic"], True)
        self.assertEqual(response.json()["data"]["record_count"], 1)

    def test_agent_route_remains_disabled_even_if_handler_exists(self):
        services = APIServiceRegistry(agent_run=lambda value: {"ok": True})
        client = TestClient(create_app(services=services))
        response = client.post("/api/v1/agents/runs", json={
            "request_id": "test-1", "question": "test", "task_type": "research"
        })
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["error"]["code"], "FEATURE_DISABLED")

    def test_rag_route_remains_disabled_by_default(self):
        response = self.client.post("/api/v1/rag/retrieve", json={"query": "synthetic fixture"})
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["error"]["code"], "FEATURE_DISABLED")

    def test_report_render_html_escapes_untrusted_text(self):
        response = self.client.post("/api/v1/reports/render", json={
            "format": "html",
            "report": {"title": "<script>alert(1)</script>", "sections": []}
        })
        self.assertEqual(response.status_code, 200)
        content = response.json()["data"]["content"]
        self.assertNotIn("<script>", content)
        self.assertIn("&lt;script&gt;", content)

    def test_report_render_markdown_is_deterministic(self):
        payload = {"format": "markdown", "report": {"title": "Synthetic", "sections": [{"title": "A", "body": "B"}]}}
        first = self.client.post("/api/v1/reports/render", json=payload).json()["data"]["content"]
        second = self.client.post("/api/v1/reports/render", json=payload).json()["data"]["content"]
        self.assertEqual(first, second)
        self.assertIn("# Synthetic", first)

    def test_report_export_is_disabled_by_default(self):
        response = self.client.post("/api/v1/reports/export", json={
            "report": {}, "format": "json", "filename": "report.json"
        })
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["error"]["code"], "FEATURE_DISABLED")

    def test_request_validation_does_not_echo_submitted_values(self):
        response = self.client.post("/api/v1/analytics/financial-statements", json={"records": []})
        self.assertEqual(response.status_code, 422)
        body = response.text
        self.assertNotIn("private-financial-sample", body)
        self.assertEqual(response.json()["error"]["code"], "VALIDATION_ERROR")

    def test_request_id_is_correlated(self):
        response = self.client.get("/api/v1/health/live", headers={"X-Request-ID": "4a1b6c84-927d-48f5-8c42-48a6a56d31c9"})
        self.assertEqual(response.json()["request_id"], "4a1b6c84-927d-48f5-8c42-48a6a56d31c9")

    def test_oversized_body_is_rejected(self):
        response = self.client.post(
            "/api/v1/analytics/financial-statements",
            content=b"{}",
            headers={"Content-Length": str(2 * 1024 * 1024 + 1), "Content-Type": "application/json"},
        )
        self.assertEqual(response.status_code, 413)
        self.assertEqual(response.json()["error"]["code"], "REQUEST_TOO_LARGE")


if __name__ == "__main__":
    unittest.main(verbosity=2)
