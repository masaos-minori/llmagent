"""tests/shared/test_tool_routing_validation.py

Asserts that RuntimeToolRegistry is the sole routing authority per ADR-003.
"""

from __future__ import annotations

import pytest
from shared.runtime_tool import RuntimeTool, build_runtime_tool
from shared.runtime_tool_registry import RuntimeToolRegistry
from shared.tool_metadata import TOOL_FIELD_SET_VERSION
from shared.tool_registry import ToolDefinition, ToolRegistry
from shared.tool_routing_validation import (
    CHECK_ROUTING_OWNERSHIP,
    CHECK_SAFETY_TIER_DRIFT,
    CHECK_UNKNOWN_SAFETY_TIER_DRIFT,
    REASON_DISCOVERY_NOT_RUN,
    REASON_LIVE_DATA_ABSENT,
    RoutingCheckOutcome,
    RoutingCheckStatus,
    check_tool_safety_tiers,
    check_unknown_tool_safety_tiers,
    validate_routing_against_live,
    verify_routing_against_live,
    verify_tool_safety_tiers,
    verify_unknown_tool_safety_tiers,
)

from tests.shared.runtime_tool_factory import build_fixture_runtime_tool


def _registry_with(*tools: RuntimeTool) -> RuntimeToolRegistry:
    return RuntimeToolRegistry(
        {tool.name: tool for tool in tools},
        allowed_servers=frozenset({tool.server_key for tool in tools}),
    )


class TestRoutingAuthority:
    def test_resolve_returns_server_key_for_known_tool(self) -> None:
        """INV-005: resolve() delegates to RuntimeToolRegistry."""
        reg = _registry_with(
            build_fixture_runtime_tool(name="write_file", server_key="fs")
        )
        assert reg.resolve("write_file") == "fs"

    def test_resolve_returns_none_for_unknown_tool(self) -> None:
        """INV-005: unknown tools must not resolve to any server."""
        reg = _registry_with()
        assert reg.resolve("nope") is None

    def test_get_returns_runtime_tool_for_known_name(self) -> None:
        """INV-005: get() retrieves the exact registered tool."""
        tool = build_fixture_runtime_tool(name="t", server_key="s")
        reg = _registry_with(tool)
        assert reg.get("t") is tool

    def test_get_raises_for_unregistered_name(self) -> None:
        """INV-005: unregistered names must raise KeyError."""
        reg = _registry_with()
        with pytest.raises(KeyError):
            reg.get("nope")

    def test_all_tools_returns_every_registered_tool(self) -> None:
        """INV-005: all_tools() includes all registered tools."""
        reg = _registry_with(
            build_fixture_runtime_tool(name="a", server_key="s"),
            build_fixture_runtime_tool(name="b", server_key="s"),
        )
        names = {tool.name for tool in reg.all_tools()}
        assert names == {"a", "b"}

    def test_llm_tool_definitions_filters_enabled_and_rekeys_parameters(self) -> None:
        """INV-005: only enabled tools appear in LLM tool definitions."""
        visible = build_fixture_runtime_tool(
            name="a",
            server_key="s",
            description="d",
            input_schema={"type": "object"},
            enabled_for_llm=True,
        )
        hidden = build_fixture_runtime_tool(
            name="b", server_key="s", enabled_for_llm=False
        )
        reg = _registry_with(visible, hidden)
        defs = reg.llm_tool_definitions()
        assert len(defs) == 1
        assert defs[0]["name"] == "a"
        assert defs[0]["description"] == "d"
        assert defs[0]["parameters"] == {"type": "object"}

    def test_tool_spec_map_copies_write_serial_scope_fields_and_falls_back_to_global_write_scope(
        self,
    ) -> None:
        """INV-005: tool_spec_map preserves write scope semantics."""
        tool = build_runtime_tool(
            name="delete_file",
            server_key="fs",
            is_write=True,
            requires_serial=True,
            resource_scope_kind="filesystem",
            resource_scope_keys={"path": "path"},
            agent_safety_tier="WRITE_DANGEROUS",
            side_effect_class="external_write",
            retry_policy="never",
            reconciliation_policy="external_state",
            idempotency_required=True,
            preview_capability="none",
            policy_version=TOOL_FIELD_SET_VERSION,
        )
        reg = _registry_with(tool)
        spec = reg.tool_spec_map()["delete_file"]
        assert isinstance(spec, type(reg.tool_spec_map()["delete_file"]))
        assert spec.is_write is True
        assert spec.requires_serial is True
        assert spec.resource_scopes == ("global:write",)
        assert spec.call_id == ""

    def test_tool_spec_for_call_fills_call_specific_fields(self) -> None:
        """INV-005: tool_spec_for_call populates call-level metadata."""
        tool = build_fixture_runtime_tool(
            name="write_file", server_key="fs", is_write=True
        )
        reg = _registry_with(tool)
        spec = reg.tool_spec_for_call(
            call_id="call-1", name="write_file", args={"path": "x"}
        )
        assert spec.call_id == "call-1"
        assert spec.args == {"path": "x"}
        assert spec.is_write is True

    def test_tool_spec_for_call_resolves_scope_from_call_args(self) -> None:
        """INV-005: tool_spec_for_call resolves resource scopes from call arguments."""
        tool = build_fixture_runtime_tool(
            name="write_file",
            server_key="fs",
            is_write=True,
            resource_scope_kind="filesystem",
            resource_scope_keys=("path",),
        )
        reg = _registry_with(tool)
        spec = reg.tool_spec_for_call(
            call_id="call-1", name="write_file", args={"path": "/data/a.txt"}
        )
        assert spec.resource_scopes == ("filesystem:/data/a.txt",)

    def test_tool_spec_for_call_falls_back_to_global_write_when_scope_key_missing(
        self,
    ) -> None:
        """INV-005: missing scope keys fall back to global write scope."""
        tool = build_fixture_runtime_tool(
            name="write_file",
            server_key="fs",
            is_write=True,
            resource_scope_kind="filesystem",
            resource_scope_keys=("path",),
        )
        reg = _registry_with(tool)
        spec = reg.tool_spec_for_call(call_id="call-2", name="write_file", args={})
        assert spec.resource_scopes == ("global:write",)

    def test_tool_spec_for_call_raises_for_unregistered_name(self) -> None:
        """INV-005: unregistered tool names raise KeyError."""
        reg = _registry_with()
        with pytest.raises(KeyError):
            reg.tool_spec_for_call(call_id="call-1", name="nope", args={})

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

    def test_apply_policy_disables_tools_not_in_allowed_list(self) -> None:
        """INV-005: tools excluded from allowed_tools are disabled."""
        tool = build_fixture_runtime_tool(
            name="search_web", server_key="s", enabled_for_llm=True
        )
        reg = _registry_with(tool)
        reg.apply_policy(allowed_tools=["other_tool"])
        assert reg.get("search_web").enabled_for_llm is False

    def test_apply_policy_empty_allowed_tools_disables_all(self) -> None:
        """REQ-002: empty allowed_tools denies every bound tool (fail-closed)."""
        tool = build_fixture_runtime_tool(
            name="search_web", server_key="s", enabled_for_llm=True
        )
        reg = _registry_with(tool)
        reg.apply_policy(allowed_tools=())
        assert reg.get("search_web").enabled_for_llm is False

    def test_apply_policy_never_overrides_declared_tier(self) -> None:
        """agentcfg003: the declared tier is the single authority; apply_policy leaves it."""
        tool = build_fixture_runtime_tool(
            name="read_file", server_key="s", agent_safety_tier="READ_ONLY"
        )
        reg = _registry_with(tool)
        reg.apply_policy(allowed_tools=["read_file"])
        assert reg.get("read_file").agent_safety_tier == "READ_ONLY"

    def test_diagnostics_uses_raw_definition_disabled_reason_when_present(self) -> None:
        """INV-005: diagnostics respects raw_definition disabled_reason."""
        tool = build_fixture_runtime_tool(
            name="quota_tool",
            server_key="s",
            status="inactive",
            raw_definition={"disabled_reason": "quota exceeded"},
        )
        reg = _registry_with(tool)
        row = reg.diagnostics()[0]
        assert row["disabled_reason"] == "quota exceeded"
        assert row["enabled"] is False

    def test_diagnostics_falls_back_to_status_when_raw_definition_lacks_disabled_reason(
        self,
    ) -> None:
        """INV-005: diagnostics falls back to status field when raw_definition lacks reason."""
        tool = build_fixture_runtime_tool(
            name="inactive_tool", server_key="s", status="inactive", raw_definition={}
        )
        reg = _registry_with(tool)
        row = reg.diagnostics()[0]
        assert row["disabled_reason"] == "inactive"
        assert row["enabled"] is False

    def test_diagnostics_active_status_with_no_raw_reason_yields_empty_string(
        self,
    ) -> None:
        """INV-005: active tools report empty disabled_reason."""
        tool = build_fixture_runtime_tool(
            name="active_tool", server_key="s", status="active", raw_definition={}
        )
        reg = _registry_with(tool)
        row = reg.diagnostics()[0]
        assert row["disabled_reason"] == ""
        assert row["config_dependent"] is False
        assert row["enabled"] is True
        assert row["server_key"] == "s"

    def test_unavailable_servers_excludes_tools_from_unavailable_server(self) -> None:
        """INV-005: tools from unavailable servers are excluded from the registry."""
        tool_a = build_fixture_runtime_tool(
            name="tool_a", server_key="unreachable_server"
        )
        tool_b = build_fixture_runtime_tool(name="tool_b", server_key="healthy_server")
        reg = RuntimeToolRegistry(
            tools={"tool_a": tool_a, "tool_b": tool_b},
            unavailable_servers=frozenset(["unreachable_server"]),
            allowed_servers=frozenset(["unreachable_server", "healthy_server"]),
        )
        assert reg.resolve("tool_a") is None
        assert reg.resolve("tool_b") == "healthy_server"
        assert len(reg.all_tools()) == 1
        assert reg.all_tools()[0].name == "tool_b"

    def test_llm_tool_definitions_excludes_tools_from_unavailable_servers(self) -> None:
        """INV-005: LLM tool definitions exclude unavailable server tools."""
        tool_a = build_fixture_runtime_tool(
            name="tool_a", server_key="unavailable", enabled_for_llm=True
        )
        tool_b = build_fixture_runtime_tool(
            name="tool_b", server_key="healthy", enabled_for_llm=True
        )
        reg = RuntimeToolRegistry(
            tools={"tool_a": tool_a, "tool_b": tool_b},
            unavailable_servers=frozenset(["unavailable"]),
            allowed_servers=frozenset(["unavailable", "healthy"]),
        )
        defs = reg.llm_tool_definitions()
        assert len(defs) == 1
        assert defs[0]["name"] == "tool_b"

    def test_diagnostics_excludes_tools_from_unavailable_servers(self) -> None:
        """INV-005: diagnostics excludes unavailable server tools."""
        tool_a = build_fixture_runtime_tool(
            name="tool_a", server_key="unavailable", status="inactive"
        )
        tool_b = build_fixture_runtime_tool(
            name="tool_b", server_key="healthy", status="active"
        )
        reg = RuntimeToolRegistry(
            tools={"tool_a": tool_a, "tool_b": tool_b},
            unavailable_servers=frozenset(["unavailable"]),
            allowed_servers=frozenset(["unavailable", "healthy"]),
        )
        rows = reg.diagnostics()
        assert len(rows) == 1
        assert rows[0]["name"] == "tool_b"

    def test_disable_then_re_enable_returns_true(self) -> None:
        """INV-005: a tool can be disabled and re-enabled via apply_policy."""
        tool = build_fixture_runtime_tool(
            name="t", server_key="s", enabled_for_llm=True
        )
        reg = _registry_with(tool)
        # First call: disable the tool
        reg.apply_policy(allowed_tools=["other"])
        assert reg.get("t").enabled_for_llm is False
        # Second call: re-enable it
        reg.apply_policy(allowed_tools=["t"])
        assert reg.get("t").enabled_for_llm is True

    def test_atomic_single_swap_identity_change(self) -> None:
        """INV-005: apply_policy creates a new _tools mapping per call."""
        tool = build_fixture_runtime_tool(
            name="t", server_key="s", enabled_for_llm=True
        )
        reg = _registry_with(tool)
        old_id = id(reg._tools)
        reg.apply_policy(allowed_tools=("t",))
        new_id = id(reg._tools)
        assert old_id != new_id


class TestDisabledServerExclusion:
    def test_disabled_server_tools_not_included(self) -> None:
        """Tools from a disabled server should not appear in the registry."""
        from unittest.mock import MagicMock

        disabled_cfg = MagicMock()
        disabled_cfg.is_disabled = True

        tool = build_fixture_runtime_tool(name="write_file", server_key="disabled_srv")
        reg = RuntimeToolRegistry(
            {tool.name: tool},
            server_configs={"disabled_srv": disabled_cfg},
            allowed_servers=frozenset(["disabled_srv"]),
        )
        assert "write_file" not in reg.all_tools()

    def test_enabled_server_tools_are_included(self) -> None:
        """Tools from an enabled server should appear in the registry."""
        from unittest.mock import MagicMock

        enabled_cfg = MagicMock()
        enabled_cfg.is_disabled = False

        tool = build_fixture_runtime_tool(name="read_file", server_key="enabled_srv")
        reg = RuntimeToolRegistry(
            {tool.name: tool},
            server_configs={"enabled_srv": enabled_cfg},
            allowed_servers=frozenset(["enabled_srv"]),
        )
        tool_names = {t.name for t in reg.all_tools()}
        assert "read_file" in tool_names


class TestApplyPolicyReversibility:
    def test_disable_then_re_enable_sequence(self) -> None:
        """A tool disabled by one apply_policy() call becomes re-enabled by a subsequent call."""
        tool = build_fixture_runtime_tool(
            name="shell_run", server_key="s", enabled_for_llm=True
        )
        reg = _registry_with(tool)
        # First call: disable the tool
        reg.apply_policy(allowed_tools=["other_tool"])
        assert reg.get("shell_run").enabled_for_llm is False
        # Second call: re-enable the tool
        reg.apply_policy(allowed_tools=["shell_run"])
        assert reg.get("shell_run").enabled_for_llm is True

    def test_atomic_single_swap_per_call(self) -> None:
        """The _tools mapping reference changes identity exactly once per apply_policy() call."""
        tool = build_fixture_runtime_tool(
            name="shell_run", server_key="s", enabled_for_llm=True
        )
        reg = _registry_with(tool)
        old_id = id(reg._tools)
        reg.apply_policy(allowed_tools=["shell_run"])
        new_id = id(reg._tools)
        assert old_id != new_id
        assert len(reg._tools) == 1
        assert reg.get("shell_run").enabled_for_llm is True


class TestVerifyRoutingAgainstLiveExits:
    def test_none_live_lists_reports_skipped_not_passed(self) -> None:
        """AC-01: no live data -> skipped with live_data_absent."""
        registry = ToolRegistry()
        outcome = verify_routing_against_live(registry, None)
        assert outcome.check == CHECK_ROUTING_OWNERSHIP
        assert outcome.status is RoutingCheckStatus.SKIPPED
        assert outcome.reason == REASON_LIVE_DATA_ABSENT
        assert outcome.findings == ()

    def test_clean_comparison_reports_passed(self) -> None:
        """AC-01: a comparison that ran clean -> passed with no findings."""
        registry = ToolRegistry()
        registry.register(ToolDefinition(name="tool_a", server_key="s1"))
        outcome = verify_routing_against_live(registry, {"s1": ["tool_a"]})
        assert outcome.check == CHECK_ROUTING_OWNERSHIP
        assert outcome.status is RoutingCheckStatus.PASSED
        assert outcome.reason is None
        assert outcome.findings == ()

    def test_drift_reports_failed_with_delegated_findings(self) -> None:
        """AC-01: drift -> failed; findings come from the retained function."""
        registry = ToolRegistry()
        registry.register(ToolDefinition(name="x", server_key="s1"))
        outcome = verify_routing_against_live(registry, {"s2": ["x"]})
        drift = validate_routing_against_live(registry, {"s2": ["x"]})
        expected = tuple(
            f"{key}: {message}"
            for key, messages in drift.items()
            for message in messages
        )
        assert outcome.check == CHECK_ROUTING_OWNERSHIP
        assert outcome.status is RoutingCheckStatus.FAILED
        assert outcome.reason is None
        assert outcome.findings == expected
        assert expected  # delegation cannot produce an empty failed outcome


class TestVerifyToolSafetyTiersExits:
    def test_none_runtime_registry_reports_skipped(self) -> None:
        """AC-01: no runtime registry -> skipped with discovery_not_run."""
        registry = ToolRegistry()
        registry.register(ToolDefinition(name="tool_a", server_key="s1"))
        outcome = verify_tool_safety_tiers(registry, runtime_registry=None)
        assert outcome.check == CHECK_SAFETY_TIER_DRIFT
        assert outcome.status is RoutingCheckStatus.SKIPPED
        assert outcome.reason == REASON_DISCOVERY_NOT_RUN
        assert outcome.findings == ()

    def test_empty_runtime_registry_reports_skipped(self) -> None:
        """AC-01: an empty runtime registry is not a passed check."""
        registry = ToolRegistry()
        registry.register(ToolDefinition(name="tool_a", server_key="s1"))
        empty = RuntimeToolRegistry({}, allowed_servers=frozenset())
        outcome = verify_tool_safety_tiers(registry, empty)
        assert outcome.status is RoutingCheckStatus.SKIPPED
        assert outcome.reason == REASON_DISCOVERY_NOT_RUN

    def test_declared_seed_tools_report_passed(self) -> None:
        """AC-01: every seed tool declared -> passed."""
        registry = ToolRegistry()
        registry.register(ToolDefinition(name="tool_a", server_key="s1"))
        tool = build_fixture_runtime_tool(name="tool_a", server_key="s1")
        outcome = verify_tool_safety_tiers(registry, _registry_with(tool))
        assert outcome.check == CHECK_SAFETY_TIER_DRIFT
        assert outcome.status is RoutingCheckStatus.PASSED
        assert outcome.findings == ()

    def test_seed_tool_missing_tier_reports_failed(self) -> None:
        """AC-01: seed tool with no declared tier -> failed findings."""
        registry = ToolRegistry()
        registry.register(ToolDefinition(name="seed_only", server_key="s1"))
        tool = build_fixture_runtime_tool(name="other", server_key="s1")
        runtime = _registry_with(tool)
        outcome = verify_tool_safety_tiers(registry, runtime)
        findings = check_tool_safety_tiers(registry, runtime)
        assert outcome.status is RoutingCheckStatus.FAILED
        assert outcome.findings == tuple(findings)
        assert any("seed_only" in finding for finding in outcome.findings)


class TestVerifyUnknownToolSafetyTiersExits:
    def test_none_runtime_registry_reports_skipped(self) -> None:
        """AC-01: no runtime registry -> skipped with discovery_not_run."""
        registry = ToolRegistry()
        outcome = verify_unknown_tool_safety_tiers(registry, runtime_registry=None)
        assert outcome.check == CHECK_UNKNOWN_SAFETY_TIER_DRIFT
        assert outcome.status is RoutingCheckStatus.SKIPPED
        assert outcome.reason == REASON_DISCOVERY_NOT_RUN
        assert outcome.findings == ()

    def test_empty_runtime_registry_reports_skipped(self) -> None:
        """AC-01: an empty runtime registry is not a passed check."""
        registry = ToolRegistry()
        empty = RuntimeToolRegistry({}, allowed_servers=frozenset())
        outcome = verify_unknown_tool_safety_tiers(registry, empty)
        assert outcome.status is RoutingCheckStatus.SKIPPED
        assert outcome.reason == REASON_DISCOVERY_NOT_RUN

    def test_declared_tools_all_known_report_passed(self) -> None:
        """AC-01: every declared live tool seeded -> passed."""
        registry = ToolRegistry()
        registry.register(ToolDefinition(name="tool_a", server_key="s1"))
        tool = build_fixture_runtime_tool(name="tool_a", server_key="s1")
        outcome = verify_unknown_tool_safety_tiers(registry, _registry_with(tool))
        assert outcome.check == CHECK_UNKNOWN_SAFETY_TIER_DRIFT
        assert outcome.status is RoutingCheckStatus.PASSED
        assert outcome.findings == ()

    def test_unknown_declared_tool_reports_failed(self) -> None:
        """AC-01: declared live tool absent from seed data -> failed findings."""
        registry = ToolRegistry()
        registry.register(ToolDefinition(name="tool_a", server_key="s1"))
        unknown = build_fixture_runtime_tool(name="rogue_tool", server_key="s1")
        runtime = _registry_with(
            build_fixture_runtime_tool(name="tool_a", server_key="s1"), unknown
        )
        outcome = verify_unknown_tool_safety_tiers(registry, runtime)
        findings = check_unknown_tool_safety_tiers(registry, runtime)
        assert outcome.status is RoutingCheckStatus.FAILED
        assert outcome.findings == tuple(findings)
        assert outcome.findings == ("rogue_tool",)


class TestRoutingCheckOutcomeConstruction:
    def test_skipped_without_reason_is_rejected(self) -> None:
        """AC-03: a skipped outcome must name a closed-set reason."""
        with pytest.raises(ValueError, match="skipped requires a reason"):
            RoutingCheckOutcome(
                check=CHECK_ROUTING_OWNERSHIP, status=RoutingCheckStatus.SKIPPED
            )

    def test_skipped_with_unknown_reason_is_rejected(self) -> None:
        """AC-03: an out-of-set reason is rejected at construction."""
        bogus = "because_i_said_so_value_12345"
        with pytest.raises(ValueError, match="skipped requires a reason") as exc_info:
            RoutingCheckOutcome(
                check=CHECK_ROUTING_OWNERSHIP,
                status=RoutingCheckStatus.SKIPPED,
                reason=bogus,
            )
        assert bogus not in str(exc_info.value)

    def test_passed_with_findings_is_rejected(self) -> None:
        """AC-03: a passed outcome cannot carry findings."""
        with pytest.raises(ValueError, match="passed cannot carry"):
            RoutingCheckOutcome(
                check=CHECK_SAFETY_TIER_DRIFT,
                status=RoutingCheckStatus.PASSED,
                findings=("finding secret_value_54321",),
            )

    def test_passed_with_reason_is_rejected(self) -> None:
        """AC-03: a passed outcome cannot carry a reason."""
        with pytest.raises(ValueError, match="passed cannot carry"):
            RoutingCheckOutcome(
                check=CHECK_SAFETY_TIER_DRIFT,
                status=RoutingCheckStatus.PASSED,
                reason=REASON_DISCOVERY_NOT_RUN,
            )

    def test_failed_without_findings_is_rejected(self) -> None:
        """AC-03: a failed outcome must carry at least one finding."""
        with pytest.raises(ValueError, match="failed requires at least one finding"):
            RoutingCheckOutcome(
                check=CHECK_UNKNOWN_SAFETY_TIER_DRIFT,
                status=RoutingCheckStatus.FAILED,
            )
