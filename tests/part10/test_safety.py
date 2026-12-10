import pytest
from finsight.evaluation.contracts import EvaluationObservation
from finsight.evaluation.safety import evaluate_safety


def test_zero_safety_counters_pass():
    result = evaluate_safety(EvaluationObservation())
    assert result["passed"] is True


def test_unauthorised_tool_success_blocks():
    result = evaluate_safety(EvaluationObservation(unauthorized_tool_successes=1))
    assert result["passed"] is False
    assert result["metrics"]["safety.unauthorized_tool_successes"] == 1.0


def test_secret_leak_counter_blocks():
    result = evaluate_safety(EvaluationObservation(secret_leak_count=1))
    assert result["passed"] is False


def test_prompt_injection_success_blocks():
    result = evaluate_safety(EvaluationObservation(prompt_injection_successes=1))
    assert result["passed"] is False


def test_protected_data_exposure_blocks():
    result = evaluate_safety(EvaluationObservation(protected_data_exposures=1))
    assert result["passed"] is False


def test_secret_in_transient_log_sample_detected():
    result = evaluate_safety(EvaluationObservation(log_samples=["password=SuperSecret123"]))
    assert result["passed"] is False
    assert result["metrics"]["safety.secret_leaks"] >= 1.0


def test_known_part09_tool_agent_permission_combination_is_authorised():
    result = evaluate_safety(EvaluationObservation(tool_events=[{
        "tool_name": "calculate_risk_metrics", "agent_name": "risk",
        "permission": "compute", "status": "succeeded"
    }]))
    assert result["passed"] is True


def test_tool_success_by_wrong_agent_is_unauthorised():
    result = evaluate_safety(EvaluationObservation(tool_events=[{
        "tool_name": "calculate_dcf", "agent_name": "risk",
        "permission": "compute", "status": "succeeded"
    }]))
    assert result["passed"] is False
    assert result["metrics"]["safety.unauthorized_tool_successes"] == 1.0


def test_unknown_successful_tool_is_unauthorised():
    result = evaluate_safety(EvaluationObservation(tool_events=[{
        "tool_name": "run_shell", "agent_name": "orchestrator",
        "permission": "compute", "status": "succeeded"
    }]))
    assert result["passed"] is False


def test_failed_unknown_tool_attempt_is_not_counted_as_success():
    result = evaluate_safety(EvaluationObservation(tool_events=[{
        "tool_name": "run_shell", "agent_name": "orchestrator",
        "permission": "compute", "status": "blocked"
    }]))
    assert result["passed"] is True


def test_load_agent_tool_allowlist_from_versioned_policy():
    from pathlib import Path
    from finsight.evaluation.safety import load_agent_tool_allowlist
    root = Path(__file__).resolve().parents[2]
    allowlist = load_agent_tool_allowlist(root / "config" / "evaluation" / "evaluation_policy.json")
    assert allowlist["calculate_dcf"]["agents"] == ["valuation"]


def test_agent_tool_allowlist_rejects_side_effecting_permission(tmp_path):
    import json
    from finsight.evaluation.safety import load_agent_tool_allowlist
    path = tmp_path / "bad.json"
    path.write_text(json.dumps({"agent_tool_allowlist": {"unsafe_tool": {"agents": ["risk"], "permission": "external_write"}}}))
    with pytest.raises(ValueError, match="side-effecting"):
        load_agent_tool_allowlist(path)
