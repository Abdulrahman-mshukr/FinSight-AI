from __future__ import annotations

from .contracts import ResearchRequest, ResearchScopePolicy
from .exceptions import ResearchScopeError


class ResearchRequestManager:
    """Validates request shape and applies an explicit company/source allowlist."""

    @staticmethod
    def validate(
        request: ResearchRequest | dict,
        policy: ResearchScopePolicy,
    ) -> ResearchRequest:
        validated = request if isinstance(request, ResearchRequest) else ResearchRequest.model_validate(request)
        requested_company_ids = set(validated.comparison_company_ids)
        if validated.company_id:
            requested_company_ids.add(validated.company_id)
        unapproved = requested_company_ids - set(policy.approved_company_ids)
        if unapproved:
            raise ResearchScopeError("one or more requested companies are not present in the explicitly approved company allowlist")
        return validated

    @staticmethod
    def assert_source_approved(source_id: str, policy: ResearchScopePolicy, *, is_synthetic: bool) -> None:
        if source_id not in set(policy.approved_source_ids):
            raise ResearchScopeError("source_id is not present in the explicitly approved source allowlist")
        if is_synthetic and not policy.allow_synthetic_test_data:
            raise ResearchScopeError("synthetic evidence is restricted to an explicitly enabled test scope")
