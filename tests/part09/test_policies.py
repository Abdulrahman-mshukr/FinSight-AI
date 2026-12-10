import pytest
from finsight.agents.exceptions import AgentPolicyError
from finsight.agents.policies import AgentPolicy, ToolPermission, DEFAULT_POLICY


def test_default_policy_denies_external_side_effects():
    assert DEFAULT_POLICY.allow_external_side_effects is False


def test_default_policy_denies_arbitrary_sql():
    assert DEFAULT_POLICY.allow_arbitrary_sql is False


def test_default_policy_denies_shell():
    assert DEFAULT_POLICY.allow_shell is False


def test_default_policy_denies_arbitrary_python():
    assert DEFAULT_POLICY.allow_arbitrary_python is False


def test_default_policy_has_task_limit():
    assert DEFAULT_POLICY.max_tasks_per_run == 6


def test_default_policy_has_bounded_output():
    assert DEFAULT_POLICY.max_tool_output_bytes <= 500000

@pytest.mark.parametrize("permission", [ToolPermission.READ_ONLY, ToolPermission.COMPUTE])
def test_safe_permissions_are_accepted(permission):
    DEFAULT_POLICY.assert_permission(permission)


def test_external_write_permission_is_rejected():
    with pytest.raises(AgentPolicyError):
        DEFAULT_POLICY.assert_permission(ToolPermission.EXTERNAL_WRITE)


def test_policy_cannot_enable_shell():
    with pytest.raises(AgentPolicyError):
        AgentPolicy(allow_shell=True)


def test_policy_cannot_enable_arbitrary_sql():
    with pytest.raises(AgentPolicyError):
        AgentPolicy(allow_arbitrary_sql=True)


def test_policy_requires_positive_timeout():
    with pytest.raises(AgentPolicyError):
        AgentPolicy(default_tool_timeout_seconds=0)


def test_policy_rejects_task_limit_over_six():
    with pytest.raises(AgentPolicyError):
        AgentPolicy(max_tasks_per_run=7)
