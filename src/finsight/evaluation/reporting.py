from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .contracts import EvaluationReport, QualityGateDecision


def report_to_dict(report: EvaluationReport, decision: QualityGateDecision | None = None) -> dict[str, Any]:
    result = report.model_dump(mode="json")
    if decision is not None:
        result["quality_gate"] = decision.model_dump(mode="json")
    return result


def render_markdown(report: EvaluationReport, decision: QualityGateDecision | None = None) -> str:
    lines = [
        "# FinSight AI Evaluation Report", "",
        f"- Report ID: `{report.report_id}`",
        f"- Dataset: `{report.dataset_id}` / `{report.dataset_version}`",
        f"- Dataset SHA256: `{report.dataset_sha256}`",
        f"- Cases: {report.case_count}",
        f"- Passed: {report.passed_cases}",
        f"- Failed: {report.failed_cases}", "",
        "## Metrics", "", "| Metric | Value |", "|---|---:|",
    ]
    for name, value in sorted(report.metrics.items()):
        lines.append(f"| `{name}` | {value:.6g} |")
    lines.extend(["", "## Case outcomes", "", "| Case | Category | Passed | Findings |", "|---|---|---:|---|"])
    for outcome in report.outcomes:
        findings = ", ".join(outcome.findings).replace("|", "\\|")
        lines.append(f"| `{outcome.case_id}` | {outcome.task_category} | {outcome.passed} | {findings} |")
    if decision is not None:
        lines.extend(["", "## Quality gate", "", f"**{decision.status}** (policy `{decision.policy_version}`)", ""])
        lines.extend(f"- BLOCK: {item}" for item in decision.blocked_reasons)
        lines.extend(f"- REVIEW: {item}" for item in decision.review_reasons)
    lines.extend(["", "## Interpretation", "", "LLM-as-judge scoring is not performed by this deterministic report renderer. Human review fields remain explicitly labelled.", ""])
    return "\n".join(lines)


def write_report(report: EvaluationReport, directory: str | Path, decision: QualityGateDecision | None = None) -> tuple[Path, Path]:
    target = Path(directory)
    target.mkdir(parents=True, exist_ok=True)
    json_path = target / f"evaluation-{report.report_id}.json"
    markdown_path = target / f"evaluation-{report.report_id}.md"
    json_path.write_text(json.dumps(report_to_dict(report, decision), ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    markdown_path.write_text(render_markdown(report, decision), encoding="utf-8")
    return json_path, markdown_path
