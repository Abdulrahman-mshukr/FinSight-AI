import pytest
from finsight.llmops.experiments import ExperimentTracker, ExperimentTrackerError
from finsight.llmops.contracts import ExperimentRecord


def test_log_and_list_experiment(temp_root):
    tracker = ExperimentTracker(temp_root)
    record = ExperimentRecord(experiment_name="smoke", metrics={"accuracy": 1.0})
    digest = tracker.log(record)
    assert len(digest) == 64 and tracker.list_runs()[0]["experiment_name"] == "smoke"


def test_run_id_cannot_be_logged_twice(temp_root):
    tracker = ExperimentTracker(temp_root)
    record = ExperimentRecord(run_id="fixed", experiment_name="smoke")
    tracker.log(record)
    with pytest.raises(ExperimentTrackerError):
        tracker.log(record)


def test_sensitive_metadata_redacted(temp_root):
    tracker = ExperimentTracker(temp_root)
    record = ExperimentRecord(experiment_name="smoke", parameters={"temperature": 0, "api_key": "DO_NOT_KEEP", "portfolio_value": 100})
    tracker.log(record)
    stored = tracker.list_runs()[0]
    assert stored["parameters"]["api_key"] == "[REDACTED]"
    assert stored["parameters"]["portfolio_value"] == "[REDACTED]"
    assert stored["parameters"]["temperature"] == 0


def test_raw_prompt_field_is_redacted(temp_root):
    tracker = ExperimentTracker(temp_root)
    record = ExperimentRecord(experiment_name="smoke", parameters={"prompt": "private question"})
    tracker.log(record)
    assert tracker.list_runs()[0]["parameters"]["prompt"] == "[REDACTED]"


def test_metrics_are_preserved(temp_root):
    tracker = ExperimentTracker(temp_root)
    tracker.log(ExperimentRecord(experiment_name="smoke", metrics={"latency_ms": 42.0}))
    assert tracker.list_runs()[0]["metrics"]["latency_ms"] == 42.0


def test_ledger_is_jsonl_append_only(temp_root):
    tracker = ExperimentTracker(temp_root)
    tracker.log(ExperimentRecord(experiment_name="one"))
    tracker.log(ExperimentRecord(experiment_name="two"))
    assert len((temp_root / "experiments/runs.jsonl").read_text(encoding="utf-8").splitlines()) == 2


def test_tracker_rejects_path_traversal(temp_root):
    with pytest.raises(Exception):
        ExperimentTracker(temp_root, relative_path="../runs.jsonl")


def test_record_hash_is_deterministic():
    record = ExperimentRecord(run_id="r", experiment_name="same")
    assert ExperimentTracker.record_hash(record) == ExperimentTracker.record_hash(record)
