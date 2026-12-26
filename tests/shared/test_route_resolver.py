"""tests/test_route_resolver.py
Unit tests for shared.route_resolver.ToolRouteResolver.
"""

import ast
from pathlib import Path
from typing import Any, cast

import pytest
from shared.route_resolver import ToolRouteResolver, ToolRoutingError
from shared.runtime_tool import build_runtime_tool
from shared.runtime_tool_registry import RuntimeToolRegistry
from shared.tool_registry import get_registry


def _runtime_registry_for(tool_to_server: dict[str, str]) -> RuntimeToolRegistry:
    """Build a RuntimeToolRegistry covering the given {tool_name: server_key} pairs."""
    tools = {
        name: build_runtime_tool(
            name=name,
            server_key=server_key,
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
        for name, server_key in tool_to_server.items()
    }
    return RuntimeToolRegistry(
        tools=tools, allowed_servers=frozenset(tool_to_server.values())
    )


class TestRegistryRouting:
    """All known tool names resolve correctly via an explicit RuntimeToolRegistry."""

    def setup_method(self) -> None:
        runtime_registry = _runtime_registry_for(
            {
                "list_directory": "file_read",
                "list_directory_with_sizes": "file_read",
                "directory_tree": "file_read",
                "read_text_file": "file_read",
                "read_media_file": "file_read",
                "read_multiple_files": "file_read",
                "search_files": "file_read",
                "grep_files": "file_read",
                "get_file_info": "file_read",
                "write_file": "file_write",
                "edit_file": "file_write",
                "create_directory": "file_write",
                "move_file": "file_write",
                "delete_file": "file_delete",
                "delete_directory": "file_delete",
                "shell_run": "shell",
                "search_web": "web_search",
                "github_search_repositories": "github",
                "github_get_file_contents": "github",
                "rag_run_pipeline": "rag_pipeline",
                "rag_debug_pipeline": "rag_pipeline",
                "trigger_workflow": "cicd",
                "get_workflow_runs": "cicd",
                "get_workflow_status": "cicd",
                "get_workflow_logs": "cicd",
            }
        )
        self.resolver = ToolRouteResolver(runtime_registry=runtime_registry)

    def test_read_tools(self) -> None:
        for name in [
            "list_directory",
            "list_directory_with_sizes",
            "directory_tree",
            "read_text_file",
            "read_media_file",
            "read_multiple_files",
            "search_files",
            "grep_files",
            "get_file_info",
        ]:
            assert self.resolver.resolve(name) == "file_read", name

    def test_write_tools(self) -> None:
        for name in ["write_file", "edit_file", "create_directory", "move_file"]:
            assert self.resolver.resolve(name) == "file_write", name

    def test_delete_tools(self) -> None:
        for name in ["delete_file", "delete_directory"]:
            assert self.resolver.resolve(name) == "file_delete", name

    def test_shell_run(self) -> None:
        assert self.resolver.resolve("shell_run") == "shell"

    def test_search_web(self) -> None:
        assert self.resolver.resolve("search_web") == "web_search"

    def test_github_tools(self) -> None:
        for name in ["github_search_repositories", "github_get_file_contents"]:
            assert self.resolver.resolve(name) == "github", name

    def test_rag_tools(self) -> None:
        for name in ["rag_run_pipeline", "rag_debug_pipeline"]:
            assert self.resolver.resolve(name) == "rag_pipeline", name

    def test_cicd_tools(self) -> None:
        for name in [
            "trigger_workflow",
            "get_workflow_runs",
            "get_workflow_status",
            "get_workflow_logs",
        ]:
            assert self.resolver.resolve(name) == "cicd", name

    def test_unknown_tool_raises(self) -> None:
        with pytest.raises(ValueError, match="Unknown tool"):
            self.resolver.resolve("totally_unknown")

    def test_query_sqlite_no_longer_routable(self) -> None:
        """sqlite-mcp was removed; query_sqlite must not resolve to any server."""
        with pytest.raises(ValueError, match="Unknown tool"):
            self.resolver.resolve("query_sqlite")


class TestConfigToolNamesNotRoutingInput:
    """Config tool_names is NOT a routing input — ToolRouteResolver has no server_configs
    parameter at all, so RuntimeToolRegistry is the only possible routing source."""

    def test_registry_resolves_without_any_config(self) -> None:
        runtime_registry = _runtime_registry_for({"search_web": "web_search"})
        resolver = ToolRouteResolver(runtime_registry=runtime_registry)
        assert resolver.resolve("search_web") == "web_search"

    def test_tool_absent_from_registry_does_not_route(self) -> None:
        """A tool absent from RuntimeToolRegistry does not route, regardless of naming."""
        runtime_registry = _runtime_registry_for({"read_text_file": "file_read"})
        resolver = ToolRouteResolver(runtime_registry=runtime_registry)
        with pytest.raises(ValueError, match="Unknown tool"):
            resolver.resolve("custom_tool")
        assert resolver.resolve("read_text_file") == "file_read"

    def test_no_runtime_registry_raises_for_any_tool(self) -> None:
        resolver = ToolRouteResolver()
        with pytest.raises(ValueError, match="Unknown tool"):
            resolver.resolve("totally_unknown")


class TestRegistryWithoutConfig:
    """Prove routing works via an explicit RuntimeToolRegistry without config tool_names."""

    def test_registry_routes_without_config_tool_names(self) -> None:
        """Known tools resolve correctly given only a RuntimeToolRegistry."""
        runtime_registry = _runtime_registry_for(
            {
                "read_text_file": "file_read",
                "write_file": "file_write",
                "shell_run": "shell",
            }
        )
        resolver = ToolRouteResolver(runtime_registry=runtime_registry)
        assert resolver.resolve("read_text_file") == "file_read"
        assert resolver.resolve("write_file") == "file_write"
        assert resolver.resolve("shell_run") == "shell"

    def test_registry_routes_all_tool_constants_tools(self) -> None:
        """Every tool from get_all_mcp_tool_names() resolves given a covering RuntimeToolRegistry."""
        from shared.tool_constants import get_all_mcp_tool_names

        all_tools = get_all_mcp_tool_names()
        runtime_registry = _runtime_registry_for(
            {tool_name: "some_server" for tool_name in all_tools}
        )
        resolver = ToolRouteResolver(runtime_registry=runtime_registry)
        for tool_name in all_tools:
            server_key = resolver.resolve(tool_name)
            assert server_key, f"tool {tool_name!r} resolved to empty string"


class TestRoutingSourceIsolation:
    def test_config_tool_names_do_not_affect_routing(self) -> None:
        """ToolRouteResolver has no server_configs parameter — config tool_names cannot
        be passed to it at all, so RuntimeToolRegistry is necessarily the sole source."""
        runtime_registry = _runtime_registry_for({"read_text_file": "file_read"})
        resolver = ToolRouteResolver(runtime_registry=runtime_registry)
        assert resolver.resolve("read_text_file") == "file_read"

    def test_constants_not_used_directly_by_resolver(self) -> None:
        """ToolRouteResolver does not fall back to tool_constants frozensets."""
        resolver = ToolRouteResolver()
        with pytest.raises(ValueError, match="[Uu]nknown tool"):
            resolver.resolve("nonexistent_tool_xyz")

    def test_resolve_rejects_ToolRegistry_fallback_when_runtime_registry_available(
        self,
    ) -> None:
        """Even when ToolRegistry has a registration for a tool, resolve() must raise ValueError instead of falling back to it."""
        from unittest.mock import patch

        from shared.tool_registry import ToolRegistry

        runtime_registry = _runtime_registry_for({"read_text_file": "file_read"})
        resolver = ToolRouteResolver(runtime_registry=runtime_registry)

        with patch.object(ToolRegistry, "get_server_for_tool") as registry_spy:
            with pytest.raises(ValueError, match="[Uu]nknown tool"):
                resolver.resolve("unknown_tool_xyz")
            registry_spy.assert_not_called()

    def test_static_registry_only_name_raises_unknown_tool(self) -> None:
        """A name present only in the static ToolRegistry is still refused: the static
        registry is never consulted as a routing fallback (ADR-003 INV-04)."""
        static = get_registry()
        runtime = _runtime_registry_for({"read_text_file": "file_read"})
        runtime_names = {tool.name for tool in runtime.all_tools()}
        name = next(
            tool_name
            for tool_name in sorted(static.get_all_tool_names())
            if tool_name not in runtime_names
        )
        resolver = ToolRouteResolver(runtime_registry=runtime)

        with pytest.raises(ToolRoutingError) as exc:
            resolver.resolve(name)
        assert exc.value.kind == "unknown_tool"
        assert exc.value.tool_name == name

    def test_unwired_resolver_raises_not_ready_for_a_static_registry_name(self) -> None:
        """With no registry wired the kind is not_ready, even for a name the static
        registry knows (ADR-003 INV-04)."""
        name = next(iter(sorted(get_registry().get_all_tool_names())))
        resolver = ToolRouteResolver()

        with pytest.raises(ToolRoutingError) as exc:
            resolver.resolve(name)
        assert exc.value.kind == "not_ready"
        assert exc.value.tool_name == name

    @pytest.mark.repo_scan
    def test_routing_modules_do_not_import_the_static_tool_registry(self) -> None:
        """INV-04 as an automated gate: no routing module imports shared.tool_registry,
        including imports inside a TYPE_CHECKING block."""
        repo_root = Path(__file__).resolve().parents[2]
        modules = [
            repo_root / "scripts" / "shared" / module_name
            for module_name in (
                "route_resolver.py",
                "tool_executor.py",
                "tool_transport_invoker.py",
                "runtime_tool_registry.py",
            )
        ]
        parsed = 0
        for path in modules:
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            parsed += 1
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    imported = [alias.name for alias in node.names]
                elif isinstance(node, ast.ImportFrom):
                    imported = [node.module or ""]
                else:
                    continue
                offenders = [
                    name
                    for name in imported
                    if name == "shared.tool_registry"
                    or name.startswith("shared.tool_registry.")
                ]
                assert not offenders, (
                    f"{path.relative_to(repo_root)} imports {sorted(offenders)}"
                )
        assert parsed == 4, "the scan must parse all four routing modules"


class TestDuplicateToolRegistration:
    """Tests confirming ToolRegistry.register() rejects duplicate registrations."""

    def test_duplicate_registration_raises_value_error(self) -> None:
        """Registering the same tool name to two different servers raises ValueError."""
        from shared.tool_registry import ToolDefinition, ToolRegistry

        registry = ToolRegistry()
        registry.register(ToolDefinition(name="read_text_file", server_key="server_a"))
        with pytest.raises(
            ValueError,
            match=r"already registered to server 'server_a'; cannot reassign to 'server_b'",
        ):
            registry.register(
                ToolDefinition(name="read_text_file", server_key="server_b")
            )


class TestRoutingFailureKinds:
    """resolve() raises ToolRoutingError (a ValueError subclass) carrying the drop
    kind; set_runtime_registry(None) raises TypeError."""

    @staticmethod
    def _registry(
        tools: dict[str, str],
        allowed_servers: frozenset[str],
        unavailable_servers: frozenset[str] | None = None,
    ) -> RuntimeToolRegistry:
        built = {
            name: build_runtime_tool(
                name=name,
                server_key=server_key,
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
            for name, server_key in tools.items()
        }
        return RuntimeToolRegistry(
            tools=built,
            allowed_servers=allowed_servers,
            unavailable_servers=unavailable_servers,
        )

    def test_unwired_resolver_raises_not_ready(self) -> None:
        resolver = ToolRouteResolver()
        with pytest.raises(ValueError) as exc_info:
            resolver.resolve("anything")
        assert isinstance(exc_info.value, ToolRoutingError)
        assert exc_info.value.kind == "not_ready"

    def test_unknown_name_raises_unknown_tool(self) -> None:
        registry = TestRoutingFailureKinds._registry(
            {"read_text_file": "file_read"},
            allowed_servers=frozenset(["file_read"]),
        )
        resolver = ToolRouteResolver(runtime_registry=registry)
        with pytest.raises(ValueError) as exc_info:
            resolver.resolve("never_registered")
        assert cast("Any", exc_info.value).kind == "unknown_tool"

    def test_posture_excluded_name_raises_posture_excluded(self) -> None:
        registry = TestRoutingFailureKinds._registry(
            {"read_text_file": "file_read"}, allowed_servers=frozenset(["file_write"])
        )
        resolver = ToolRouteResolver(runtime_registry=registry)
        with pytest.raises(ValueError) as exc_info:
            resolver.resolve("read_text_file")
        assert cast("Any", exc_info.value).kind == "posture_excluded"

    def test_unavailable_server_name_raises_server_unavailable(self) -> None:
        registry = TestRoutingFailureKinds._registry(
            {"read_text_file": "file_read"},
            unavailable_servers=frozenset(["file_read"]),
            allowed_servers=frozenset(["file_read"]),
        )
        resolver = ToolRouteResolver(runtime_registry=registry)
        with pytest.raises(ValueError) as exc_info:
            resolver.resolve("read_text_file")
        assert cast("Any", exc_info.value).kind == "server_unavailable"

    def test_set_runtime_registry_rejects_none(self) -> None:
        resolver = ToolRouteResolver()
        with pytest.raises(TypeError):
            resolver.set_runtime_registry(cast("Any", None))
