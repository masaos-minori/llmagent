"""
tests/test_tool_safety_tiers.py
Safety-tier coverage tests against the real producer-declared tool metadata:
the currently deployed producer TOOL_LIST declarations must match the seed
registry in both directions (no seed tool without a declared tier; no declared
tool absent from the seed registry), and search_web must declare "READ_ONLY".

agentcfg003: the removed config/agent.toml [tool_safety_tiers] table is gone —
tiers are declared values carried by each producer entry.
"""

from __future__ import annotations

from shared.tool_registry import get_registry

from tests.agent._producer_registry import make_producer_registry


def _declared_names() -> set[str]:
    return {tool.name for tool in make_producer_registry().all_tools()}


class TestRealProducerSafetyTiers:
    """Compare the real seed registry with the real producer-declared tools."""

    def test_no_registered_tool_missing_safety_tier(self) -> None:
        assert sorted(get_registry().get_all_tool_names() - _declared_names()) == []

    def test_no_unknown_tool_in_declared_tiers(self) -> None:
        assert sorted(_declared_names() - get_registry().get_all_tool_names()) == []

    def test_search_web_is_read_only(self) -> None:
        assert (
            make_producer_registry().get("search_web").agent_safety_tier == "READ_ONLY"
        )
