import json
import unittest

from fastapi.testclient import TestClient
from finsight.application.api_application import app


ARABIC_SUBJECT = "\u0634\u0631\u0643\u0629 \u0627\u062e\u062a\u0628\u0627\u0631 \u0627\u0641\u062a\u0631\u0627\u0636\u064a\u0629"
ARABIC_TITLE = "\u062a\u0642\u0631\u064a\u0631 \u0628\u062d\u062b \u0645\u0627\u0644\u064a \u0627\u062e\u062a\u0628\u0627\u0631\u064a"


class ArabicRTLValidationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def make_payload(self, output_format):
        return {
            "report": {
                "request": {
                    "report_type": "company_research",
                    "subject": ARABIC_SUBJECT,
                    "company_id": "SYNTHETIC-COMPANY-AR-001",
                    "locale": "ar-SA",
                },
                "status": "blocked",
                "title": ARABIC_TITLE,
            },
            "format": output_format,
        }

    def test_html_contains_real_arabic_and_rtl_metadata(self):
        response = self.client.post(
            "/api/v1/reports/research-artifact/render",
            json=self.make_payload("html"),
        )

        self.assertEqual(response.status_code, 200, response.text)

        body = response.json()
        content = body["content"]

        self.assertEqual(body["format"], "html")
        self.assertEqual(body["locale"], "ar-SA")
        self.assertIn('lang="ar"', content)
        self.assertIn('dir="rtl"', content)
        self.assertIn(ARABIC_TITLE, content)
        self.assertNotIn("Ø", content)
        self.assertNotIn("\uFFFD", content)

    def test_markdown_preserves_real_arabic_text(self):
        response = self.client.post(
            "/api/v1/reports/research-artifact/render",
            json=self.make_payload("markdown"),
        )

        self.assertEqual(response.status_code, 200, response.text)

        content = response.json()["content"]

        self.assertIn(ARABIC_TITLE, content)
        self.assertNotIn("Ø", content)
        self.assertNotIn("\uFFFD", content)

    def test_json_preserves_real_arabic_text(self):
        response = self.client.post(
            "/api/v1/reports/research-artifact/render",
            json=self.make_payload("json"),
        )

        self.assertEqual(response.status_code, 200, response.text)

        content = response.json()["content"]
        rendered_report = json.loads(content)

        self.assertEqual(rendered_report["title"], ARABIC_TITLE)
        self.assertEqual(
            rendered_report["request"]["subject"],
            ARABIC_SUBJECT,
        )


if __name__ == "__main__":
    unittest.main()