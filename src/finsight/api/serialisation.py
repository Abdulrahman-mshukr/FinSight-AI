"""Deterministic serialisation and safe report rendering."""
import html
import json
from decimal import Decimal
from typing import Any


def to_jsonable(value: Any) -> Any:
    if isinstance(value, Decimal):
        return format(value, "f")
    if hasattr(value, "model_dump"):
        return value.model_dump(mode="json")
    if hasattr(value, "__dataclass_fields__"):
        return {key: to_jsonable(val) for key, val in vars(value).items()}
    if isinstance(value, dict):
        return {str(key): to_jsonable(val) for key, val in value.items()}
    if isinstance(value, (list, tuple)):
        return [to_jsonable(item) for item in value]
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    return str(value)


def render_report(report: dict[str, Any], output_format: str) -> str:
    safe_report = to_jsonable(report)
    if output_format == "json":
        return json.dumps(safe_report, ensure_ascii=False, indent=2, sort_keys=True)
    title = str(safe_report.get("title") or safe_report.get("subject") or "Financial report")
    sections = safe_report.get("sections", [])
    if not isinstance(sections, list):
        sections = []
    if output_format == "markdown":
        lines = [f"# {title}", ""]
        summary = safe_report.get("summary")
        if summary:
            lines.extend([str(summary), ""])
        for section in sections:
            if isinstance(section, dict):
                heading = str(section.get("title") or section.get("heading") or "Section")
                body = section.get("body", section.get("content", ""))
                lines.extend([f"## {heading}", "", str(body), ""])
        return "\n".join(lines).rstrip() + "\n"
    if output_format == "html":
        parts = [
            "<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\">",
            f"<title>{html.escape(title)}</title></head><body>",
            f"<main><h1>{html.escape(title)}</h1>",
        ]
        if safe_report.get("summary"):
            parts.append(f"<p>{html.escape(str(safe_report['summary']))}</p>")
        for section in sections:
            if isinstance(section, dict):
                heading = str(section.get("title") or section.get("heading") or "Section")
                body = section.get("body", section.get("content", ""))
                parts.append(f"<section><h2>{html.escape(heading)}</h2><p>{html.escape(str(body))}</p></section>")
        parts.append("</main></body></html>")
        return "".join(parts)
    raise ValueError("Unsupported report format.")
