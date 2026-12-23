"""tests/mcp_servers/test_tool_schema_contract.py

Schema-2.1 contract coverage across all MCP server TOOL_LIST modules.

Validates every tool dict exported by every MCP server's TOOL_LIST against the
schema-2.1 per-tool metadata contract (the schema-2.0 fields is_write,
requires_serial, resource_scope_kind, resource_scope_keys, plus the declared
policy fields agent_safety_tier, side_effect_class, retry_policy,
reconciliation_policy, idempotency_required, preview_capability,
policy_version) via scripts/shared/resource_scope.py::validate_tool_schema_v2(),
asserts every required field is carried explicitly by the entry (no field is
supplied by a default), and cross-checks full tool-name coverage against
shared.tool_constants.get_all_mcp_tool_names().

See also tests/mcp_servers/test_tool_schema.py for the narrower, pre-schema-2.0
field-presence check limited to the 4 file+git modules.
"""

from __future__ import annotations

import importlib
from typing import Any

import pytest
from shared.resource_scope import validate_tool_schema_v2
from shared.tool_constants import ALL_SIDE_EFFECTING_TOOLS, get_all_mcp_tool_names

# Fields every producer entry must carry explicitly (schema-2.1 required set).
_REQUIRED_DECLARED_FIELDS: frozenset[str] = frozenset(
    {
        "is_write",
        "requires_serial",
        "resource_scope_kind",
        "resource_scope_keys",
        "agent_safety_tier",
        "side_effect_class",
        "retry_policy",
        "reconciliation_policy",
        "idempotency_required",
        "preview_capability",
        "policy_version",
    }
)

_TOOL_LIST_MODULES: list[tuple[str, str]] = [
    ("mcp_servers.file.read_tools", "TOOL_LIST"),
    ("mcp_servers.file.write_tools", "TOOL_LIST"),
    ("mcp_servers.file.delete_tools", "TOOL_LIST"),
    ("mcp_servers.git.git_tools", "TOOL_LIST"),
    ("mcp_servers.github.tools_repository", "TOOL_LIST"),
    ("mcp_servers.github.tools_file", "TOOL_LIST"),
    ("mcp_servers.github.tools_issues", "TOOL_LIST"),
    ("mcp_servers.github.tools_pull_requests", "TOOL_LIST"),
    ("mcp_servers.cicd.cicd_tools", "TOOL_LIST"),
    ("mcp_servers.rag_pipeline.rag_pipeline_tools", "TOOL_LIST"),
    ("mcp_servers.mdq.mdq_tools", "TOOL_LIST"),
    ("mcp_servers.shell.shell_server", "TOOL_LIST"),
    ("mcp_servers.web_search.web_search_tools", "TOOL_LIST"),
]


@pytest.mark.parametrize("module_path, attr_name", _TOOL_LIST_MODULES)
def test_all_tools_pass_schema_v2_contract(module_path: str, attr_name: str) -> None:
    """Assert every tool entry in module's TOOL_LIST passes the schema-2.1 contract
    and carries every required field explicitly (agentcfg003: no field may be
    supplied by a default)."""
    mod = importlib.import_module(module_path)
    tool_list: list[dict[str, Any]] = getattr(mod, attr_name)
    for tool in tool_list:
        violations = validate_tool_schema_v2(tool)
        assert violations == [], f"{module_path}::{tool['name']}: {violations}"
        missing = _REQUIRED_DECLARED_FIELDS - set(tool)
        assert not missing, (
            f"{module_path}::{tool['name']}: undeclared {sorted(missing)}"
        )


def test_tool_name_coverage_matches_tool_constants() -> None:
    """Assert the union of all TOOL_LIST names equals get_all_mcp_tool_names()."""
    found: set[str] = set()
    for module_path, attr_name in _TOOL_LIST_MODULES:
        mod = importlib.import_module(module_path)
        found |= {t["name"] for t in getattr(mod, attr_name)}
    expected = get_all_mcp_tool_names()
    assert found == expected, f"mismatch: {found.symmetric_difference(expected)}"


# Approved TOOL_LIST is_write=True names that are intentionally absent from
# ALL_SIDE_EFFECTING_TOOLS. Must stay empty unless an approved exception is
# recorded in the sideeffect001 plan; future drift fails in CI.
APPROVED_EXCEPTIONS: frozenset[str] = frozenset()


def test_side_effect_parity_matches_canonical() -> None:
    """Cross-check: the union of entries declaring a non-read_only
    `side_effect_class` (the authority, agentcfg003) must equal
    ALL_SIDE_EFFECTING_TOOLS, the reference set that only detects drift.

    `is_write` and the declared class must agree: every is_write=True entry
    declares local_write or external_write, and no read_only entry is
    is_write=True."""
    declared: set[str] = set()
    writes: set[str] = set()
    for module_path, attr_name in _TOOL_LIST_MODULES:
        mod = importlib.import_module(module_path)
        for tool in getattr(mod, attr_name):
            if tool["side_effect_class"] != "read_only":
                declared.add(tool["name"])
            if tool["is_write"]:
                writes.add(tool["name"])
    expected = set(ALL_SIDE_EFFECTING_TOOLS)
    assert declared - set(APPROVED_EXCEPTIONS) == expected, (
        f"side_effect_class drift: {declared.symmetric_difference(expected)}"
    )
    assert writes - set(APPROVED_EXCEPTIONS) == expected, (
        f"is_write drift: {writes.symmetric_difference(expected)}"
    )
