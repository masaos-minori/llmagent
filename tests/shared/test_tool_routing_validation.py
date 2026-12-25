"""tests/shared/test_tool_routing_validation.py

Asserts that RuntimeToolRegistry is the sole routing authority per ADR-003.

The 23 shared-name routing pins now live in their canonical home,
tests/shared/test_runtime_tool_registry.py (testdup001, REQ-004); the INV-005
citations they carried moved there. This file keeps only its two unique
tier-authority tests.
"""

from __future__ import annotations

from shared.runtime_tool import RuntimeTool
from shared.runtime_tool_registry import RuntimeToolRegistry

from tests.shared.runtime_tool_factory import build_fixture_runtime_tool


def _registry_with(*tools: RuntimeTool) -> RuntimeToolRegistry:
    return RuntimeToolRegistry(
        {tool.name: tool for tool in tools},
        allowed_servers=frozenset({tool.server_key for tool in tools}),
    )


class TestRoutingAuthority:
    def test_apply_policy_keeps_declared_tier_and_sets_visibility(self) -> None:
        """apply_policy controls visibility but never overwrites the declared tier."""
        tool = build_fixture_runtime_tool(
            name="shell_run", server_key="s", enabled_for_llm=True
        )
        reg = _registry_with(tool)
        reg.apply_policy(allowed_tools=["shell_run"])
        updated = reg.get("shell_run")
        assert updated.agent_safety_tier == tool.agent_safety_tier
        assert updated.enabled_for_llm is True

    def test_apply_policy_never_overrides_declared_tier(self) -> None:
        """agentcfg003: the declared tier is the single authority; apply_policy leaves it."""
        tool = build_fixture_runtime_tool(
            name="read_file", server_key="s", agent_safety_tier="READ_ONLY"
        )
        reg = _registry_with(tool)
        reg.apply_policy(allowed_tools=["read_file"])
        assert reg.get("read_file").agent_safety_tier == "READ_ONLY"
