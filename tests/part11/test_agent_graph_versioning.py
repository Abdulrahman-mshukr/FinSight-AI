import pytest
from finsight.llmops.agent_versioning import AgentGraphRegistry, AgentGraphRegistryError, graph_fingerprint


def test_graph_fingerprint_stable_key_order():
    assert graph_fingerprint({"a": 1, "b": 2}) == graph_fingerprint({"b": 2, "a": 1})


def test_graph_fingerprint_changes_on_value_change():
    assert graph_fingerprint({"a": 1}) != graph_fingerprint({"a": 2})


def test_registry_registers_graph(temp_root):
    registry = AgentGraphRegistry(temp_root / "graphs.json")
    item = registry.register({"nodes": ["plan", "run"]}, graph_id="main", version="v1", agent_names=["orchestrator"], tool_schema_versions={"search": "v1"}, description="base")
    assert item.graph_config_sha256 == graph_fingerprint({"nodes": ["plan", "run"]})


def test_registry_lists_versions(temp_root):
    registry = AgentGraphRegistry(temp_root / "graphs.json")
    registry.register({"nodes": ["a"]}, graph_id="main", version="v1", agent_names=["a"], tool_schema_versions={}, description="base")
    assert len(registry.list_versions()) == 1


def test_graph_version_immutable(temp_root):
    registry = AgentGraphRegistry(temp_root / "graphs.json")
    registry.register({"nodes": ["a"]}, graph_id="main", version="v1", agent_names=["a"], tool_schema_versions={}, description="base")
    with pytest.raises(AgentGraphRegistryError):
        registry.register({"nodes": ["b"]}, graph_id="main", version="v1", agent_names=["a"], tool_schema_versions={}, description="changed")


def test_new_graph_version_allowed(temp_root):
    registry = AgentGraphRegistry(temp_root / "graphs.json")
    registry.register({"nodes": ["a"]}, graph_id="main", version="v1", agent_names=["a"], tool_schema_versions={}, description="base")
    registry.register({"nodes": ["b"]}, graph_id="main", version="v2", agent_names=["a"], tool_schema_versions={}, description="new")
    assert len(registry.list_versions()) == 2


def test_duplicate_agents_rejected(temp_root):
    registry = AgentGraphRegistry(temp_root / "graphs.json")
    with pytest.raises(Exception):
        registry.register({"nodes": ["a"]}, graph_id="main", version="v1", agent_names=["a", "a"], tool_schema_versions={}, description="base")
