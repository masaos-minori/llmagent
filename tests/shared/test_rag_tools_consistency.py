"""tests/test_rag_tools_consistency.py
Consistency tests for RAG MCP tools across schema, discovery, and registry.
"""

from typing import Any

from agent.services.mcp_tool_discovery_registry import _dedupe_and_build
from mcp_servers.rag_pipeline.rag_pipeline_tools import TOOL_LIST
from shared.resource_scope import validate_tool_schema_v2
from shared.route_resolver import ToolRouteResolver
from shared.runtime_tool import build_runtime_tool
from shared.runtime_tool_registry import RuntimeToolRegistry
from shared.tool_constants import RAG_TOOLS


class TestRagToolsInRegistry:
    """Verify RAG MCP tools are registered in ToolRegistry."""

    def _make_rag_registry(self) -> RuntimeToolRegistry:
        return RuntimeToolRegistry(
            tools={
                tool_name: build_runtime_tool(
                    name=tool_name,
                    server_key="rag_pipeline",
                    status="active",
                    is_write=False,
                    requires_serial=False,
                    resource_scope_kind="",
                    resource_scope_keys={},
                    agent_safety_tier="READ_ONLY",
                    policy_version="2.1",
                    preview_capability="none",
                    idempotency_required=False,
                    reconciliation_policy="not_required",
                    retry_policy="safe_read_retry",
                    side_effect_class="read_only",
                    enabled_for_llm=True,
                    capabilities=(),
                )
                for tool_name in RAG_TOOLS
            },
            allowed_servers=frozenset({"rag_pipeline"}),
        )

    def test_rag_run_pipeline_registered(self) -> None:
        tools = {t.name for t in self._make_rag_registry().all_tools()}
        assert "rag_run_pipeline" in tools

    def test_rag_debug_pipeline_registered(self) -> None:
        tools = {t.name for t in self._make_rag_registry().all_tools()}
        assert "rag_debug_pipeline" in tools

    def test_rag_list_documents_registered(self) -> None:
        tools = {t.name for t in self._make_rag_registry().all_tools()}
        assert "rag_list_documents" in tools

    def test_rag_delete_document_registered(self) -> None:
        tools = {t.name for t in self._make_rag_registry().all_tools()}
        assert "rag_delete_document" in tools

    def test_all_rag_tools_registered(self) -> None:
        """Every tool in RAG_TOOLS must be in the registry."""
        tools = {t.name for t in self._make_rag_registry().all_tools()}
        for tool_name in RAG_TOOLS:
            assert tool_name in tools, f"RAG tool {tool_name!r} not in ToolRegistry"

    def test_rag_tools_resolve_without_fallback(self) -> None:
        """RAG tools must resolve via RuntimeToolRegistry, the sole routing authority."""
        runtime_registry = RuntimeToolRegistry(
            tools={
                tool_name: build_runtime_tool(
                    name=tool_name,
                    server_key="rag_pipeline",
                    status="active",
                    is_write=False,
                    requires_serial=False,
                    resource_scope_kind="",
                    resource_scope_keys={},
                    agent_safety_tier="READ_ONLY",
                    policy_version="2.1",
                    preview_capability="none",
                    idempotency_required=False,
                    reconciliation_policy="not_required",
                    retry_policy="safe_read_retry",
                    side_effect_class="read_only",
                    enabled_for_llm=True,
                    capabilities=(),
                )
                for tool_name in RAG_TOOLS
            },
            allowed_servers=frozenset({"rag_pipeline"}),
        )
        resolver = ToolRouteResolver(
            runtime_registry=runtime_registry,
        )
        for tool_name in RAG_TOOLS:
            server_key = resolver.resolve(tool_name)
            assert server_key == "rag_pipeline", (
                f"RAG tool {tool_name!r} resolved to {server_key!r}, expected 'rag_pipeline'"
            )

    def test_rag_tools_not_in_other_set(self) -> None:
        """RAG tools must not be in READ_TOOLS, WRITE_TOOLS, or DELETE_TOOLS."""
        from shared.tool_constants import DELETE_TOOLS, READ_TOOLS, WRITE_TOOLS

        for tool_name in RAG_TOOLS:
            assert tool_name not in READ_TOOLS, (
                f"{tool_name!r} should not be in READ_TOOLS"
            )
            assert tool_name not in WRITE_TOOLS, (
                f"{tool_name!r} should not be in WRITE_TOOLS"
            )
            assert tool_name not in DELETE_TOOLS, (
                f"{tool_name!r} should not be in DELETE_TOOLS"
            )


# ── Tool schema bounds and registry-versus-TOOL_LIST comparison (ragrem001) ───────


def _entry(name: str) -> dict:
    result: dict[str, Any] = next(dict(t) for t in TOOL_LIST if t["name"] == name)
    return result


def _props(name: str) -> dict:
    result: dict[str, Any] = _entry(name)["inputSchema"]["properties"]
    return result


class TestRagToolSchemaBounds:
    def test_every_published_tool_passes_the_schema_validator(self) -> None:
        for tool in TOOL_LIST:
            assert validate_tool_schema_v2(dict(tool)) == [], tool["name"]

    def test_query_properties_require_a_non_empty_string(self) -> None:
        for name in ("rag_run_pipeline", "rag_debug_pipeline"):
            assert _props(name)["query"]["minLength"] == 1

    def test_history_context_is_bounded(self) -> None:
        for name in ("rag_run_pipeline", "rag_debug_pipeline"):
            history = _props(name)["history_context"]
            assert history["maxItems"] == 10
            assert history["items"]["maxLength"] == 1000

    def test_debug_tool_declares_no_debug_argument(self) -> None:
        assert "debug" not in _props("rag_debug_pipeline")

    def test_list_documents_bounds(self) -> None:
        props = _props("rag_list_documents")
        assert props["lang"]["enum"] == ["ja", "en"]
        assert (props["limit"]["minimum"], props["limit"]["maximum"]) == (1, 200)
        assert props["limit"]["default"] == 20

    def test_delete_requires_a_url_and_declares_its_scope(self) -> None:
        entry = _entry("rag_delete_document")
        assert entry["inputSchema"]["properties"]["url"]["minLength"] == 1
        assert entry["resource_scope_keys"] == {"url": "non_escalating"}


class TestAgentViewMatchesTheTools:
    """The Agent-visible schema built from the registry equals what the server publishes."""

    def test_registry_view_equals_tool_list(self) -> None:
        entries: list[tuple[str, str, Any]] = [
            ("rag_pipeline", "http://localhost:0", dict(t)) for t in TOOL_LIST
        ]
        registry, findings = _dedupe_and_build(
            entries, frozenset(), frozenset({"rag_pipeline"})
        )
        assert findings == []
        for tool in TOOL_LIST:
            built = registry.get(tool["name"])
            schema = tool["inputSchema"]
            assert built.input_schema == schema
            assert built.input_schema["required"] == schema["required"]
            assert built.is_write is tool["is_write"]
            assert built.requires_serial is tool["requires_serial"]
            assert built.resource_scope_kind == tool["resource_scope_kind"]
            assert dict(built.resource_scope_keys) == tool["resource_scope_keys"]
        assert {t.name for t in registry.all_tools()} == {t["name"] for t in TOOL_LIST}
