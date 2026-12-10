from hashlib import sha256

from finsight.research_reporting.claims import ClaimValidator
from finsight.research_reporting.contracts import CalculationReference, FinancialFactPack, ReportClaim


def test_disclosed_fact_supported_by_existing_evidence(evidence_bundle, fact_pack):
    result = ClaimValidator.validate([
        ReportClaim(claim_id="c1", text="Revenue was 125.0 million GBP.", claim_type="disclosed_fact", evidence_ids=["chunk-001"])
    ], evidence_bundle, fact_pack)
    assert result[0].support_status == "supported"


def test_fact_without_evidence_is_unsupported(evidence_bundle, fact_pack):
    result = ClaimValidator.validate([
        ReportClaim(claim_id="c1", text="Unreferenced revenue claim.", claim_type="disclosed_fact")
    ], evidence_bundle, fact_pack)
    assert result[0].support_status == "unsupported"
    assert "EVIDENCE_REFERENCE_REQUIRED" in result[0].support_reasons


def test_unknown_evidence_reference_is_unsupported(evidence_bundle, fact_pack):
    result = ClaimValidator.validate([
        ReportClaim(claim_id="c1", text="Claim.", claim_type="disclosed_fact", evidence_ids=["unknown"])
    ], evidence_bundle, fact_pack)
    assert result[0].support_status == "unsupported"


def test_calculated_result_requires_known_calculation(evidence_bundle):
    result = ClaimValidator.validate([
        ReportClaim(claim_id="c1", text="Margin is 25%.", claim_type="calculated_result", calculation_ids=["calc-1"])
    ], evidence_bundle, FinancialFactPack())
    assert result[0].support_status == "unsupported"


def test_calculated_result_passes_with_known_calculation(evidence_bundle):
    calculation = CalculationReference(
        calculation_id="calc-1", engine_name="part04", method="margin", result_sha256=sha256(b"result").hexdigest(),
    )
    pack = FinancialFactPack(calculations=[calculation])
    result = ClaimValidator.validate([
        ReportClaim(claim_id="c1", text="Margin is 25%.", claim_type="calculated_result", calculation_ids=["calc-1"])
    ], evidence_bundle, pack)
    assert result[0].support_status == "supported"


def test_assumption_requires_explicit_basis(evidence_bundle, fact_pack):
    result = ClaimValidator.validate([
        ReportClaim(claim_id="c1", text="Assume a constant growth rate.", claim_type="assumption")
    ], evidence_bundle, fact_pack)
    assert result[0].support_status == "unsupported"


def test_assumption_with_basis_is_supported(evidence_bundle, fact_pack):
    result = ClaimValidator.validate([
        ReportClaim(claim_id="c1", text="Assume a constant growth rate.", claim_type="assumption", assumption_basis="User-supplied scenario assumption.")
    ], evidence_bundle, fact_pack)
    assert result[0].support_status == "supported"


def test_non_material_unsupported_claim_requires_review_not_hard_failure(evidence_bundle, fact_pack):
    result = ClaimValidator.validate([
        ReportClaim(claim_id="c1", text="A non-material observation.", claim_type="interpretation", material=False)
    ], evidence_bundle, fact_pack)
    assert result[0].support_status == "review_required"
