from __future__ import annotations

import uuid
from pathlib import Path

from .contracts import FinancialTable, ParsedPage
from .security import DocumentSecurityError, validate_document_file
from .table_extraction import make_financial_table


class DocumentParseError(ValueError):
    """A supported document could not be parsed safely."""


def parse_text_document(path: str | Path, *, max_bytes: int = 20 * 1024 * 1024) -> tuple[ParsedPage, ...]:
    info = validate_document_file(path, max_bytes=max_bytes, allowed_extensions={".txt", ".md"})
    text = info.path.read_text(encoding="utf-8-sig")
    segments = text.split("\f")
    pages = tuple(ParsedPage(page_number=index, text=segment.strip()) for index, segment in enumerate(segments, 1))
    return tuple(page for page in pages if page.text or len(segments) == 1)


def parse_pdf_document(
    path: str | Path, *, max_bytes: int = 20 * 1024 * 1024, max_pages: int = 500,
) -> tuple[ParsedPage, ...]:
    info = validate_document_file(path, max_bytes=max_bytes, allowed_extensions={".pdf"})
    try:
        from pypdf import PdfReader
        reader = PdfReader(str(info.path), strict=False)
        if reader.is_encrypted:
            raise DocumentParseError("Encrypted PDFs are not accepted")
        if len(reader.pages) == 0 or len(reader.pages) > max_pages:
            raise DocumentParseError(f"PDF page count must be between 1 and {max_pages}")
        page_texts = [(page.extract_text() or "").strip() for page in reader.pages]
    except DocumentParseError:
        raise
    except Exception as exc:
        raise DocumentParseError(f"PDF text extraction failed: {type(exc).__name__}") from exc

    tables_by_page: dict[int, list[FinancialTable]] = {}
    try:
        import pdfplumber
        with pdfplumber.open(str(info.path)) as pdf:
            for page_index, page in enumerate(pdf.pages, 1):
                extracted = page.extract_tables() or []
                for table_index, rows in enumerate(extracted, 1):
                    table = make_financial_table(
                        table_id=str(uuid.uuid5(uuid.NAMESPACE_URL, f"{info.sha256}:{page_index}:{table_index}")),
                        page_number=page_index, rows=rows, title=f"Extracted table {table_index}",
                    )
                    if table is not None:
                        tables_by_page.setdefault(page_index, []).append(table)
    except Exception:
        # Text extraction remains usable when optional table extraction fails.
        tables_by_page = {}

    return tuple(
        ParsedPage(page_number=index, text=text, tables=tuple(tables_by_page.get(index, [])))
        for index, text in enumerate(page_texts, 1)
    )


def parse_document(path: str | Path, *, max_bytes: int = 20 * 1024 * 1024, max_pages: int = 500) -> tuple[ParsedPage, ...]:
    suffix = Path(path).suffix.lower()
    if suffix in {".txt", ".md"}:
        return parse_text_document(path, max_bytes=max_bytes)
    if suffix == ".pdf":
        return parse_pdf_document(path, max_bytes=max_bytes, max_pages=max_pages)
    raise DocumentSecurityError(f"Unsupported document extension: {suffix or '<none>'}")
