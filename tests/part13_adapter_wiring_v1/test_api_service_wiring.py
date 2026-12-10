from __future__ import annotations

import unittest
from decimal import Decimal

from fastapi.testclient import TestClient

from finsight.api.config import FeatureFlags
from finsight.application.api_service_wiring import (
    build_api_service_registry,
    create_local_api_app,
)


class Part13AdapterWiringTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = create_local_api_app()
        cls.client = TestClient(cls.app, base_url="http://127.0.0.1")

    @classmethod
    def tearDownClass(cls) -> None:
        cls.client.close()

    def test_registry_wires_only_five_safe_operations(self) -> None:
        registry = build_api_service_registry()
        for name in (
            "financial_analytics",
            "dcf_valuation",
            "portfolio_analysis",
            "risk_analysis",
            "report_compose",
        ):
            self.assertTrue(callable(getattr(registry, name)), name)
        self.assertIsNone(registry.agent_run)
        self.assertIsNone(registry.rag_retrieve)
        self.assertIsNone(registry.report_export)

    def test_governance_flags_default_to_disabled(self) -> None:
        flags = FeatureFlags()
        self.assertFalse(flags.agent_runs_enabled)
        self.assertFalse(flags.rag_retrieval_enabled)
        self.assertFalse(flags.report_export_enabled)

    def test_analytics_adapter_serialises_domain_reports_explicitly(self) -> None:
        class SyntheticReport:
            def to_dict(self):
                return {"company_id": "SYNTH-001", "period_count": 1}

        class SyntheticAnalyticsEngine:
            def __init__(self):
                self.received_records = None

            def analyze(self, records):
                self.received_records = records
                return (SyntheticReport(),)

        engine = SyntheticAnalyticsEngine()
        registry = build_api_service_registry(analytics_engine=engine)
        records = [{"fixture": "synthetic-only"}]
        output = registry.financial_analytics({"records": records})
        self.assertEqual(engine.received_records, records)
        self.assertEqual(output, [{"company_id": "SYNTH-001", "period_count": 1}])

    def test_local_health_route_is_live(self) -> None:
        response = self.client.get("/api/v1/health/live")
        self.assertEqual(response.status_code, 200, response.text)
        self.assertIn("data", response.json())

    def test_dashboard_does_not_fabricate_metrics_or_enable_sensitive_features(self) -> None:
        response = self.client.get("/api/v1/dashboard/summary")
        self.assertEqual(response.status_code, 200, response.text)
        data = response.json()["data"]
        self.assertEqual(data["data_status"], "not_connected")
        self.assertIsNone(data["selected_company_count"])
        self.assertIsNone(data["approved_source_count"])
        self.assertEqual(data["metrics"], [])
        self.assertFalse(data["capabilities"]["agent_runs"])
        self.assertFalse(data["capabilities"]["rag_retrieval"])
        self.assertFalse(data["capabilities"]["report_export"])

    def test_agent_route_stays_disabled(self) -> None:
        response = self.client.post(
            "/api/v1/agents/runs",
            json={"request_id": "adapter-test", "question": "synthetic test", "task_type": "analysis"},
        )
        self.assertEqual(response.status_code, 503, response.text)
        self.assertEqual(response.json()["error"]["code"], "FEATURE_DISABLED")

    def test_rag_route_stays_disabled(self) -> None:
        response = self.client.post("/api/v1/rag/retrieve", json={"query": "synthetic test"})
        self.assertEqual(response.status_code, 503, response.text)
        self.assertEqual(response.json()["error"]["code"], "FEATURE_DISABLED")

    def test_export_route_stays_disabled(self) -> None:
        response = self.client.post(
            "/api/v1/reports/export",
            json={"report": {"title": "Synthetic test"}, "format": "json", "filename": "synthetic"},
        )
        self.assertEqual(response.status_code, 503, response.text)
        self.assertEqual(response.json()["error"]["code"], "FEATURE_DISABLED")

    def test_analytics_domain_validation_is_translated_to_safe_422(self) -> None:
        response = self.client.post(
            "/api/v1/analytics/financial-statements",
            json={"records": [{"metric_value": "DO_NOT_ECHO"}]},
        )
        self.assertEqual(response.status_code, 422, response.text)
        self.assertEqual(response.json()["error"]["code"], "DOMAIN_INPUT_INVALID")
        self.assertNotIn("DO_NOT_ECHO", response.text)

    def test_dcf_domain_validation_is_translated_to_safe_422(self) -> None:
        response = self.client.post("/api/v1/valuation/dcf", json={"valuation": {"schema_version": 99}})
        self.assertEqual(response.status_code, 422, response.text)
        self.assertEqual(response.json()["error"]["code"], "DOMAIN_INPUT_INVALID")

    def test_portfolio_domain_validation_is_translated_to_safe_422(self) -> None:
        response = self.client.post("/api/v1/portfolios/analyse", json={"portfolio": {"schema_version": 99}})
        self.assertEqual(response.status_code, 422, response.text)
        self.assertEqual(response.json()["error"]["code"], "DOMAIN_INPUT_INVALID")

    def test_portfolio_adapter_accepts_a_synthetic_cash_only_fixture(self) -> None:
        response = self.client.post(
            "/api/v1/portfolios/analyse",
            json={
                "portfolio": {
                    "schema_version": 1,
                    "portfolio": {
                        "portfolio_id": "SYNTH-PORT-01",
                        "portfolio_name": "Synthetic cash-only fixture",
                    },
                    "as_of_date": "2026-12-04",
                    "currency": "USD",
                    "opening_cash": "1000.00",
                    "instruments": [
                        {
                            "symbol": "SYNTH1",
                            "name": "Synthetic fixture instrument",
                            "asset_class": "equity",
                            "currency": "USD",
                        }
                    ],
                    "transactions": [],
                    "market_prices": [],
                    "provenance": {
                        "prepared_by": "Part 13 synthetic test",
                        "assumption_notes": "Cash-only API adapter fixture.",
                        "is_synthetic": True,
                    },
                }
            },
        )
        self.assertEqual(response.status_code, 200, response.text)
        data = response.json()["data"]
        self.assertEqual(data["status"], "completed")
        self.assertEqual(Decimal(data["summary"]["total_portfolio_value"]), Decimal("1000.00"))

    def test_risk_domain_validation_is_translated_to_safe_422(self) -> None:
        response = self.client.post("/api/v1/risk/analyse", json={"risk": {"schema_version": 99}})
        self.assertEqual(response.status_code, 422, response.text)
        self.assertEqual(response.json()["error"]["code"], "DOMAIN_INPUT_INVALID")

    def test_report_render_is_in_memory_and_escapes_html(self) -> None:
        response = self.client.post(
            "/api/v1/reports/render",
            json={
                "report": {
                    "title": "<script>bad()</script>",
                    "summary": "Synthetic content",
                    "sections": [{"title": "Heading", "body": "<img src=x onerror=bad()>"}],
                },
                "format": "html",
            },
        )
        self.assertEqual(response.status_code, 200, response.text)
        rendered = response.json()["data"]["content"]
        self.assertNotIn("<script>", rendered)
        self.assertNotIn("<img", rendered)
        self.assertIn("&lt;script&gt;", rendered)


if __name__ == "__main__":
    unittest.main(verbosity=2)
