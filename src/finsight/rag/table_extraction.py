from __future__ import annotations

from typing import Iterable

from .contracts import FinancialTable


def normalize_table_rows(rows: Iterable[Iterable[object]]) -> tuple[tuple[str, ...], ...]:
    normalized: list[tuple[str, ...]] = []
    for row in rows:
        cells = tuple(" ".join(str(cell or "").split()) for cell in row)
        if any(cells):
            normalized.append(cells)
    return tuple(normalized)


def table_to_text(table: FinancialTable) -> str:
    lines = [f"TABLE: {table.title}"]
    if table.currency:
        lines.append(f"CURRENCY: {table.currency}")
    if table.unit:
        lines.append(f"UNIT: {table.unit}")
    headers = table.headers
    if headers:
        lines.append(" | ".join(headers))
        lines.append(" | ".join("---" for _ in headers))
    for row in table.rows:
        padded = row + tuple("" for _ in range(max(0, len(headers) - len(row))))
        lines.append(" | ".join(padded))
    return "\n".join(lines)


def make_financial_table(
    table_id: str, page_number: int, rows: Iterable[Iterable[object]],
    *, title: str | None = None, currency: str | None = None, unit: str | None = None,
) -> FinancialTable | None:
    normalized = normalize_table_rows(rows)
    if not normalized:
        return None
    headers = normalized[0]
    body = normalized[1:]
    return FinancialTable(
        table_id=table_id, page_number=page_number,
        title=(title or f"Extracted table {table_id}").strip(),
        headers=headers, rows=body, currency=currency, unit=unit,
    )
