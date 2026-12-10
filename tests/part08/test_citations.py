import pytest

from finsight.rag.citations import CitationError, build_citation, validate_citation_chunk_ids


def test_citation_contains_document_page_and_hash(sample_document, sample_chunks):
    citation = build_citation(sample_chunks[0], sample_document)
    assert citation.document_id == sample_document.document_id
    assert citation.page_number == 2
    assert citation.file_hash == sample_document.file_sha256
    assert citation.chunk_id == "chunk-1"


def test_citation_rejects_cross_document_chunk(sample_document, sample_chunks):
    from dataclasses import replace
    with pytest.raises(CitationError, match="do not match"):
        build_citation(replace(sample_chunks[0], document_id="other"), sample_document)


def test_validate_citations_rejects_unknown_ids(sample_chunks):
    with pytest.raises(CitationError, match="not retrieved"):
        validate_citation_chunk_ids(["forged"], {item.chunk_id: item for item in sample_chunks})


def test_validate_citations_rejects_duplicate_ids(sample_chunks):
    with pytest.raises(CitationError, match="Duplicate"):
        validate_citation_chunk_ids(["chunk-1", "chunk-1"], {item.chunk_id: item for item in sample_chunks})
