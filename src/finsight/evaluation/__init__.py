"""Local, deterministic evaluation and versioned quality gates for FinSight AI."""

from .contracts import (
    CaseEvaluation, EvaluationCase, EvaluationDataset, EvaluationObservation,
    EvaluationReport, QualityGateDecision,
)
from .datasets import DatasetRegistryError, EvaluationDatasetRegistry, dataset_sha256
from .runner import EvaluationRunner, evaluate_case
from .quality_gates import DEFAULT_POLICY, evaluate_quality_gates, load_evaluation_policy

__all__ = [
    "CaseEvaluation", "EvaluationCase", "EvaluationDataset", "EvaluationObservation",
    "EvaluationReport", "QualityGateDecision", "DatasetRegistryError",
    "EvaluationDatasetRegistry", "dataset_sha256", "EvaluationRunner",
    "evaluate_case", "DEFAULT_POLICY", "evaluate_quality_gates", "load_evaluation_policy",
]
