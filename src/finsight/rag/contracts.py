from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(frozen=True)
class DocumentMetadata:
    document_id: str
    title: str
    source_id: str
    file_sha256: str
    original_filename: str
    media_type: str
    issuer: str | None = None
    company_id: str | None = None
    ticker: str | None = None
    period: str | None = None
    fiscal_year: int | None = None
    fiscal_period: str | None = None
    currency: str | None = None
    unit: str | None = None
    language: str = "und"
    source_url: str | None = None
    is_synthetic: bool = True

    def __post_init__(self) -> None:
        if not self.document_id or not self.source_id or not self.title.strip():
            raise ValueError("document_id, source_id and title are required")
        if len(self.file_sha256) != 64 or any(c not in "0123456789abcdef" for c in self.file_sha256.lower()):
            raise ValueError("file_sha256 must be a 64-character SHA-256 hex digest")
        for name, value, limit in (("issuer", self.issuer, 300), ("company_id", self.company_id, 100),
                                   ("ticker", self.ticker, 40), ("period", self.period, 40),
                                   ("fiscal_period", self.fiscal_period, 12), ("currency", self.currency, 3),
                                   ("unit", self.unit, 60), ("language", self.language, 12)):
            if value is not None and len(value) > limit:
                raise ValueError(f"{name} exceeds {limit} characters")
        if self.fiscal_year is not None and not 1900 <= self.fiscal_year <= 2200:
            raise ValueError("fiscal_year must be between 1900 and 2200")
        if self.currency is not None and (len(self.currency) != 3 or not self.currency.isalpha() or not self.currency.isupper()):
            raise ValueError("currency must be a three-letter uppercase code")


@dataclass(frozen=True)
class FinancialTable:
    table_id: str
    page_number: int
    title: str
    headers: tuple[str, ...]
    rows: tuple[tuple[str, ...], ...]
    currency: str | None = None
    unit: str | None = None

    def __post_init__(self) -> None:
        if self.page_number < 1:
            raise ValueError("page_number must be positive")
        if not self.table_id or not self.title.strip():
            raise ValueError("table_id and title are required")
        if any(len(row) > 100 for row in self.rows):
            raise ValueError("table row exceeds the 100-cell limit")


@dataclass(frozen=True)
class ParsedPage:
    page_number: int
    text: str
    tables: tuple[FinancialTable, ...] = ()
    section: str | None = None

    def __post_init__(self) -> None:
        if self.page_number < 1:
            raise ValueError("page_number must be positive")
        if not isinstance(self.text, str):
            raise TypeError("page text must be a string")


@dataclass(frozen=True)
class FinancialChunk:
    chunk_id: str
    document_id: str
    chunk_index: int
    chunk_type: str
    content: str
    page_number: int
    section: str | None
    table_title: str | None
    table_headers: tuple[str, ...] = ()
    source_file_hash: str = ""
    issuer: str | None = None
    company_id: str | None = None
    fiscal_year: int | None = None
    fiscal_period: str | None = None
    currency: str | None = None
    unit: str | None = None
    language: str = "und"
    is_synthetic: bool = True
    contains_prompt_injection: bool = False
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.chunk_id or not self.document_id or not self.content.strip():
            raise ValueError("chunk_id, document_id and non-empty content are required")
        if self.chunk_index < 0 or self.page_number < 1:
            raise ValueError("chunk_index must be non-negative and page_number positive")
        if self.chunk_type not in {"text", "table"}:
            raise ValueError("chunk_type must be text or table")


@dataclass(frozen=True)
class RankedChunk:
    chunk: FinancialChunk
    score: float
    lexical_rank: int | None = None
    vector_rank: int | None = None


@dataclass(frozen=True)
class Citation:
    document_id: str
    document_title: str
    issuer: str | None
    period: str | None
    page_number: int
    section: str | None
    chunk_id: str
    source_url: str | None
    file_hash: str
    quoted_span: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class GroundedAnswer:
    status: str
    answer: str
    classification: str
    citations: tuple[Citation, ...] = ()
    abstained: bool = False
    reason: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "answer": self.answer,
            "classification": self.classification,
            "citations": [item.to_dict() for item in self.citations],
            "abstained": self.abstained,
            "reason": self.reason,
        }
