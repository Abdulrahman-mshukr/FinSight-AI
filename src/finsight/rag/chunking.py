from __future__ import annotations

import hashlib
import re
import uuid
from typing import Iterable

from .contracts import DocumentMetadata, FinancialChunk, ParsedPage
from .security import sanitize_untrusted_text
from .table_extraction import table_to_text

CHUNKING_VERSION = "financial-aware-v1"
_HEADING = re.compile(r"^\s{0,3}(#{1,6}\s+.+|[A-Z][A-Z0-9 /&()'’-]{3,100})\s*$")


def _split_long_paragraph(text: str, limit: int, overlap: int) -> list[str]:
    pieces: list[str] = []
    start = 0
    while start < len(text):
        end = min(len(text), start + limit)
        if end < len(text):
            boundary = text.rfind(" ", start + max(1, limit // 2), end)
            if boundary > start:
                end = boundary
        piece = text[start:end].strip()
        if piece:
            pieces.append(piece)
        if end >= len(text):
            break
        start = max(start + 1, end - overlap)
    return pieces


def _pack_text(text: str, chunk_size: int, overlap: int) -> list[tuple[str, str | None]]:
    paragraphs = [part.strip() for part in re.split(r"\n\s*\n", text) if part.strip()]
    output: list[tuple[str, str | None]] = []
    current: list[str] = []
    current_heading: str | None = None
    current_length = 0

    def flush() -> None:
        nonlocal current, current_length
        if current:
            output.append(("\n\n".join(current).strip(), current_heading))
            current = []
            current_length = 0

    for paragraph in paragraphs:
        if _HEADING.match(paragraph) and len(paragraph) < 140:
            flush()
            current_heading = paragraph.lstrip("# ").strip()
            current = [paragraph]
            current_length = len(paragraph)
            continue
        parts = _split_long_paragraph(paragraph, chunk_size, overlap) if len(paragraph) > chunk_size else [paragraph]
        for part in parts:
            extra = len(part) + (2 if current else 0)
            if current and current_length + extra > chunk_size:
                flush()
                if current_heading:
                    current = [f"SECTION: {current_heading}"]
                    current_length = len(current[0])
            current.append(part)
            current_length += len(part) + (2 if len(current) > 1 else 0)
    flush()
    return output


def chunk_document(
    document: DocumentMetadata, pages: Iterable[ParsedPage], *,
    chunk_size: int = 1600, overlap: int = 160,
) -> tuple[FinancialChunk, ...]:
    if not isinstance(chunk_size, int) or chunk_size < 128:
        raise ValueError("chunk_size must be an integer of at least 128")
    if not isinstance(overlap, int) or overlap < 0 or overlap >= chunk_size:
        raise ValueError("overlap must be non-negative and smaller than chunk_size")

    chunks: list[FinancialChunk] = []
    for page in pages:
        safe_text, injection = sanitize_untrusted_text(page.text)
        for content, heading in _pack_text(safe_text, chunk_size, overlap):
            if not content.strip():
                continue
            index = len(chunks)
            fingerprint = hashlib.sha256(content.encode("utf-8")).hexdigest()
            chunk_id = str(uuid.uuid5(uuid.NAMESPACE_URL, f"{document.document_id}:{page.page_number}:text:{index}:{fingerprint}"))
            chunks.append(FinancialChunk(
                chunk_id=chunk_id, document_id=document.document_id, chunk_index=index,
                chunk_type="text", content=content, page_number=page.page_number,
                section=heading or page.section, table_title=None,
                source_file_hash=document.file_sha256, issuer=document.issuer,
                company_id=document.company_id, fiscal_year=document.fiscal_year,
                fiscal_period=document.fiscal_period, currency=document.currency, unit=document.unit,
                language=document.language, is_synthetic=document.is_synthetic,
                contains_prompt_injection=injection,
                metadata={"chunking_version": CHUNKING_VERSION},
            ))
        for table in page.tables:
            content = table_to_text(table)
            safe_content, table_injection = sanitize_untrusted_text(content)
            index = len(chunks)
            fingerprint = hashlib.sha256(safe_content.encode("utf-8")).hexdigest()
            chunk_id = str(uuid.uuid5(uuid.NAMESPACE_URL, f"{document.document_id}:{page.page_number}:table:{table.table_id}:{fingerprint}"))
            chunks.append(FinancialChunk(
                chunk_id=chunk_id, document_id=document.document_id, chunk_index=index,
                chunk_type="table", content=safe_content, page_number=page.page_number,
                section=page.section, table_title=table.title, table_headers=table.headers,
                source_file_hash=document.file_sha256, issuer=document.issuer,
                company_id=document.company_id, fiscal_year=document.fiscal_year,
                fiscal_period=document.fiscal_period, currency=table.currency or document.currency,
                unit=table.unit or document.unit, language=document.language,
                is_synthetic=document.is_synthetic,
                contains_prompt_injection=table_injection,
                metadata={"chunking_version": CHUNKING_VERSION, "table_id": table.table_id},
            ))
    return tuple(chunks)
