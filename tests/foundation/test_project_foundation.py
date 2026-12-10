from __future__ import annotations

import json
import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class LocalisationContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.contract = json.loads(
            (ROOT / "config" / "i18n" / "locales.json").read_text(encoding="utf-8")
        )

    def test_supported_locales_are_explicit(self) -> None:
        self.assertEqual(self.contract["supportedLocales"], ["en-GB", "ar"])
        self.assertEqual(self.contract["defaultLocale"], "en-GB")

    def test_british_english_is_ltr_and_uses_western_digits(self) -> None:
        english = self.contract["locales"]["en-GB"]
        self.assertEqual(english["direction"], "ltr")
        self.assertEqual(english["numberingSystem"], "latn")
        self.assertEqual(english["digits"], "0123456789")
        self.assertEqual(english["writingStandard"], "British English")

    def test_modern_standard_arabic_is_rtl_and_uses_arabic_indic_digits(self) -> None:
        arabic = self.contract["locales"]["ar"]
        self.assertEqual(arabic["direction"], "rtl")
        self.assertEqual(arabic["numberingSystem"], "arab")
        self.assertEqual(arabic["digits"], "٠١٢٣٤٥٦٧٨٩")
        self.assertEqual(arabic["writingStandard"], "العربية الفصحى")
        self.assertEqual(arabic["numericContentDirection"], "ltr")
        self.assertEqual(arabic["numericIsolation"], "bdi")

    def test_both_locales_use_gregorian_financial_dates(self) -> None:
        for locale in self.contract["locales"].values():
            self.assertEqual(locale["calendar"], "gregory")
            self.assertEqual(locale["machineDateFormat"], "ISO-8601")

    def test_financial_values_remain_locale_neutral_and_exact(self) -> None:
        rules = self.contract["financialDataRules"]
        self.assertTrue(rules["apiPayloadLocaleNeutral"])
        self.assertTrue(rules["financialAmountsUseExactDecimalRepresentation"])
        self.assertTrue(rules["currencyConversionMustBeExplicit"])
        self.assertTrue(rules["rtlNumericRunsAreIsolated"])


class TypographyContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tokens = json.loads(
            (ROOT / "config" / "ui" / "typography.json").read_text(encoding="utf-8")
        )

    def test_system_font_stacks_are_defined_for_both_scripts(self) -> None:
        stacks = self.tokens["fontPolicy"]["stacks"]
        self.assertIn("Segoe UI", stacks["latin"])
        self.assertIn("Tahoma", stacks["arabic"])
        self.assertFalse(self.tokens["fontPolicy"]["downloadFonts"])

    def test_type_sizes_are_readable_and_consistent(self) -> None:
        sizes = self.tokens["fontSizePx"]
        self.assertEqual(sizes["minimum"], 14)
        self.assertEqual(sizes["body"], 16)
        self.assertGreaterEqual(sizes["table"], sizes["minimum"])
        self.assertGreater(sizes["heading1"], sizes["heading2"])

    def test_arabic_line_height_is_more_generous(self) -> None:
        line_height = self.tokens["lineHeight"]
        self.assertGreater(line_height["ar"], line_height["en-GB"])


class RepositoryFoundationTests(unittest.TestCase):
    def test_project_requires_python_312_and_declares_no_dependencies_yet(self) -> None:
        project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
        self.assertEqual(project["requires-python"], ">=3.12,<3.13")
        self.assertEqual(project["dependencies"], [])

    def test_gitignore_protects_local_state_and_secrets(self) -> None:
        ignore = (ROOT / ".gitignore").read_text(encoding="utf-8")
        for required in (".venv/", ".env", "!.env.example", "data/", "backups/", "models/", "*.zip"):
            self.assertIn(required, ignore)

    def test_environment_example_contains_only_non_secret_defaults(self) -> None:
        content = (ROOT / ".env.example").read_text(encoding="utf-8")
        self.assertIn("FINSIGHT_ENV=development", content)
        self.assertNotIn("API_KEY=", content)
        self.assertNotIn("PASSWORD=", content)
        self.assertNotIn("TOKEN=", content)

    def test_utf8_documents_are_readable(self) -> None:
        paths = (
            ROOT / "README.md",
            ROOT / "docs" / "part-02" / "bilingual_standard.md",
            ROOT / "config" / "i18n" / "locales.json",
        )
        for path in paths:
            text = path.read_text(encoding="utf-8")
            self.assertNotIn("�", text)


if __name__ == "__main__":
    unittest.main(verbosity=2)
