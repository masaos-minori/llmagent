"""tests/test_mdq_tool_layer_consistency.py

Guardrail tests preventing MDQ tool-definition drift across the four
independent layers: schema (`tools.py`), runtime dispatch (`server.py`),
registry population (`tool_constants.py`), and their write/serial flags.

Two further guardrails cover the schema-to-model and scope layers: every entry
publishes the schema generated from its request model, and the two MDQ write tools
resolve to the same store scope regardless of argument order.

Documented consequence of the store-identity rule: a store-kind write that declares no
scope keys resolves to `f"{kind}:{server_key}"`, so the RAG store-kind write
(`scripts/mcp_servers/rag_pipeline/rag_pipeline_tools.py`) also moves from the global
write fallback to `rag_store:<server_key>`. Both store-kind writes declare
`requires_serial: True`, so serialization is unchanged and only the conflict-graph name
changes (Plan UNK-04).
"""

from __future__ import annotations

from typing import cast

import pytest
from mcp_servers.mdq.mdq_models import (
    GetChunkRequest,
    GrepDocsRequest,
    IndexPathsRequest,
    OutlineRequest,
    RefreshIndexRequest,
    SearchDocsRequest,
    StatsRequest,
)
from mcp_servers.mdq.mdq_server import _DISPATCH_TABLE
from mcp_servers.mdq.mdq_tools import TOOL_LIST
from mcp_servers.models import McpTool
from mcp_servers.request_contract import build_input_schema
from pydantic import BaseModel
from shared.resource_scope import resolve_resource_scopes
from shared.runtime_tool import RuntimeTool
from shared.runtime_tool_registry import RuntimeToolRegistry
from shared.tool_constants import MDQ_TOOLS, MDQ_WRITE_TOOLS
from shared.tool_registry import get_registry

from tests.shared.runtime_tool_factory import build_fixture_runtime_tool

pytestmark = pytest.mark.contract

# The name-to-model mapping the schema layer is built from, restated here so the
# guardrail compares the published schema with the model independently.
TOOL_MODELS: dict[str, type[BaseModel]] = {
    "search_docs": SearchDocsRequest,
    "get_chunk": GetChunkRequest,
    "outline": OutlineRequest,
    "index_paths": IndexPathsRequest,
    "refresh_index": RefreshIndexRequest,
    "stats": StatsRequest,
    "grep_docs": GrepDocsRequest,
}


def test_tool_list_subset_of_dispatch_table() -> None:
    schema_names = {t["name"] for t in TOOL_LIST}
    assert schema_names <= set(_DISPATCH_TABLE)


def test_dispatch_table_subset_of_tool_list() -> None:
    schema_names = {t["name"] for t in TOOL_LIST}
    assert set(_DISPATCH_TABLE) <= schema_names


def test_mdq_tools_matches_tool_list() -> None:
    assert MDQ_TOOLS == {t["name"] for t in TOOL_LIST}


def test_mdq_tools_registered_in_registry() -> None:
    registry = get_registry()
    assert set(registry.get_tool_names("mdq")) == MDQ_TOOLS


def test_write_tools_flagged_is_write() -> None:
    for t in TOOL_LIST:
        if t["name"] in MDQ_WRITE_TOOLS:
            assert t.get("is_write") is True


def test_serial_tools_flagged_requires_serial() -> None:
    for t in TOOL_LIST:
        if t["name"] in MDQ_WRITE_TOOLS:
            assert t.get("requires_serial") is True


def test_write_tools_declare_dry_run_capability() -> None:
    for t in TOOL_LIST:
        if t["name"] in MDQ_WRITE_TOOLS:
            assert t.get("preview_capability") == "dry_run"
        else:
            assert t.get("preview_capability") == "none"


def test_tool_list_publishes_generated_schema() -> None:
    """Each entry's `inputSchema` is the schema its request model generates (AC-1)."""
    for entry in TOOL_LIST:
        model = TOOL_MODELS[entry["name"]]
        assert entry["inputSchema"] == build_input_schema(model), entry["name"]


def _server_key(tool_name: str) -> str:
    """Return the server key the registry route reports for `tool_name`."""
    key = get_registry().get_server_for_tool(tool_name)
    assert key is not None
    return key


def _write_tool_fixture(entry: McpTool) -> RuntimeTool:
    """Build the `RuntimeTool` the resolver would see for a `TOOL_LIST` write entry."""
    return cast(
        RuntimeTool,
        build_fixture_runtime_tool(
            entry["name"],
            _server_key(entry["name"]),
            is_write=True,
            requires_serial=True,
            resource_scope_kind=entry["resource_scope_kind"],
            resource_scope_keys=entry["resource_scope_keys"],
        ),
    )


def _write_entries() -> dict[str, McpTool]:
    return {t["name"]: t for t in TOOL_LIST if t["name"] in MDQ_WRITE_TOOLS}


def test_write_tools_resolve_to_the_same_store_scope() -> None:
    """The two write tools share one store identity for any argument order (AC-3)."""
    entries = _write_entries()
    first = resolve_resource_scopes(
        _write_tool_fixture(entries["index_paths"]), {"paths": ["a", "b"]}
    )
    second = resolve_resource_scopes(
        _write_tool_fixture(entries["refresh_index"]), {"paths": ["b", "a"]}
    )
    assert first, "a write tool must not resolve to an empty scope"
    assert first == second


def test_write_tool_specs_share_the_same_store_scope() -> None:
    """The scope the scheduler receives is the same for either write tool (AC-3)."""
    entries = _write_entries()
    registry = RuntimeToolRegistry(
        {name: _write_tool_fixture(entry) for name, entry in entries.items()},
        allowed_servers=frozenset({"mdq"}),
    )
    first = registry.tool_spec_for_call("call-1", "index_paths", {"paths": ["a", "b"]})
    second = registry.tool_spec_for_call(
        "call-2", "refresh_index", {"paths": ["b", "a"]}
    )
    assert first.resource_scopes, "a write tool must not resolve to an empty scope"
    assert first.resource_scopes == second.resource_scopes
