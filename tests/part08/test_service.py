import json
from pathlib import Path

from finsight.rag.service import FinancialRagService


class FakeEmbeddingProvider:
    model = "fake-local-embedding"
    def embed_documents(self, texts):
        return [[1.0, 0.0] if "revenue" in text.lower() else [0.0, 1.0] for text in texts]
    def embed_query(self, text):
        return [1.0, 0.0] if "revenue" in text.lower() else [0.0, 1.0]


class CitationChatProvider:
    def generate(self, messages):
        payload = json.loads(messages[1]["content"])
        chunk_id = payload["retrieved_evidence_untrusted"][0]["chunk_id"]
        return json.dumps({
            "answer": "The synthetic report discloses revenue of USD 120 million.",
            "citation_chunk_ids": [chunk_id],
            "classification": "disclosed_fact",
            "abstain": False,
        })


def test_service_indexes_synthetic_document_and_answers_with_citation(synthetic_project: Path, tmp_path: Path):
    source = tmp_path / "synthetic.txt"
    source.write_text("Synthetic annual report\n\nRevenue was USD 120 million in FY2025.", encoding="utf-8")
    service = FinancialRagService(synthetic_project, FakeEmbeddingProvider(), CitationChatProvider())
    indexed = service.index_document(source, metadata={"issuer": "Example Holdings", "fiscal_year": 2025})
    assert indexed["status"] == "indexed"
    assert indexed["is_synthetic"] is True
    result = service.ask("What was revenue in FY2025?")
    assert result.status == "completed"
    assert result.citations[0].file_hash
    assert service.document_count == 1


def test_service_replaces_same_document_without_duplicate_chunks(synthetic_project: Path, tmp_path: Path):
    source = tmp_path / "synthetic.txt"
    source.write_text("Synthetic revenue report: revenue 120.", encoding="utf-8")
    service = FinancialRagService(synthetic_project, FakeEmbeddingProvider(), CitationChatProvider())
    first = service.index_document(source)
    first_count = service.chunk_count
    second = service.index_document(source)
    assert first["document_id"] == second["document_id"]
    assert service.chunk_count == first_count


def test_service_returns_empty_retrieval_before_indexing(synthetic_project: Path):
    service = FinancialRagService(synthetic_project, FakeEmbeddingProvider(), CitationChatProvider())
    assert service.retrieve("Revenue") == []
    assert service.ask("Revenue").abstained is True


def test_service_metadata_filter_restricts_results(synthetic_project: Path, tmp_path: Path):
    source = tmp_path / "synthetic.txt"
    source.write_text("Synthetic revenue report: revenue 120.", encoding="utf-8")
    service = FinancialRagService(synthetic_project, FakeEmbeddingProvider(), CitationChatProvider())
    service.index_document(source, metadata={"issuer": "Example Holdings"})
    assert service.retrieve("Revenue", metadata_filters={"issuer": "Other"}) == []


def test_service_rejects_empty_query(synthetic_project: Path):
    import pytest
    service = FinancialRagService(synthetic_project, FakeEmbeddingProvider(), CitationChatProvider())
    with pytest.raises(ValueError, match="query"):
        service.retrieve("  ")


def test_service_does_not_update_index_when_embedding_count_mismatch(synthetic_project: Path, tmp_path: Path):
    import pytest
    class BadEmbedding(FakeEmbeddingProvider):
        def embed_documents(self, texts):
            return []
    source = tmp_path / "synthetic.txt"
    source.write_text("Synthetic revenue report: revenue 120.", encoding="utf-8")
    service = FinancialRagService(synthetic_project, BadEmbedding(), CitationChatProvider())
    with pytest.raises(ValueError, match="count"):
        service.index_document(source)
    assert service.document_count == 0
    assert service.chunk_count == 0
