from __future__ import annotations

import unittest

from fastapi.testclient import TestClient

from finsight.api.config import FeatureFlags
from finsight.application.api_application import app


class Part13ApplicationCompletionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def test_local_application_exposes_expected_api_routes(self):
        paths = set(app.openapi()["paths"])
        expected = {
            "/api/v1/health/live",
            "/api/v1/system/capabilities",
            "/api/v1/dashboard/summary",
            "/api/v1/settings/locales",
            "/api/v1/analytics/financial-statements",
            "/api/v1/valuation/dcf",
            "/api/v1/portfolios/analyse",
            "/api/v1/risk/analyse",
            "/api/v1/reports/compose",
            "/api/v1/reports/render",
            "/api/v1/reports/export",
            "/api/v1/agents/runs",
            "/api/v1/rag/retrieve",
            "/api/v1/reports/research-artifact/render",
        }
        self.assertTrue(expected.issubset(paths), sorted(expected - paths))

    def test_local_health_endpoint_is_live_without_external_services(self):
        response = self.client.get("/api/v1/health/live")
        self.assertEqual(response.status_code, 200)

    def test_sensitive_capabilities_remain_disabled_by_default(self):
        flags = FeatureFlags()
        self.assertIs(flags.agent_runs_enabled, False)
        self.assertIs(flags.rag_retrieval_enabled, False)
        self.assertIs(flags.report_export_enabled, False)

    def test_full_research_report_html_renderer_preserves_arabic_rtl(self):
        payload = {
            "report": {
                "request": {
                    "report_type": "company_research",
                    "subject": "Ø´Ø±ÙƒØ© Ø§Ø®ØªØ¨Ø§Ø± Ø§ÙØªØ±Ø§Ø¶ÙŠØ©",
                    "company_id": "SYNTHETIC-COMPANY-001",
                    "locale": "ar-SA",
                },
                "status": "blocked",
                "title": "ØªÙ‚Ø±ÙŠØ± Ø¨Ø­Ø« Ù…Ø§Ù„ÙŠ Ø§Ø®ØªØ¨Ø§Ø±ÙŠ",
            },
            "format": "html",
        }
        response = self.client.post("/api/v1/reports/research-artifact/render", json=payload)
        self.assertEqual(response.status_code, 200, response.text)
        body = response.json()
        self.assertEqual(body["format"], "html")
        self.assertEqual(body["locale"], "ar-SA")
        self.assertIn('lang="ar"', body["content"])
        self.assertIn('dir="rtl"', body["content"])
        self.assertIn("ØªÙ‚Ø±ÙŠØ± Ø¨Ø­Ø« Ù…Ø§Ù„ÙŠ Ø§Ø®ØªØ¨Ø§Ø±ÙŠ", body["content"])

    def test_full_research_report_markdown_renderer_is_in_memory(self):
        payload = {
            "report": {
                "request": {
                    "report_type": "company_research",
                    "subject": "Synthetic test issuer",
                    "company_id": "SYNTHETIC-COMPANY-002",
                    "locale": "en-GB",
                },
                "status": "blocked",
                "title": "Synthetic report",
            },
            "format": "markdown",
        }
        response = self.client.post("/api/v1/reports/research-artifact/render", json=payload)
        self.assertEqual(response.status_code, 200, response.text)
        self.assertIn("# Synthetic report", response.json()["content"])


if __name__ == "__main__":
    unittest.main()