from hashlib import sha256

import pytest
from pydantic import ValidationError

from finsight.research_reporting.contracts import CalculationReference, FinancialFact
from finsight.research_reporting.exceptions import ClaimValidationError
from finsight.research_reporting.facts import FactPackBuilder


def test_fact_pack_builder_accepts_evidence_provenance(evidence_bundle, sample_fact):
    pack = FactPackBuilder.build([sample_fact], [], evidence_bundle)
    assert pack.facts[0].fact_id == sample_fact.fact_id


def test_fact_pack_builder_rejects_unretrieved_evidence(evidence_bundle):
    fact = FinancialFact(fact_id="f1", metric_name="Revenue", value="12", period="FY2025", evidence_ids=["missing"])
    with pytest.raises(ClaimValidationError):
        FactPackBuilder.build([fact], [], evidence_bundle)


def test_fact_pack_builder_rejects_unknown_calculation(evidence_bundle):
    fact = FinancialFact(fact_id="f1", metric_name="Revenue", value="12", period="FY2025", calculation_id="calc-missing")
    with pytest.raises(ClaimValidationError):
        FactPackBuilder.build([fact], [], evidence_bundle)


def test_fact_pack_builder_accepts_known_calculation(evidence_bundle):
    calculation = CalculationReference(
        calculation_id="calc-1", engine_name="part04", method="margin", result_sha256=sha256(b"result").hexdigest(),
    )
    fact = FinancialFact(fact_id="f1", metric_name="Margin", value="0.25", period="FY2025", calculation_id="calc-1")
    pack = FactPackBuilder.build([fact], [calculation], evidence_bundle)
    assert pack.calculations[0].calculation_id == "calc-1"


def test_fact_pack_builder_rejects_missing_calculation_input_fact(evidence_bundle):
    calculation = CalculationReference(
        calculation_id="calc-1", engine_name="part04", method="margin", result_sha256=sha256(b"result").hexdigest(),
        input_fact_ids=["missing-fact"],
    )
    with pytest.raises(ClaimValidationError):
        FactPackBuilder.build([], [calculation], evidence_bundle)


def test_fact_pack_builder_rejects_duplicate_fact_ids(evidence_bundle):
    fact = FinancialFact(fact_id="f1", metric_name="Revenue", value="12", period="FY2025", evidence_ids=["chunk-001"])
    with pytest.raises(ValidationError):
        FactPackBuilder.build([fact, fact], [], evidence_bundle)
