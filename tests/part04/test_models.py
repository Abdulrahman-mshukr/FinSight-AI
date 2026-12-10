from datetime import date
from decimal import Decimal

import pytest

from finsight.analytics.models import AnalyticsInputError, FinancialFactRecord


def raw_row(**overrides):
    row = {
        "company_id": "ACME", "company_name": "Acme", "period_end": "2024-12-31",
        "period_start": "2024-01-01", "period_kind": "duration", "period_type": "annual",
        "fiscal_year": 2024, "fiscal_period": "FY", "statement_type": "income_statement",
        "metric_name": "revenue", "metric_value": "100.25", "currency": "USD", "unit": "USD",
        "scale": 0, "source_id": "test", "source_version": "v1", "is_synthetic": True,
    }
    row.update(overrides)
    return row


def test_from_processed_part03_mapping_preserves_decimal_provenance_and_scale():
    fact = FinancialFactRecord.from_record(raw_row(metric_value="1.25", scale=6, external_record_id="abc"))
    assert fact.reported_value == Decimal("1.25")
    assert fact.base_value == Decimal("1250000.00")
    assert fact.external_record_id == "abc"
    assert fact.is_synthetic is True
    assert fact.period_start == date(2024, 1, 1)


def test_from_financial_fact_dataclass_shape():
    fact = FinancialFactRecord.from_record(raw_row())
    assert fact.company_id == "ACME"
    assert fact.metric_name == "revenue"


def test_instant_fact_rejects_period_start():
    with pytest.raises(AnalyticsInputError, match="instant facts"):
        FinancialFactRecord.from_record(raw_row(period_kind="instant", period_type="instant"))


def test_duration_fact_requires_start():
    with pytest.raises(AnalyticsInputError, match="require period_start"):
        FinancialFactRecord.from_record(raw_row(period_start=None))


def test_non_finite_decimal_is_rejected():
    with pytest.raises(AnalyticsInputError, match="finite"):
        FinancialFactRecord.from_record(raw_row(metric_value="NaN"))


def test_currency_validation():
    with pytest.raises(AnalyticsInputError, match="three-letter"):
        FinancialFactRecord.from_record(raw_row(currency="US"))


def test_adapter_accepts_real_part03_financial_fact_dataclass_with_provenance():
    from datetime import date
    from finsight.ingestion.contracts import FinancialFact, Provenance

    source_fact = FinancialFact(
        company_id="ACME",
        company_name="Acme",
        metric_name="revenue",
        metric_value=Decimal("1.25"),
        currency="USD",
        unit="USD",
        period_kind="duration",
        period_type="annual",
        period_start=date(2024, 1, 1),
        period_end=date(2024, 12, 31),
        fiscal_year=2024,
        fiscal_period="FY",
        scale=6,
        statement_type="income_statement",
        original_concept="Revenues",
        source_version="sec-v1",
        provenance=Provenance.now(
            "sec-edgar-candidate",
            external_record_id="accession-123:Revenues:USD:2024-12-31",
            source_uri="https://example.invalid/filing",
            original_label="Revenue",
            mapping_version="us-gaap-starter-v1",
            is_synthetic=False,
        ),
    )
    adapted = FinancialFactRecord.from_record(source_fact)
    assert adapted.reported_value == Decimal("1.25")
    assert adapted.base_value == Decimal("1250000.00")
    assert adapted.source_id == "sec-edgar-candidate"
    assert adapted.external_record_id == "accession-123:Revenues:USD:2024-12-31"
    assert adapted.source_uri == "https://example.invalid/filing"
    assert adapted.mapping_version == "us-gaap-starter-v1"
