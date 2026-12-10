from __future__ import annotations

from collections.abc import Iterable, Mapping

from .contracts import Citation, DocumentMetadata, FinancialChunk


class CitationError(ValueError):
    """A citation is missing, forged, or outside the retrieved evidence set."""


def build_citation(chunk: FinancialChunk, document: DocumentMetadata, *, max_quote_chars: int = 360) -> Citation:
    if chunk.document_id != document.document_id:
        raise CitationError("Chunk and document identifiers do not match")
    if max_quote_chars < 40:
        raise ValueError("max_quote_chars must be at least 40")
    quote = " ".join(chunk.content.split())[:max_quote_chars]
    if not quote:
        raise CitationError("Cannot cite an empty evidence chunk")
    return Citation(
        document_id=document.document_id, document_title=document.title,
        issuer=document.issuer, period=document.period, page_number=chunk.page_number,
        section=chunk.section, chunk_id=chunk.chunk_id, source_url=document.source_url,
        file_hash=document.file_sha256, quoted_span=quote,
    )


def validate_citation_chunk_ids(
    chunk_ids: Iterable[str], allowed_chunks: Mapping[str, FinancialChunk],
) -> tuple[FinancialChunk, ...]:
    identifiers = tuple(chunk_ids)
    if not identifiers:
        raise CitationError("At least one citation is required for a supported answer")
    if len(set(identifiers)) != len(identifiers):
        raise CitationError("Duplicate citation chunk identifiers are not allowed")
    unknown = [identifier for identifier in identifiers if identifier not in allowed_chunks]
    if unknown:
        raise CitationError("Answer cited evidence that was not retrieved")
    return tuple(allowed_chunks[identifier] for identifier in identifiers)
