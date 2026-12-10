from __future__ import annotations

import hashlib
import json
import os
import uuid
from dataclasses import asdict
from pathlib import Path
from typing import Any, Mapping

from .chunking import CHUNKING_VERSION, chunk_document
from .contracts import DocumentMetadata
from .governance import authorize_document_ingestion
from .parsers import parse_document
from .security import validate_document_file


class DocumentIngestionError(RuntimeError):
    """A document could not be ingested or archived safely."""


def _write_exclusive(path: Path, data: bytes, created_paths: list[Path] | None = None) -> bool:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        existing_hash = hashlib.sha256(path.read_bytes()).hexdigest()
        incoming_hash = hashlib.sha256(data).hexdigest()
        if existing_hash == incoming_hash:
            return False
        raise DocumentIngestionError(f"Existing document artifact differs; refusing to overwrite: {path}")
    try:
        with path.open("xb") as stream:
            if created_paths is not None:
                created_paths.append(path)
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        return True
    except FileExistsError:
        existing_hash = hashlib.sha256(path.read_bytes()).hexdigest()
        if existing_hash == hashlib.sha256(data).hexdigest():
            return False
        raise DocumentIngestionError(f"Concurrent artifact collision; refusing to overwrite: {path}")


def ingest_document(
    input_path: str | Path, project_root: str | Path, source_id: str, *,
    title: str | None = None, metadata: Mapping[str, Any] | None = None,
    max_bytes: int = 20 * 1024 * 1024, max_pages: int = 500,
    chunk_size: int = 1600, overlap: int = 160,
) -> dict[str, Any]:
    """Ingest an approved document to immutable local artifacts; never connects to PostgreSQL."""
    root = Path(project_root).resolve()
    card, is_synthetic = authorize_document_ingestion(root, source_id)
    info = validate_document_file(input_path, max_bytes=max_bytes)
    parsed_pages = parse_document(info.path, max_bytes=max_bytes, max_pages=max_pages)
    if not parsed_pages or not any(page.text.strip() or page.tables for page in parsed_pages):
        raise DocumentIngestionError("The document produced no extractable text or tables")
    supplied = dict(metadata or {})
    document_id = str(uuid.uuid5(uuid.NAMESPACE_URL, f"finsight-document:{source_id}:{info.sha256}"))
    document = DocumentMetadata(
        document_id=document_id, title=(title or info.path.stem).strip(), source_id=source_id,
        file_sha256=info.sha256, original_filename=info.path.name, media_type=info.media_type,
        issuer=supplied.get("issuer"), company_id=supplied.get("company_id"),
        ticker=supplied.get("ticker"), period=supplied.get("period"),
        fiscal_year=supplied.get("fiscal_year"), fiscal_period=supplied.get("fiscal_period"),
        currency=supplied.get("currency"), unit=supplied.get("unit"),
        language=str(supplied.get("language", "und")), source_url=supplied.get("source_url"),
        is_synthetic=is_synthetic,
    )
    chunks = chunk_document(document, parsed_pages, chunk_size=chunk_size, overlap=overlap)
    if not chunks:
        raise DocumentIngestionError("Document did not produce any searchable chunks")

    raw_relative = Path("data") / "documents" / "raw" / source_id / f"{info.sha256}{info.extension}"
    processed_relative = Path("data") / "documents" / "processed" / source_id / f"{info.sha256}.json"
    manifest_relative = Path("data") / "documents" / "manifests" / source_id / f"{info.sha256}.json"
    raw_path = (root / raw_relative).resolve()
    processed_path = (root / processed_relative).resolve()
    manifest_path = (root / manifest_relative).resolve()
    for target in (raw_path, processed_path, manifest_path):
        try:
            target.relative_to(root)
        except ValueError as exc:
            raise DocumentIngestionError("Document artifact path escapes the project root") from exc

    page_payload = [{
        "page_number": page.page_number, "text": page.text, "section": page.section,
        "tables": [{"table_id": table.table_id, "title": table.title, "headers": list(table.headers),
                    "rows": [list(row) for row in table.rows], "currency": table.currency, "unit": table.unit}
                   for table in page.tables],
    } for page in parsed_pages]
    chunk_payload = [{
        **asdict(chunk), "table_headers": list(chunk.table_headers),
    } for chunk in chunks]
    processed_bytes = (json.dumps({
        "schema_version": 1, "chunking_version": CHUNKING_VERSION,
        "document": asdict(document), "metadata_origin": "synthetic_test_fixture" if is_synthetic else "user_supplied_unverified",
        "pages": page_payload, "chunks": chunk_payload,
    }, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")
    raw_bytes = info.path.read_bytes()
    if len(raw_bytes) != info.size_bytes or hashlib.sha256(raw_bytes).hexdigest() != info.sha256:
        raise DocumentIngestionError("Input document changed after initial validation; no artifacts were written")
    manifest = {
        "schema_version": 1, "status": "completed", "document_id": document_id,
        "source_id": source_id, "source_type": card.source_type,
        "rights_status": card.rights_status, "allowed_use": card.allowed_use,
        "attribution": card.attribution, "license_or_terms": card.license_or_terms,
        "approval_reference": card.approval_reference,
        "is_synthetic": is_synthetic, "file_sha256": info.sha256,
        "size_bytes": info.size_bytes, "media_type": info.media_type,
        "original_filename": info.path.name, "page_count": len(parsed_pages),
        "chunk_count": len(chunks), "chunking_version": CHUNKING_VERSION,
        "artifact_paths": {"raw": raw_relative.as_posix(), "processed": processed_relative.as_posix()},
        "artifact_sha256": {
            raw_relative.as_posix(): hashlib.sha256(raw_bytes).hexdigest(),
            processed_relative.as_posix(): hashlib.sha256(processed_bytes).hexdigest(),
        },
    }
    manifest_bytes = (json.dumps(manifest, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")
    created_paths: list[Path] = []
    try:
        _write_exclusive(raw_path, raw_bytes, created_paths)
        _write_exclusive(processed_path, processed_bytes, created_paths)
        _write_exclusive(manifest_path, manifest_bytes, created_paths)
    except Exception:
        for created_path in reversed(created_paths):
            try:
                created_path.unlink(missing_ok=True)
            except OSError:
                pass
        raise
    return {
        "status": "completed", "document": document, "pages": parsed_pages,
        "chunks": chunks, "manifest": manifest,
        "paths": {"raw": raw_path, "processed": processed_path, "manifest": manifest_path},
    }
