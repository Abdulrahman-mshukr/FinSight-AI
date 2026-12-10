from finsight.research_reporting.contracts import ReportClaim, ReportDraft, ReportSection
from finsight.research_reporting.renderers import render_html, render_json, render_markdown
from finsight.research_reporting.service import ResearchReportingService


def make_report(scope_policy, research_request, evidence_bundle, fact_pack):
    draft = ReportDraft(
        executive_summary="Synthetic summary",
        sections=[ReportSection(section_id="s1", title="Overview", body="<script>alert(1)</script>", claim_ids=["c1"])],
        claims=[ReportClaim(claim_id="c1", text="Revenue disclosed.", claim_type="disclosed_fact", evidence_ids=["chunk-001"])],
    )
    return ResearchReportingService(scope_policy).create_report(research_request, draft, evidence_bundle, fact_pack)


def test_json_renderer_emits_valid_json(scope_policy, research_request, evidence_bundle, fact_pack):
    import json
    rendered = render_json(make_report(scope_policy, research_request, evidence_bundle, fact_pack))
    assert json.loads(rendered)["request"]["locale"] == "en-GB"


def test_markdown_renderer_contains_sources(scope_policy, research_request, evidence_bundle, fact_pack):
    rendered = render_markdown(make_report(scope_policy, research_request, evidence_bundle, fact_pack))
    assert "Synthetic Annual Report" in rendered
    assert "chunk-001" in rendered
    assert "SHA256" in rendered


def test_html_renderer_escapes_untrusted_section_text(scope_policy, research_request, evidence_bundle, fact_pack):
    rendered = render_html(make_report(scope_policy, research_request, evidence_bundle, fact_pack))
    assert "&lt;script&gt;" in rendered
    assert "<script>alert(1)</script>" not in rendered


def test_arabic_html_sets_rtl_direction(scope_policy, evidence_bundle, fact_pack):
    from finsight.research_reporting.contracts import ResearchRequest
    request = ResearchRequest(report_type="executive_brief", subject="ملخص", locale="ar-SA")
    report = ResearchReportingService(scope_policy).create_report(request, ReportDraft(), evidence_bundle, fact_pack)
    rendered = render_html(report)
    assert 'dir="rtl"' in rendered
    assert 'lang="ar"' in rendered
