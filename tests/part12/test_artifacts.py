import pytest

from finsight.research_reporting.artifacts import ReportArtifactWriter
from finsight.research_reporting.contracts import ReportDraft
from finsight.research_reporting.exceptions import ReportArtifactError
from finsight.research_reporting.service import ResearchReportingService


def test_writer_creates_new_markdown_artifact(tmp_path, scope_policy, research_request, evidence_bundle, fact_pack):
    report = ResearchReportingService(scope_policy).create_report(research_request, ReportDraft(), evidence_bundle, fact_pack)
    target = ReportArtifactWriter.write(report, tmp_path, "markdown", project_root=tmp_path)
    assert target.exists()
    assert target.suffix == ".md"


def test_writer_refuses_overwrite(tmp_path, scope_policy, research_request, evidence_bundle, fact_pack):
    report = ResearchReportingService(scope_policy).create_report(research_request, ReportDraft(), evidence_bundle, fact_pack)
    ReportArtifactWriter.write(report, tmp_path, "json", project_root=tmp_path)
    with pytest.raises(ReportArtifactError):
        ReportArtifactWriter.write(report, tmp_path, "json", project_root=tmp_path)


def test_writer_supports_html_and_json(tmp_path, scope_policy, research_request, evidence_bundle, fact_pack):
    report = ResearchReportingService(scope_policy).create_report(research_request, ReportDraft(), evidence_bundle, fact_pack)
    assert ReportArtifactWriter.write(report, tmp_path, "html", project_root=tmp_path).suffix == ".html"
    assert ReportArtifactWriter.write(report, tmp_path, "json", project_root=tmp_path).suffix == ".json"


def test_writer_rejects_unsupported_format(tmp_path, scope_policy, research_request, evidence_bundle, fact_pack):
    report = ResearchReportingService(scope_policy).create_report(research_request, ReportDraft(), evidence_bundle, fact_pack)
    with pytest.raises(ReportArtifactError):
        ReportArtifactWriter.write(report, tmp_path, "pdf", project_root=tmp_path)


def test_writer_refuses_output_outside_allowed_project_root(tmp_path, scope_policy, research_request, evidence_bundle, fact_pack):
    report = ResearchReportingService(scope_policy).create_report(research_request, ReportDraft(), evidence_bundle, fact_pack)
    allowed_root = tmp_path / "project"
    outside = tmp_path / "outside"
    with pytest.raises(ReportArtifactError, match="inside the approved project root"):
        ReportArtifactWriter.write(report, outside, "markdown", project_root=allowed_root)
    assert not outside.exists()
