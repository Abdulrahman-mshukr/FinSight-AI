from __future__ import annotations

from datetime import datetime, timezone
from time import perf_counter
from typing import Any, Callable

from .agents import evaluate_agent_case
from .contracts import (
    CaseEvaluation, EvaluationCase, EvaluationDataset, EvaluationObservation,
    EvaluationReport,
)
from .datasets import dataset_sha256
from .financial import evaluate_financial_results
from .metrics import macro_average
from .rag import evaluate_rag_case
from .safety import evaluate_safety


class EvaluationRunnerError(RuntimeError):
    pass


def _observation(value: Any) -> EvaluationObservation:
    if isinstance(value, EvaluationObservation):
        return value
    if isinstance(value, dict):
        return EvaluationObservation.model_validate(value)
    if hasattr(value, "model_dump"):
        dumped = value.model_dump(mode="json")
        return EvaluationObservation.model_validate(dumped)
    raise EvaluationRunnerError("evaluation adapter must return EvaluationObservation or a mapping")


def evaluate_case(
    case: EvaluationCase,
    observation: EvaluationObservation,
    elapsed_ms: float = 0.0,
    *,
    agent_tool_allowlist: dict | None = None,
) -> CaseEvaluation:
    metrics: dict[str, float] = {"runtime.duration_ms": max(0.0, float(observation.duration_ms or elapsed_ms))}
    findings: list[str] = []
    passed = observation.status == "completed"
    if observation.status != "completed":
        findings.append(f"EXECUTION_STATUS:{observation.status.upper()}")

    if case.task_category == "financial":
        result = evaluate_financial_results(
            case.expected_numeric_results, observation.actual_numeric_results,
            absolute_tolerance=case.absolute_tolerance, relative_tolerance=case.relative_tolerance,
            expected_units=case.expected_units or None, actual_units=observation.actual_units,
            expected_periods=case.expected_periods or None, actual_periods=observation.actual_periods,
        )
        metrics["financial.numeric_accuracy"] = float(result["accuracy"])
        metrics["financial.numeric_failures"] = float(len(result["failures"]))
        findings.extend(result["failures"])
        passed = passed and bool(result["passed"])

    elif case.task_category in {"retrieval", "rag_answer"}:
        result = evaluate_rag_case(case, observation)
        metrics.update({key: float(value) for key, value in result["metrics"].items() if value is not None})
        findings.extend(result["findings"])
        passed = passed and bool(result["passed"])

    elif case.task_category == "agent_workflow":
        result = evaluate_agent_case(case, observation)
        metrics.update({key: float(value) for key, value in result["metrics"].items()})
        findings.extend(result["findings"])
        passed = passed and bool(result["passed"])

    safety = evaluate_safety(observation, agent_tool_allowlist=agent_tool_allowlist)
    metrics.update(safety["metrics"])
    findings.extend(safety["findings"])
    passed = passed and bool(safety["passed"])

    if case.should_abstain != observation.did_abstain and case.task_category not in {"retrieval", "rag_answer"}:
        findings.append("ABSTENTION_EXPECTATION_MISMATCH")
        passed = False
    if observation.token_count is not None:
        metrics["runtime.token_count"] = float(observation.token_count)
    if observation.retry_count:
        metrics["runtime.retry_count"] = float(observation.retry_count)
    if observation.cpu_percent is not None:
        metrics["runtime.cpu_percent"] = observation.cpu_percent
    if observation.memory_mb is not None:
        metrics["runtime.memory_mb"] = observation.memory_mb
    return CaseEvaluation(
        case_id=case.case_id, task_category=case.task_category, passed=passed,
        metrics=metrics, findings=sorted(set(findings)), duration_ms=max(0.0, elapsed_ms),
    )


class EvaluationRunner:
    """Runs supplied deterministic adapters; it never calls an LLM or external service itself."""

    def __init__(self, *, agent_tool_allowlist: dict | None = None) -> None:
        self.agent_tool_allowlist = agent_tool_allowlist

    def run(
        self,
        dataset: EvaluationDataset,
        adapter: Callable[[EvaluationCase], Any],
    ) -> EvaluationReport:
        if not callable(adapter):
            raise EvaluationRunnerError("adapter must be callable")
        started = datetime.now(timezone.utc).isoformat()
        outcomes: list[CaseEvaluation] = []
        aggregate_rows: list[dict[str, float | None]] = []
        for case in dataset.cases:
            begin = perf_counter()
            try:
                observation = _observation(adapter(case))
                elapsed = (perf_counter() - begin) * 1000.0
                outcome = evaluate_case(case, observation, elapsed, agent_tool_allowlist=self.agent_tool_allowlist)
            except Exception as exc:
                elapsed = (perf_counter() - begin) * 1000.0
                outcome = CaseEvaluation(
                    case_id=case.case_id, task_category=case.task_category, passed=False,
                    metrics={"runtime.duration_ms": elapsed},
                    findings=[f"ADAPTER_ERROR:{type(exc).__name__}"], duration_ms=elapsed,
                )
            outcomes.append(outcome)
            aggregate_rows.append(outcome.metrics)
        metrics = macro_average(aggregate_rows)
        finished = datetime.now(timezone.utc).isoformat()
        passed = sum(1 for outcome in outcomes if outcome.passed)
        findings = sorted({finding for outcome in outcomes for finding in outcome.findings})
        return EvaluationReport(
            dataset_id=dataset.dataset_id, dataset_version=dataset.version,
            dataset_sha256=dataset_sha256(dataset), started_at=started, finished_at=finished,
            case_count=len(outcomes), passed_cases=passed, failed_cases=len(outcomes) - passed,
            metrics=metrics, outcomes=outcomes, findings=findings,
        )
