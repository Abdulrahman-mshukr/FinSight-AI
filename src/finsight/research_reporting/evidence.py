from __future__ import annotations

import math
from collections.abc import Mapping
from typing import Any

from finsight.rag.citations import build_citation

from .contracts import EvidenceBundle, EvidenceReference, ResearchScopePolicy
from .exceptions import EvidenceGovernanceError, EvidenceInferencePermissionError, EvidenceInterfaceError
from .request_manager import ResearchRequestManager


class EvidenceBuilder:
    """Adapts the existing Part 08 FinancialRagService without invoking generation.

    Part 08 exposes ``retrieve`` and stores the matching DocumentMetadata catalogue in
    ``_documents``. The private catalogue access is isolated here as a compatibility
    bridge because the approved Part 08 contract has no public document lookup method.
    """

    def build(
        self,
        query: str,
        rag_service: Any,
        policy: ResearchScopePolicy,
        *,
        metadata_filters: Mapping[str, object] | None = None,
        allow_embedding_inference: bool = False,
    ) -> EvidenceBundle:
        if not isinstance(query, str) or not query.strip():
            raise ValueError("query is required")
        retrieve = getattr(rag_service, "retrieve", None)
        documents = getattr(rag_service, "_documents", None)
        if not callable(retrieve) or not isinstance(documents, Mapping):
            raise EvidenceInterfaceError("rag_service must expose retrieve() and the Part 08 document catalogue")
        if allow_embedding_inference is not True:
            raise EvidenceInferencePermissionError(
                "Part 08 retrieve() invokes the configured query embedding provider; pass allow_embedding_inference=True only after separate explicit authorisation"
            )

        ranked = retrieve(query, metadata_filters=metadata_filters)
        if ranked is None:
            raise EvidenceInterfaceError("Part 08 retrieve() returned None instead of a ranked evidence sequence")

        evidence: list[EvidenceReference] = []
        excluded_injection_ids: list[str] = []
        for item in list(ranked)[: policy.max_evidence_items]:
            chunk = getattr(item, "chunk", None)
            if chunk is None:
                raise EvidenceInterfaceError("retrieved item does not expose a FinancialChunk as .chunk")
            if bool(getattr(chunk, "contains_prompt_injection", False)):
                excluded_injection_ids.append(str(getattr(chunk, "chunk_id", "unknown")))
                continue
            document = documents.get(getattr(chunk, "document_id", None))
            if document is None:
                raise EvidenceInterfaceError("a retrieved chunk has no matching Part 08 document record")

            source_id = str(getattr(document, "source_id", "") or "")
            is_synthetic = bool(getattr(document, "is_synthetic", getattr(chunk, "is_synthetic", True)))
            try:
                ResearchRequestManager.assert_source_approved(source_id, policy, is_synthetic=is_synthetic)
            except Exception as exc:
                raise EvidenceGovernanceError(str(exc)) from exc

            try:
                citation = build_citation(chunk, document)
            except Exception as exc:
                raise EvidenceInterfaceError("Part 08 citation construction failed") from exc
            score = float(getattr(item, "score", 0.0))
            if not math.isfinite(score) or score < 0:
                raise EvidenceInterfaceError("retrieval score must be finite and non-negative")
            evidence.append(EvidenceReference(
                evidence_id=citation.chunk_id,
                source_id=source_id,
                company_id=(getattr(chunk, "company_id", None) or getattr(document, "company_id", None)),
                document_id=citation.document_id,
                document_title=citation.document_title,
                file_sha256=citation.file_hash,
                page_number=citation.page_number,
                section=citation.section,
                issuer=citation.issuer,
                period=citation.period,
                currency=getattr(chunk, "currency", None),
                unit=getattr(chunk, "unit", None),
                quoted_span=citation.quoted_span,
                retrieval_score=score,
                is_synthetic=is_synthetic,
            ))

        warnings = []
        if excluded_injection_ids:
            warnings.append("PROMPT_INJECTION_EVIDENCE_EXCLUDED")
        if not evidence:
            warnings.append("NO_APPROVED_SUPPORTING_EVIDENCE")
        return EvidenceBundle(
            query=query.strip(), evidence=evidence,
            excluded_injection_ids=excluded_injection_ids, warnings=warnings,
        )
