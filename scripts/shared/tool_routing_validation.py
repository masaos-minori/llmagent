#!/usr/bin/env python3
"""scripts/shared/tool_routing_validation.py — MCP tool routing drift validation against live responses.

This module's use of the static ToolRegistry as drift-detection input is a formalized,
current architectural decision — see ADR-003 Decision Detail #15 / INV-04
(docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from shared.tool_registry import ToolRegistry


def _resolve_registry(registry: ToolRegistry | None) -> ToolRegistry:
    """Return `registry`, or the default singleton registry when `registry` is None."""
    if registry is None:
        from shared.tool_registry import get_registry

        return get_registry()
    return registry


def validate_routing_against_live(
    registry: ToolRegistry | None = None,
    live_tool_lists: dict[str, list[str]] | None = None,
) -> dict[str, list[str]]:
    """Validate that live /v1/tools responses match the registry.

    Returns {server_key: [mismatch_messages]} for servers with mismatches.
    Empty dict means no drift detected.
    """
    registry = _resolve_registry(registry)
    if live_tool_lists is None:
        return {}

    drift: dict[str, list[str]] = {}
    for server_key, tool_names in live_tool_lists.items():
        mismatches = registry.validate_live_tools_match(server_key, tool_names)
        if mismatches:
            drift[server_key] = mismatches

    return drift
