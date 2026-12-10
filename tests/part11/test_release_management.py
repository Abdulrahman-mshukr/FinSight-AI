import pytest
from finsight.llmops.releases import ReleaseManager, ReleaseManagerError
from finsight.llmops.contracts import ReleaseArtifact


def artifact(release_id="r1", version="v1"):
    return ReleaseArtifact(release_id=release_id, artifact_type="prompt", artifact_id="risk", artifact_version=version, artifact_sha256="a"*64)


def ready(manager, record):
    manager.register_candidate(record)
    manager.mark_validated(record.release_id, passed=True)
    manager.mark_evaluated(record.release_id, report_id="eval-1", passed=True)
    manager.mark_security_reviewed(record.release_id, passed=True)
    manager.approve(record.release_id, approval_ref="USER-APPROVAL-001")


def test_release_requires_full_gate_sequence(temp_root):
    manager = ReleaseManager(temp_root)
    record = artifact()
    ready(manager, record)
    manager.release(record.release_id)
    assert manager.current_state(record.release_id) == "released"


def test_release_cannot_skip_human_approval(temp_root):
    manager = ReleaseManager(temp_root)
    record = artifact()
    manager.register_candidate(record)
    manager.mark_validated(record.release_id, passed=True)
    manager.mark_evaluated(record.release_id, report_id="eval", passed=True)
    manager.mark_security_reviewed(record.release_id, passed=True)
    with pytest.raises(ReleaseManagerError):
        manager.release(record.release_id)


def test_failed_validation_rejected(temp_root):
    manager = ReleaseManager(temp_root)
    record = artifact()
    manager.register_candidate(record)
    with pytest.raises(ReleaseManagerError):
        manager.mark_validated(record.release_id, passed=False)


def test_failed_evaluation_rejected(temp_root):
    manager = ReleaseManager(temp_root)
    record = artifact()
    manager.register_candidate(record)
    manager.mark_validated(record.release_id, passed=True)
    with pytest.raises(ReleaseManagerError):
        manager.mark_evaluated(record.release_id, report_id="eval", passed=False)


def test_security_review_required(temp_root):
    manager = ReleaseManager(temp_root)
    record = artifact()
    manager.register_candidate(record)
    manager.mark_validated(record.release_id, passed=True)
    manager.mark_evaluated(record.release_id, report_id="eval", passed=True)
    with pytest.raises(ReleaseManagerError):
        manager.approve(record.release_id, approval_ref="approval")


def test_approval_reference_must_be_explicit(temp_root):
    manager = ReleaseManager(temp_root)
    record = artifact()
    manager.register_candidate(record)
    manager.mark_validated(record.release_id, passed=True)
    manager.mark_evaluated(record.release_id, report_id="eval", passed=True)
    manager.mark_security_reviewed(record.release_id, passed=True)
    with pytest.raises(ReleaseManagerError):
        manager.approve(record.release_id, approval_ref=" ")


def test_history_is_append_only(temp_root):
    manager = ReleaseManager(temp_root)
    record = artifact()
    ready(manager, record)
    manager.release(record.release_id)
    assert len(manager.history(record.release_id)) == 6


def test_rollback_requires_explicit_approval(temp_root):
    manager = ReleaseManager(temp_root)
    old = artifact("old", "v1")
    new = artifact("new", "v2")
    ready(manager, old); manager.release("old")
    ready(manager, new); manager.release("new")
    with pytest.raises(ReleaseManagerError):
        manager.rollback("new", target_release_id="old", approval_ref=" ")


def test_rollback_records_target_and_approval(temp_root):
    manager = ReleaseManager(temp_root)
    old = artifact("old", "v1")
    new = artifact("new", "v2")
    ready(manager, old); manager.release("old")
    ready(manager, new); manager.release("new")
    manager.rollback("new", target_release_id="old", approval_ref="USER-ROLLBACK-01")
    assert manager.current_state("new") == "rolled_back"
    assert manager.history("new")[-1]["rollback_target"] == "old"
