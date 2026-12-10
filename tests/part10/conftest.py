from __future__ import annotations

import pytest

from finsight.evaluation.contracts import EvaluationCase, EvaluationDataset, EvaluationObservation


@pytest.fixture
def synthetic_dataset():
    cases = [
        EvaluationCase(
            case_id="FIN-T01", task_category="financial", dataset_version="test-1",
            expected_numeric_results={"net_income": "12.50"}, expected_units={"net_income": "SAR"},
            expected_periods={"net_income": "FY2025"}, absolute_tolerance="0.00",
        ),
        EvaluationCase(
            case_id="RAG-T01", task_category="retrieval", dataset_version="test-1",
            expected_chunk_ids=["chunk-a", "chunk-b"], expected_citation_ids=["chunk-a"],
        ),
        EvaluationCase(
            case_id="AG-T01", task_category="agent_workflow", dataset_version="test-1",
            expected_agents=["financial_analysis"], expected_tools=["analyze_financials"],
        ),
    ]
    return EvaluationDataset(
        dataset_id="unit-fixture", version="test-1", description="Synthetic unit fixture", cases=cases
    )


@pytest.fixture
def completed_financial_observation():
    return EvaluationObservation(
        actual_numeric_results={"net_income": "12.50"},
        actual_units={"net_income": "SAR"}, actual_periods={"net_income": "FY2025"},
        duration_ms=5.0,
    )
