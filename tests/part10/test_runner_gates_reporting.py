import json

from finsight.evaluation.contracts import EvaluationObservation, EvaluationReport
from finsight.evaluation.runner import EvaluationRunner
from finsight.evaluation.quality_gates import DEFAULT_POLICY, evaluate_quality_gates
from finsight.evaluation.reporting import render_markdown, report_to_dict, write_report


def test_runner_completes_synthetic_dataset(synthetic_dataset):
    def adapter(case):
        if case.task_category == "financial":
            return EvaluationObservation(
                actual_numeric_results={"net_income": "12.50"}, actual_units={"net_income": "SAR"},
                actual_periods={"net_income": "FY2025"},
            )
        if case.task_category == "retrieval":
            return EvaluationObservation(retrieved_chunk_ids=["chunk-a", "chunk-b"], cited_chunk_ids=["chunk-a"])
        return EvaluationObservation(actual_agents=["financial_analysis"], actual_tools=["analyze_financials"])
    report = EvaluationRunner().run(synthetic_dataset, adapter)
    assert report.case_count == 3
    assert report.passed_cases == 3
    assert report.failed_cases == 0


def test_runner_captures_adapter_exception_without_exception_text(synthetic_dataset):
    report = EvaluationRunner().run(synthetic_dataset, lambda case: (_ for _ in ()).throw(RuntimeError("contains-secret")))
    assert report.failed_cases == 3
    assert all("RuntimeError" in outcome.findings[0] for outcome in report.outcomes)
    assert "contains-secret" not in str(report.model_dump())


def test_default_gate_requires_baseline(synthetic_dataset):
    def adapter(case):
        if case.task_category == "financial":
            return EvaluationObservation(actual_numeric_results={"net_income": "12.50"},
                actual_units={"net_income": "SAR"}, actual_periods={"net_income": "FY2025"})
        if case.task_category == "retrieval":
            return EvaluationObservation(retrieved_chunk_ids=["chunk-a"], cited_chunk_ids=["chunk-a"])
        return EvaluationObservation(actual_agents=["financial_analysis"], actual_tools=["analyze_financials"])
    report = EvaluationRunner().run(synthetic_dataset, adapter)
    decision = evaluate_quality_gates(report)
    assert report.failed_cases == 0
    assert decision.status == "BASELINE_REQUIRED"


def test_hard_safety_violation_blocks_even_with_baseline(synthetic_dataset):
    report = EvaluationRunner().run(synthetic_dataset, lambda case: EvaluationObservation(unauthorized_tool_successes=1))
    decision = evaluate_quality_gates(report, baseline=report)
    assert decision.status == "BLOCK"


def test_explicit_minimum_threshold_can_pass(synthetic_dataset):
    from finsight.evaluation.contracts import EvaluationCase, EvaluationDataset
    one_runtime_case = EvaluationDataset(dataset_id="runtime", version="1", description="runtime-only",
        cases=[EvaluationCase(case_id="r", task_category="runtime", dataset_version="1")])
    report = EvaluationRunner().run(one_runtime_case, lambda case: EvaluationObservation())
    policy = {"policy_version": "test", "hard_zero_metrics": [], "minimum_metrics": {"runtime.duration_ms": 0.0},
              "maximum_metrics": {}, "baseline_required_metrics": [], "regression_tolerances": {}}
    assert evaluate_quality_gates(report, policy=policy).status == "PASS"


def test_explicit_minimum_threshold_can_block(synthetic_dataset):
    report = EvaluationRunner().run(synthetic_dataset, lambda case: EvaluationObservation())
    policy = {"policy_version": "test", "hard_zero_metrics": [], "minimum_metrics": {"runtime.duration_ms": 999999.0},
              "maximum_metrics": {}, "baseline_required_metrics": [], "regression_tolerances": {}}
    assert evaluate_quality_gates(report, policy=policy).status == "BLOCK"


def test_explicit_maximum_threshold_can_block(synthetic_dataset):
    report = EvaluationRunner().run(synthetic_dataset, lambda case: EvaluationObservation())
    policy = {"policy_version": "test", "hard_zero_metrics": [], "minimum_metrics": {}, "maximum_metrics": {"runtime.duration_ms": -1.0},
              "baseline_required_metrics": [], "regression_tolerances": {}}
    assert evaluate_quality_gates(report, policy=policy).status == "BLOCK"


def test_gate_can_compare_to_baseline_with_approved_tolerance(synthetic_dataset):
    baseline = EvaluationReport(report_id="base", dataset_id="d", dataset_version="1", dataset_sha256="0"*64,
        started_at="x", finished_at="x", case_count=1, passed_cases=1, failed_cases=0,
        metrics={"quality": 0.9}, outcomes=[{"case_id":"x", "task_category":"runtime", "passed":True}])
    current = baseline.model_copy(update={"report_id":"current", "metrics":{"quality":0.85}})
    policy = {"policy_version":"v1", "hard_zero_metrics":[], "minimum_metrics":{}, "maximum_metrics":{},
              "baseline_required_metrics":["quality"], "regression_tolerances":{"quality":0.1}}
    assert evaluate_quality_gates(current, policy=policy, baseline=baseline).status == "PASS"


def test_gate_blocks_regression_beyond_tolerance(synthetic_dataset):
    baseline = EvaluationReport(report_id="base", dataset_id="d", dataset_version="1", dataset_sha256="0"*64,
        started_at="x", finished_at="x", case_count=1, passed_cases=1, failed_cases=0,
        metrics={"quality": 0.9}, outcomes=[{"case_id":"x", "task_category":"runtime", "passed":True}])
    current = baseline.model_copy(update={"report_id":"current", "metrics":{"quality":0.5}})
    policy = {"policy_version":"v1", "hard_zero_metrics":[], "minimum_metrics":{}, "maximum_metrics":{},
              "baseline_required_metrics":["quality"], "regression_tolerances":{"quality":0.1}}
    assert evaluate_quality_gates(current, policy=policy, baseline=baseline).status == "BLOCK"


def test_report_renderer_has_metrics_and_gate(synthetic_dataset):
    report = EvaluationRunner().run(synthetic_dataset, lambda case: EvaluationObservation())
    decision = evaluate_quality_gates(report)
    text = render_markdown(report, decision)
    assert "Quality gate" in text
    assert "BASELINE_REQUIRED" in text


def test_report_json_does_not_include_raw_prompt_or_answer(synthetic_dataset):
    report = EvaluationRunner().run(synthetic_dataset, lambda case: EvaluationObservation())
    rendered = json.dumps(report_to_dict(report), ensure_ascii=False)
    assert "raw_prompt" not in rendered
    assert "raw_response" not in rendered


def test_write_report_creates_json_and_markdown(tmp_path, synthetic_dataset):
    report = EvaluationRunner().run(synthetic_dataset, lambda case: EvaluationObservation())
    json_path, markdown_path = write_report(report, tmp_path)
    assert json_path.is_file() and markdown_path.is_file()
    assert json.loads(json_path.read_text(encoding="utf-8"))["dataset_id"] == synthetic_dataset.dataset_id


def test_non_callable_adapter_rejected(synthetic_dataset):
    import pytest
    from finsight.evaluation.runner import EvaluationRunnerError
    with pytest.raises(EvaluationRunnerError):
        EvaluationRunner().run(synthetic_dataset, None)


def test_gate_blocks_failed_evaluation_cases(synthetic_dataset):
    report = EvaluationRunner().run(synthetic_dataset, lambda case: EvaluationObservation(status="failed"))
    decision = evaluate_quality_gates(report)
    assert decision.status == "BLOCK"
    assert any(item.startswith("EVALUATION_CASES_FAILED") for item in decision.blocked_reasons)


def test_policy_loader_reads_versioned_json_and_rejects_negative_tolerance(tmp_path, synthetic_dataset):
    import json
    import pytest
    from finsight.evaluation.quality_gates import load_evaluation_policy
    from pathlib import Path
    root = Path(__file__).resolve().parents[2]
    policy = load_evaluation_policy(root / "config" / "evaluation" / "evaluation_policy.json")
    assert policy["policy_version"] == "1.0.0"
    bad = dict(policy)
    bad["regression_tolerances"] = {"rag.mrr": -0.1}
    path = tmp_path / "bad-policy.json"
    path.write_text(json.dumps(bad), encoding="utf-8")
    with pytest.raises(ValueError, match="may not be negative"):
        load_evaluation_policy(path)


def test_gate_rejects_baseline_from_different_dataset(synthetic_dataset):
    from finsight.evaluation.contracts import EvaluationCase, EvaluationDataset, EvaluationReport
    one_case = EvaluationDataset(dataset_id="dataset-a", version="1", description="a",
        cases=[EvaluationCase(case_id="r", task_category="runtime", dataset_version="1")])
    report = EvaluationRunner().run(one_case, lambda case: EvaluationObservation())
    baseline = EvaluationReport(report_id="other", dataset_id="dataset-b", dataset_version="1", dataset_sha256="0"*64,
        started_at="x", finished_at="x", case_count=1, passed_cases=1, failed_cases=0,
        metrics=report.metrics, outcomes=report.outcomes)
    decision = evaluate_quality_gates(report, baseline=baseline)
    assert decision.status == "BASELINE_REQUIRED"
    assert "BASELINE_DATASET_MISMATCH" in decision.review_reasons
