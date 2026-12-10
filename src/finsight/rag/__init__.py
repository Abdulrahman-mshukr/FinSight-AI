"""Financial RAG services for FinSight AI.

The package is local-first. Importing it performs no network or database work.
"""

__all__ = [
    "contracts", "security", "parsers", "table_extraction", "chunking",
    "embeddings", "retrieval", "citations", "answer_generation",
    "governance", "pipeline", "evaluation", "db_models", "service",
]

__version__ = "0.1.0"
