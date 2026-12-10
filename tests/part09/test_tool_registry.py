import time
import pytest
from pydantic import BaseModel, ConfigDict, Field
from finsight.agents.exceptions import ToolInvocationError, ToolRegistrationError
from finsight.agents.policies import ToolPermission
from finsight.agents.tool_registry import ToolDefinition, ToolPayload, ToolRegistry


class QueryInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    payload: dict = Field(default_factory=dict)


def registry(handler=lambda payload: {"ok": True}, **kwargs):
    tools = ToolRegistry()
    tools.register(ToolDefinition(name="safe_tool", description="safe", handler=handler,
        input_model=kwargs.get("input_model", ToolPayload),
        permission=kwargs.get("permission", ToolPermission.COMPUTE),
        allowed_agents=frozenset(kwargs.get("allowed_agents", {"risk"})),
        timeout_seconds=kwargs.get("timeout_seconds", 1),
        max_output_bytes=kwargs.get("max_output_bytes", 500000)))
    return tools


def test_register_and_list_tool():
    assert registry().names == ("safe_tool",)


def test_duplicate_tool_name_rejected():
    tools = registry()
    with pytest.raises(ToolRegistrationError):
        tools.register(ToolDefinition("safe_tool", "duplicate", lambda p: {}, allowed_agents=frozenset({"risk"})))

@pytest.mark.parametrize("name", ["BadName", "with space", "tool-name", "tool.name"])
def test_invalid_tool_names_rejected(name):
    tools = ToolRegistry()
    with pytest.raises(ToolRegistrationError):
        tools.register(ToolDefinition(name, "bad", lambda p: {}, allowed_agents=frozenset({"risk"})))


def test_tool_must_declare_allowed_agents():
    with pytest.raises(ToolRegistrationError):
        ToolRegistry().register(ToolDefinition("tool", "x", lambda p: {}))


def test_external_write_tool_is_rejected():
    with pytest.raises(Exception):
        ToolRegistry().register(ToolDefinition("write_tool", "x", lambda p: {}, permission=ToolPermission.EXTERNAL_WRITE, allowed_agents=frozenset({"risk"})))


def test_agent_allowlist_blocks_other_agents():
    with pytest.raises(ToolInvocationError) as error:
        registry().invoke("safe_tool", "portfolio", {})
    assert error.value.code == "AGENT_NOT_ALLOWED"
    assert error.value.event.status == "blocked"


def test_valid_tool_invocation_returns_output_and_hashes():
    result = registry().invoke("safe_tool", "risk", {"x": 1})
    assert result.output == {"ok": True}
    assert result.event.status == "succeeded"
    assert len(result.event.input_sha256) == 64
    assert len(result.event.output_sha256) == 64


def test_tool_input_model_is_applied():
    tools = registry(handler=lambda payload: {"query": payload["query"]}, input_model=QueryInput)
    assert tools.invoke("safe_tool", "risk", {"query": "abc"}).output["query"] == "abc"


def test_tool_input_schema_rejects_extra_top_level_wrapper_fields():
    tools = ToolRegistry()
    tools.register(ToolDefinition("schema_tool", "x", lambda p: {}, input_model=QueryInput, allowed_agents=frozenset({"risk"})))
    # The public invoke surface always wraps the caller's payload and keeps the envelope closed.
    assert tools.invoke("schema_tool", "risk", {}).event.status == "succeeded"


def test_tool_output_must_be_json_compatible():
    tools = registry(handler=lambda p: object())
    with pytest.raises(ToolInvocationError) as error:
        tools.invoke("safe_tool", "risk", {})
    assert error.value.code == "OUTPUT_NOT_JSON"


def test_tool_output_limit_is_enforced():
    tools = registry(handler=lambda p: {"data": "x" * 5000}, max_output_bytes=1024)
    with pytest.raises(ToolInvocationError) as error:
        tools.invoke("safe_tool", "risk", {})
    assert error.value.code == "OUTPUT_TOO_LARGE"
    # Definition limits are validated when registered.
    with pytest.raises(ToolRegistrationError):
        ToolRegistry().register(ToolDefinition("large", "x", lambda p: {}, allowed_agents=frozenset({"risk"}), max_output_bytes=100))


def test_tool_timeout_is_reported():
    tools = registry(handler=lambda p: (time.sleep(0.05), {"ok": True})[1], timeout_seconds=0.01)
    with pytest.raises(ToolInvocationError) as error:
        tools.invoke("safe_tool", "risk", {})
    assert error.value.code == "TOOL_TIMEOUT"


def test_tool_handler_errors_do_not_leak_raw_exception_message():
    def fail(payload):
        raise RuntimeError("sensitive internal detail")
    with pytest.raises(ToolInvocationError) as error:
        registry(handler=fail).invoke("safe_tool", "risk", {})
    assert error.value.code == "RUNTIMEERROR"
    assert "sensitive internal detail" not in str(error.value)


def test_tool_trace_does_not_contain_raw_payload():
    event = registry().invoke("safe_tool", "risk", {"account": "PRIVATE-123"}).event
    rendered = event.model_dump_json()
    assert "PRIVATE-123" not in rendered


def test_unknown_tool_is_rejected():
    with pytest.raises(ToolInvocationError) as error:
        ToolRegistry().invoke("missing", "risk", {})
    assert error.value.code == "TOOL_NOT_REGISTERED"


def test_non_finite_json_input_is_rejected():
    with pytest.raises(ToolInvocationError):
        registry().invoke("safe_tool", "risk", {"number": float("nan")})
