from __future__ import annotations

from pathlib import Path
from typing import Any, Mapping, Sequence

from .answer_generation import abstain, generate_grounded_answer
from .contracts import DocumentMetadata, FinancialChunk, RankedChunk
from .embeddings import EmbeddingProvider
from .pipeline import ingest_document
from .retrieval import hybrid_retrieve


class FinancialRagService:
    """Local in-memory RAG runtime for approved synthetic validation documents.

    Document source artifacts are content-addressed on disk by ``ingest_document``.
    The active vector index is intentionally in memory until PostgreSQL persistence
    and migration execution receive separate approval.
    """

    def __init__(
        self, project_root: str | Path, embedding_provider: EmbeddingProvider,
        chat_provider: Any, *, source_id: str = "synthetic-demo", top_k: int = 8,
        chunk_size: int = 1600, overlap: int = 160,
    ) -> None:
        if top_k < 1:
            raise ValueError("top_k must be positive")
        self.project_root = Path(project_root).resolve()
        self.embedding_provider = embedding_provider
        self.chat_provider = chat_provider
        self.source_id = source_id
        self.top_k = top_k
        self.chunk_size = chunk_size
        self.overlap = overlap
        self._documents: dict[str, DocumentMetadata] = {}
        self._chunks: list[FinancialChunk] = []
        self._embeddings: dict[str, list[float]] = {}

    @property
    def document_count(self) -> int:
        return len(self._documents)

    @property
    def chunk_count(self) -> int:
        return len(self._chunks)

    def index_document(
        self, input_path: str | Path, *, title: str | None = None,
        metadata: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        result = ingest_document(
            input_path, self.project_root, self.source_id, title=title, metadata=metadata,
            chunk_size=self.chunk_size, overlap=self.overlap,
        )
        chunks = tuple(result["chunks"])
        vectors = self.embedding_provider.embed_documents([chunk.content for chunk in chunks])
        if len(vectors) != len(chunks):
            raise ValueError("embedding count does not match the document chunk count")
        dimensions = {len(vector) for vector in vectors}
        if len(dimensions) != 1 or not dimensions or next(iter(dimensions)) < 1:
            raise ValueError("document embeddings must have one consistent positive dimension")
        # Commit to the in-memory index only after every chunk has a valid embedding.
        new_vectors = {chunk.chunk_id: [float(value) for value in vector]
                       for chunk, vector in zip(chunks, vectors)}
        document: DocumentMetadata = result["document"]
        replaced_chunk_ids = {chunk.chunk_id for chunk in self._chunks
                              if chunk.document_id == document.document_id}
        self._chunks = [chunk for chunk in self._chunks
                        if chunk.document_id != document.document_id]
        for chunk_id in replaced_chunk_ids:
            self._embeddings.pop(chunk_id, None)
        self._documents[document.document_id] = document
        self._chunks.extend(chunks)
        self._embeddings.update(new_vectors)
        return {
            "status": "indexed", "document_id": document.document_id,
            "chunk_count": len(chunks), "embedding_dimensions": next(iter(dimensions)),
            "is_synthetic": document.is_synthetic,
        }

    def retrieve(
        self, query: str, *, metadata_filters: Mapping[str, object] | None = None,
    ) -> list[RankedChunk]:
        if not query.strip():
            raise ValueError("query is required")
        if not self._chunks:
            return []
        query_vector = self.embedding_provider.embed_query(query)
        return hybrid_retrieve(
            self._chunks, query, query_vector, self._embeddings,
            top_k=self.top_k, metadata_filters=metadata_filters,
        )

    def ask(
        self, query: str, *, metadata_filters: Mapping[str, object] | None = None,
        calculations: Sequence[Mapping[str, Any]] = (),
    ):
        evidence = self.retrieve(query, metadata_filters=metadata_filters)
        if not evidence:
            return abstain("No indexed supporting evidence is available.")
        return generate_grounded_answer(
            query, evidence, self._documents, self.chat_provider, calculations=calculations,
        )
