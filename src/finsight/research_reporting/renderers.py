from __future__ import annotations

import html
import json
from decimal import Decimal
from typing import Literal

from .contracts import ReportArtifact
from .exceptions import ReportArtifactError


_LABELS = {
    "en-GB": {
        "status": "Status", "summary": "Executive Summary", "sections": "Research Sections",
        "facts": "Financial Facts", "claims": "Claims and Evidence Status", "citations": "Sources and Citations",
        "limitations": "Limitations", "warnings": "Warnings", "metric": "Metric", "value": "Value", "period": "Period",
        "unit": "Unit", "currency": "Currency", "company": "Company", "page": "Page",
        "support": "Support status", "references": "References", "source": "Source", "quote": "Source excerpt",
    },
    "ar-SA": {
        "status": "الحالة", "summary": "الملخص التنفيذي", "sections": "أقسام البحث",
        "facts": "الحقائق المالية", "claims": "الادعاءات وحالة الأدلة", "citations": "المصادر والاستشهادات",
        "limitations": "القيود", "warnings": "التحذيرات", "metric": "المؤشر", "value": "القيمة", "period": "الفترة",
        "unit": "الوحدة", "currency": "العملة", "company": "الشركة", "page": "الصفحة",
        "support": "حالة الدعم", "references": "المراجع", "source": "المصدر", "quote": "مقتطف المصدر",
    },
}


def _markdown_escape(value: object) -> str:
    text = str(value)
    return (text.replace("\\", "\\\\").replace("`", "\\`")
            .replace("<", "&lt;").replace(">", "&gt;").replace("|", "\\|"))


def render_json(report: ReportArtifact) -> str:
    return json.dumps(report.model_dump(mode="json"), ensure_ascii=False, sort_keys=True, indent=2)


def render_markdown(report: ReportArtifact) -> str:
    labels = _LABELS[report.request.locale]
    lines = [
        f"# {_markdown_escape(report.title)}",
        "",
        f"**{labels['status']}:** {_markdown_escape(report.status)}",
        f"**Report ID:** `{_markdown_escape(report.report_id)}`",
        f"**Version:** `{_markdown_escape(report.report_version)}`",
        "",
        f"## {labels['summary']}",
        _markdown_escape(report.executive_summary or ("لم يُقدَّم ملخص تنفيذي." if report.request.locale == "ar-SA" else "No executive summary was supplied.")),
    ]
    if report.executive_summary_claim_ids:
        lines.append(f"**{labels['references']}:** " + ", ".join(_markdown_escape(item) for item in report.executive_summary_claim_ids))
    lines.extend(["", f"## {labels['sections']}"])
    for section in report.sections:
        lines.extend([f"### {_markdown_escape(section.title)}", _markdown_escape(section.body)])
        if section.claim_ids:
            lines.append(f"**{labels['references']}:** " + ", ".join(_markdown_escape(item) for item in section.claim_ids))
        lines.append("")
    lines.extend([f"## {labels['facts']}", ""])
    if report.facts:
        lines.extend([
            f"| {labels['metric']} | {labels['company']} | {labels['value']} | {labels['currency']} | {labels['unit']} | {labels['period']} |",
            "|---|---|---:|---|---|---|",
        ])
        for fact in report.facts:
            value = format(fact.value, "f") if isinstance(fact.value, Decimal) else str(fact.value)
            lines.append(
                f"| {_markdown_escape(fact.metric_name)} | {_markdown_escape(fact.company_id or '—')} | "
                f"{_markdown_escape(value)} | {_markdown_escape(fact.currency or '—')} | "
                f"{_markdown_escape(fact.unit or '—')} | {_markdown_escape(fact.period)} |"
            )
    else:
        lines.append("لا توجد حقائق مالية مقدمة." if report.request.locale == "ar-SA" else "No financial facts were supplied.")
    lines.extend(["", f"## {labels['claims']}", ""])
    for item in report.claims:
        refs = ", ".join(item.claim.evidence_ids + item.claim.calculation_ids) or "—"
        lines.append(
            f"- **[{_markdown_escape(item.support_status)}]** {_markdown_escape(item.claim.text)} "
            f"({labels['references']}: {_markdown_escape(refs)})"
        )
    lines.extend(["", f"## {labels['citations']}", ""])
    for citation in report.citations:
        lines.append(
            f"- `{_markdown_escape(citation.evidence_id)}` — {_markdown_escape(citation.document_title)}, "
            f"{labels['page']} {citation.page_number}, {_markdown_escape(citation.period or 'period not stated')}, "
            f"{labels['source']} `{_markdown_escape(citation.source_id)}`, "
            f"{labels['company']} `{_markdown_escape(citation.company_id or '—')}`, "
            f"SHA256 `{_markdown_escape(citation.file_sha256)}`.  \n"
            f"  > {_markdown_escape(citation.quoted_span)}"
        )
    for section_label, values in ((labels["limitations"], report.limitations), (labels["warnings"], report.warnings)):
        lines.extend(["", f"## {section_label}", ""])
        lines.extend([f"- {_markdown_escape(item)}" for item in values] or ["- —"])
    lines.append("")
    return "\n".join(lines)


def render_html(report: ReportArtifact) -> str:
    labels = _LABELS[report.request.locale]
    direction = "rtl" if report.request.locale == "ar-SA" else "ltr"
    language = "ar" if report.request.locale == "ar-SA" else "en-GB"
    h = html.escape
    section_html = "".join(
        f"<section><h2>{h(section.title)}</h2><p>{h(section.body)}</p>"
        + (f"<small>{h(labels['references'])}: {h(', '.join(section.claim_ids))}</small>" if section.claim_ids else "")
        + "</section>" for section in report.sections
    )
    summary_refs_html = (
        f"<p><small>{h(labels['references'])}: {h(', '.join(report.executive_summary_claim_ids))}</small></p>"
        if report.executive_summary_claim_ids else ""
    )
    facts_html = "".join(
        "<tr>" + "".join(f"<td>{h(str(value))}</td>" for value in (
            fact.metric_name, fact.company_id or "—", format(fact.value, "f"), fact.currency or "—", fact.unit or "—", fact.period,
        )) + "</tr>" for fact in report.facts
    )
    citation_html = "".join(
        f"<li><code>{h(item.evidence_id)}</code> — {h(item.document_title)}, {labels['page']} {item.page_number}; "
        f"{h(item.period or 'period not stated')}; {labels['source']} {h(item.source_id)}; "
        f"{labels['company']} {h(item.company_id or '—')}; SHA256 <code>{h(item.file_sha256)}</code>"
        f"<blockquote>{h(item.quoted_span)}</blockquote></li>"
        for item in report.citations
    )
    limitation_html = "".join(f"<li>{h(item)}</li>" for item in report.limitations)
    warning_html = "".join(f"<li>{h(item)}</li>" for item in report.warnings)
    claim_html = "".join(
        f"<li><strong>{h(item.support_status)}</strong> {h(item.claim.text)} "
        f"<small>{h(labels['references'])}: {h(', '.join(item.claim.evidence_ids + item.claim.calculation_ids) or '—')}</small></li>"
        for item in report.claims
    )
    return (
        "<!doctype html><html lang=\"" + language + "\"><head><meta charset=\"utf-8\">"
        "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\"><title>" + h(report.title) +
        "</title><style>body{font-family:Arial,sans-serif;max-width:1100px;margin:2rem auto;padding:0 1rem;line-height:1.65}"
        "table{border-collapse:collapse;width:100%}td,th{border:1px solid #bbb;padding:.45rem;text-align:start}"
        "code{overflow-wrap:anywhere}</style></head><body dir=\"" + direction + "\"><main><h1>" + h(report.title) +
        "</h1><p><strong>" + labels["status"] + ":</strong> " + h(report.status) + "</p><h2>" + labels["summary"] +
        "</h2><p>" + h(report.executive_summary) + "</p>" + summary_refs_html + section_html + "<h2>" + labels["facts"] +
        "</h2><table><thead><tr><th>" + labels["metric"] + "</th><th>" + labels["company"] + "</th><th>" + labels["value"] + "</th><th>" + labels["currency"] +
        "</th><th>" + labels["unit"] + "</th><th>" + labels["period"] + "</th></tr></thead><tbody>" + facts_html +
        "</tbody></table><h2>" + labels["claims"] + "</h2><ul>" + claim_html + "</ul><h2>" + labels["citations"] +
        "</h2><ul>" + citation_html + "</ul><h2>" + labels["limitations"] + "</h2><ul>" + limitation_html +
        "</ul><h2>" + labels["warnings"] + "</h2><ul>" + warning_html + "</ul></main></body></html>"
    )


def render_report(report: ReportArtifact, format: Literal["json", "markdown", "html"]) -> str:
    if format == "json":
        return render_json(report)
    if format == "markdown":
        return render_markdown(report)
    if format == "html":
        return render_html(report)
    raise ReportArtifactError("unsupported report format")
