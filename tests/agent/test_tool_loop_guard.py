"""tests/test_tool_loop_guard.py
Unit tests for agent/tool_loop_guard.py — ToolLoopGuard.
"""

from __future__ import annotations

import asyncio
import dataclasses
import logging
import threading
from typing import Any, Literal, cast
from unittest.mock import MagicMock, patch

import orjson
import pytest
from agent.config_builders import build_agent_config
from agent.config_dataclasses import AgentConfig
from agent.tool_loop_guard import UNAVAILABLE_REPEAT_HINT, ToolLoopGuard, TurnLoopState
from shared.mcp_health import McpServerHealthRegistry, McpServerHealthState
from shared.runtime_tool import build_runtime_tool
from shared.runtime_tool_registry import RuntimeToolRegistry
from shared.transport_dto import DynamicAvailabilityHint, ToolCallResult

from tests.agent._config_test_defaults import (
    PERMISSIVE_ALLOWED_ROOT,
    SHIPPED_DB_PATH_KEYS,
)


def _cfg(**overrides: Any) -> AgentConfig:
    """Build an AgentConfig for tool_loop_guard.py unit tests.

    This intentionally bypasses ProductionConfigValidator (patched below):
    these tests construct a deliberately empty allowed_tools/tool_safety_tiers/
    approval_risk_rules config, which is a different concern from whether the
    resulting config would be accepted as production-ready.
    """
    defaults: dict = {
        "context_protected_tokens": 8000,
        "llm_retry_base_delay": 1.0,
        "serial_tool_calls": False,
        "tool_result_max_llm_tokens": 4000,
        "masked_fields": [],
        "allowed_tools": [],
        "tool_definitions": [],
        "tool_safety_tiers": {},
        "approval_risk_rules": {},
        "approval_protected_paths": [],
        "approval_github_allowed_repos": [],
        "approval_high_risk_branches": [],
        "approval_shell_safe_prefixes": [],
        "approval_resource_keys": {"path_keys": [], "branch_keys": []},
        "allowed_root": PERMISSIVE_ALLOWED_ROOT,
        "tool_dedup_max_repeats": 3,
        "tool_cycle_detect_window": 2,
        "tool_error_retry_max": 1,
        "tool_error_max_consecutive": 3,
        # memory_embed_enabled now defaults to True; memory_embed_url must be non-empty
        # to satisfy MemoryConfig.__post_init__'s cross-field validation.
        "memory_embed_url": "http://127.0.0.1:9999",
        # build_agent_config() resolves the typed DB configuration from the mapping, so the fixture supplies the mirrored path keys.
        **SHIPPED_DB_PATH_KEYS,
        "mcp_servers": {
            "dummy": {
                "transport": "http",
                "url": "http://127.0.0.1:9999",
                "auth_token": "test-token",
            }
        },
    }
    defaults.update(overrides)
    with patch("agent.config_builders.ProductionConfigValidator") as mock_validator:
        mock_validator.return_value.validate.return_value.errors = []
        mock_validator.return_value.validate.return_value.warnings = []
        return build_agent_config(defaults)


def _make_ctx(cfg: AgentConfig | None = None) -> MagicMock:
    ctx = MagicMock()
    ctx.cfg = cfg or _cfg()
    ctx.conv = MagicMock()
    ctx.conv.history = []
    return ctx


def _state() -> TurnLoopState:
    return TurnLoopState()


def _msg(*tool_names: str) -> Any:
    return {
        "tool_calls": [
            {"function": {"name": name, "arguments": "{}"}} for name in tool_names
        ]
    }


class TestCheckCycle:
    def test_window_zero_disabled(self) -> None:
        cfg = _cfg(tool_cycle_detect_window=0)
        ctx = _make_ctx(cfg)
        guard = ToolLoopGuard(ctx)
        assert guard.check_cycle([], _msg("read_text_file")) is None
        assert len(ctx.conv.history) == 0

    def test_no_cycle_returns_none(self) -> None:
        ctx = _make_ctx()
        guard = ToolLoopGuard(ctx)
        fingerprints: list[str] = ["aaa", "bbb"]
        msg = _msg("read_text_file")
        result = guard.check_cycle(fingerprints, msg)
        assert result is None
        assert len(fingerprints) == 3
        assert len(ctx.conv.history) == 0

    def test_cycle_detected_stores_in_diagnostic_only(self) -> None:
        """Cycle detection must store hint in diagnostics; history must not be modified."""
        ctx = _make_ctx()
        guard = ToolLoopGuard(ctx)
        msg = _msg("write_file")
        fingerprints: list[str] = []
        guard.check_cycle(fingerprints, msg)
        guard.check_cycle(fingerprints, msg)
        result = guard.check_cycle(fingerprints, msg)
        assert result is not None
        assert "Cyclic" in result
        assert len(ctx.conv.history) == 0
        ctx.diagnostics.save.assert_called_once()
        call_args = ctx.diagnostics.save.call_args
        assert call_args[0][1] == "guard_hint"

    def test_cycle_below_threshold_returns_none(self) -> None:
        cfg = _cfg(tool_cycle_detect_window=3)
        ctx = _make_ctx(cfg)
        guard = ToolLoopGuard(ctx)
        msg = _msg("read_text_file")
        fingerprints: list[str] = ["fp1", "fp1"]
        assert guard.check_cycle(fingerprints, msg) is None


class TestCheckDedup:
    def test_window_zero_disabled_by_default(self) -> None:
        ctx = _make_ctx()
        guard = ToolLoopGuard(ctx)
        seen: dict[str, int] = {}
        assert guard.check_dedup(seen, _msg("tool_a", "tool_a")) is None

    def test_first_call_not_blocked(self) -> None:
        ctx = _make_ctx()
        guard = ToolLoopGuard(ctx)
        seen: dict[str, int] = {}
        result = guard.check_dedup(seen, _msg("write_file"))
        assert result is None

    def test_repeat_calls_blocked_at_threshold(self) -> None:
        cfg = _cfg(tool_dedup_max_repeats=2)
        ctx = _make_ctx(cfg)
        guard = ToolLoopGuard(ctx)
        seen: dict[str, int] = {}
        msg = _msg("write_file")
        guard.check_dedup(seen, msg)
        result = guard.check_dedup(seen, msg)
        assert result is not None
        assert "Repeated" in result

    def test_hint_stored_in_diagnostic_on_block(self) -> None:
        """Dedup guard must store hint in diagnostics; history must not be modified."""
        cfg = _cfg(tool_dedup_max_repeats=2)
        ctx = _make_ctx(cfg)
        guard = ToolLoopGuard(ctx)
        seen: dict[str, int] = {}
        guard.check_dedup(seen, _msg("write_file"))
        result = guard.check_dedup(seen, _msg("write_file"))
        assert result is not None
        assert len(ctx.conv.history) == 0
        ctx.diagnostics.save.assert_called_once()
        call_args = ctx.diagnostics.save.call_args
        assert call_args[0][1] == "guard_hint"

    def test_zero_repeats_disables_dedup_and_leaves_seen_empty(self) -> None:
        """REQ-001: tool_dedup_max_repeats <= 0 disables dedup. check_dedup
        returns None without touching seen_calls, mirroring the sibling guards.
        The production validator forbids <= 0, so assign the field directly to
        exercise the guard's defensive disable path on a real ToolConfig."""
        ctx = _make_ctx()
        ctx.cfg.tool.tool_dedup_max_repeats = 0
        guard = ToolLoopGuard(ctx)
        seen: dict[str, int] = {}
        result = guard.check_dedup(seen, _msg("tool_a", "tool_a"))
        assert result is None
        assert seen == {}

    def test_negative_repeats_disables_dedup(self) -> None:
        """A negative limit also disables dedup (returns None, seen_calls empty)."""
        ctx = _make_ctx()
        ctx.cfg.tool.tool_dedup_max_repeats = -1
        guard = ToolLoopGuard(ctx)
        seen: dict[str, int] = {}
        result = guard.check_dedup(seen, _msg("tool_a"))
        assert result is None
        assert seen == {}


class TestCheckRetry:
    def test_retry_max_zero_disabled(self) -> None:
        cfg = _cfg(tool_error_retry_max=0)
        ctx = _make_ctx(cfg)
        guard = ToolLoopGuard(ctx)
        assert guard.check_retry(set(), _msg("write_file")) is None

    def test_not_in_failed_set_returns_none(self) -> None:
        ctx = _make_ctx()
        guard = ToolLoopGuard(ctx)
        result = guard.check_retry(set(), _msg("write_file"))
        assert result is None

    def test_retry_of_failed_call_blocked(self) -> None:
        from shared.tool_executor_helpers import tool_hash_key

        ctx = _make_ctx()
        guard = ToolLoopGuard(ctx)
        failed: set[str] = {tool_hash_key("write_file", {})}
        result = guard.check_retry(failed, _msg("write_file"))
        assert result is not None
        assert "Repeated failed" in result

    def test_invalid_json_args_handles_gracefully(self) -> None:
        ctx = _make_ctx()
        guard = ToolLoopGuard(ctx)
        msg = {
            "tool_calls": [
                {
                    "function": {
                        "name": "write_file",
                        "arguments": "not valid json",
                    }
                }
            ]
        }
        result = guard.check_retry(set(), cast("Any", msg))
        assert result is None

    def test_failed_call_tracking_no_collision_across_tools(self) -> None:
        """Verify that failed-call tracking does not collide across different tools."""
        from shared.tool_executor_helpers import tool_hash_key

        ctx = _make_ctx()
        guard = ToolLoopGuard(ctx)

        # Track failure for write_file only (empty args matching _msg pattern)
        failed_calls: set[str] = {tool_hash_key("write_file", {})}

        # read_file with identical empty args should NOT be blocked
        msg_read = _msg("read_file")
        result_read = guard.check_retry(failed_calls, msg_read)
        assert result_read is None

        # write_file with identical empty args SHOULD be blocked
        msg_write = _msg("write_file")
        result_write = guard.check_retry(failed_calls, msg_write)
        assert result_write is not None
        assert "Repeated failed" in result_write


class TestCheckAll:
    def test_runs_in_order_and_stops_on_first_hit(self) -> None:
        ctx = _make_ctx()
        guard = ToolLoopGuard(ctx)
        state = _state()
        msg = _msg("write_file")
        result = guard.check_all(
            state.seen_calls, state.round_fingerprints, [], state.failed_calls, msg
        )
        assert result is None

    def test_cycle_checked_before_dedup(self) -> None:
        ctx = _make_ctx()
        guard = ToolLoopGuard(ctx)
        state = _state()
        msg = _msg("write_file")
        guard.check_all(
            state.seen_calls, state.round_fingerprints, [], state.failed_calls, msg
        )
        guard.check_all(
            state.seen_calls, state.round_fingerprints, [], state.failed_calls, msg
        )
        r3 = guard.check_all(
            state.seen_calls, state.round_fingerprints, [], state.failed_calls, msg
        )
        assert r3 is not None
        assert "Cyclic" in r3


class TestUpdateErrors:
    def test_all_failed_increments(self) -> None:
        result = ToolLoopGuard.update_errors(0, 3, 3)
        assert result == 1

    def test_partial_failure_maintains_count(self) -> None:
        result = ToolLoopGuard.update_errors(5, 1, 3)
        assert result == 5

    def test_zero_tool_calls_no_increment(self) -> None:
        result = ToolLoopGuard.update_errors(0, 0, 0)
        assert result == 1

    def test_no_errors_resets_even_with_prior_errors(self) -> None:
        result = ToolLoopGuard.update_errors(2, 0, 3)
        assert result == 0


class TestCheckErrorLimit:
    def test_limit_zero_disabled(self) -> None:
        cfg = _cfg(tool_error_max_consecutive=0)
        ctx = _make_ctx(cfg)
        guard = ToolLoopGuard(ctx)
        assert guard.check_error_limit(10) is None

    def test_below_limit_returns_none(self) -> None:
        ctx = _make_ctx()
        guard = ToolLoopGuard(ctx)
        assert guard.check_error_limit(2) is None

    def test_at_limit_returns_exit_message(self) -> None:
        ctx = _make_ctx()
        guard = ToolLoopGuard(ctx)
        result = guard.check_error_limit(3)
        assert result is not None
        assert "consecutive" in result.lower()

    def test_above_limit_also_triggers(self) -> None:
        ctx = _make_ctx()
        guard = ToolLoopGuard(ctx)
        assert guard.check_error_limit(5) is not None


class TestCheckRetryNoAutoRetryOutcome:
    """filemcp003 REQ-008 / AC-3: a NO_AUTO_RETRY_OUTCOMES member blocks automatic
    retry independent of the declared retry policy."""

    def test_recorded_outcome_blocks_retry_without_the_failed_set(self) -> None:
        from shared.write_outcome import APPLIED_AUDIT_FAILED

        ctx = _make_ctx()
        guard = ToolLoopGuard(ctx)
        guard.record_no_auto_retry("write_file", {}, APPLIED_AUDIT_FAILED)

        result = guard.check_retry(set(), _msg("write_file"))

        assert result is not None
        assert "no-auto-retry" in result

    def test_outcome_overrides_a_policy_retryable_tool(self) -> None:
        """A policy-retryable tool still blocks: the set lookup runs regardless
        of the declared policy, and the call was never recorded as failed."""
        from shared.write_outcome import OUTCOME_UNKNOWN

        ctx = _make_ctx()
        guard = ToolLoopGuard(ctx)
        guard.record_no_auto_retry("write_file", {"path": "a"}, OUTCOME_UNKNOWN)
        assert (
            guard.check_retry(
                set(),
                cast(
                    "Any",
                    {
                        "tool_calls": [
                            {
                                "function": {
                                    "name": "write_file",
                                    "arguments": '{"path":"a"}',
                                }
                            }
                        ]
                    },
                ),
            )
            is not None
        )

    def test_outcome_outside_the_set_keeps_current_behavior(self) -> None:
        """AC-4: a confirmed non-application is safe to replay, so it records nothing."""
        from shared.write_outcome import CONFIRMED_NOT_APPLIED

        ctx = _make_ctx()
        guard = ToolLoopGuard(ctx)
        guard.record_no_auto_retry("write_file", {}, CONFIRMED_NOT_APPLIED)

        assert guard.check_retry(set(), _msg("write_file")) is None

    def test_no_classified_outcome_keeps_current_behavior(self) -> None:
        ctx = _make_ctx()
        guard = ToolLoopGuard(ctx)
        guard.record_no_auto_retry("write_file", {}, "")

        assert guard.check_retry(set(), _msg("write_file")) is None

    def test_blocked_retry_records_the_no_auto_retry_hint(self) -> None:
        from agent.tool_loop_guard import NO_AUTO_RETRY_HINT
        from shared.write_outcome import APPLIED_AUDIT_FAILED

        ctx = _make_ctx()
        ctx.diagnostics = MagicMock()
        saved = []
        ctx.diagnostics.save = lambda *a: saved.append(orjson.loads(a[2]))
        guard = ToolLoopGuard(ctx)
        guard.record_no_auto_retry("write_file", {}, APPLIED_AUDIT_FAILED)

        assert guard.check_retry(set(), _msg("write_file")) is not None
        assert any(
            d.get("guard_type") == "retry" and d.get("hint") == NO_AUTO_RETRY_HINT
            for d in saved
        )


class TestCanonicalKeyConsistency:
    def test_same_args_different_json_order_produce_same_key(self) -> None:
        """check_dedup and check_retry agree even when JSON key order differs."""
        key1 = ToolLoopGuard._canonical_key(
            "write_file", '{"path": "a", "content": "b"}'
        )
        key2 = ToolLoopGuard._canonical_key(
            "write_file", '{"content": "b", "path": "a"}'
        )
        assert key1 == key2

    def test_different_args_produce_different_key(self) -> None:
        key1 = ToolLoopGuard._canonical_key("write_file", '{"path": "a"}')
        key2 = ToolLoopGuard._canonical_key("write_file", '{"path": "b"}')
        assert key1 != key2

    def test_invalid_json_falls_back_to_empty_dict(self) -> None:
        from shared.tool_executor_helpers import tool_hash_key

        key = ToolLoopGuard._canonical_key("write_file", "INVALID_JSON")
        expected = tool_hash_key("write_file", {})
        assert key == expected


class TestUpdateErrorsPartialFailure:
    def test_all_failed_increments(self) -> None:
        assert ToolLoopGuard.update_errors(2, 3, 3) == 3

    def test_all_succeeded_resets(self) -> None:
        assert ToolLoopGuard.update_errors(2, 0, 3) == 0

    def test_partial_failure_maintains_count(self) -> None:
        assert ToolLoopGuard.update_errors(2, 1, 3) == 2


class TestCheckRetryHint:
    def test_check_retry_diagnostics_uses_retry_hint(self) -> None:
        """check_retry stores RETRY_HINT (not DEDUP_HINT) in diagnostics."""
        from agent.tool_loop_guard import RETRY_HINT, ToolLoopGuard

        ctx = _make_ctx()
        ctx.diagnostics = MagicMock()
        saved = []
        ctx.diagnostics.save = lambda *a: saved.append(orjson.loads(a[2]))

        from shared.tool_executor_helpers import tool_hash_key

        key = tool_hash_key("write_file", {"path": "a"})
        failed_calls = {key}
        message: dict = {
            "role": "assistant",
            "tool_calls": [
                {"function": {"name": "write_file", "arguments": '{"path":"a"}'}}
            ],
        }
        guard = ToolLoopGuard(ctx)
        result = guard.check_retry(failed_calls, cast("Any", message))
        assert result is not None
        assert any(d.get("hint") == RETRY_HINT for d in saved)


class TestReportEffectiveState:
    def test_report_effective_state_on_off(self) -> None:
        """report_effective_state() reflects the configured on/off state (REQ-001)."""
        # Both guards enabled. build_agent_config does not map
        # tool_empty_result_max_repeats, so set it directly on the ToolConfig.
        cfg = _cfg()
        cfg.tool.tool_empty_result_max_repeats = 1
        guard = ToolLoopGuard(_make_ctx(cfg))
        state = guard.report_effective_state()
        assert "retry_suppression=on(" in state
        assert "empty_result_detection=on(" in state

        # Empty-result detection disabled (default); retry suppression still on.
        guard_off = ToolLoopGuard(_make_ctx(_cfg()))
        state_off = guard_off.report_effective_state()
        assert "retry_suppression=on(" in state_off
        assert "empty_result_detection=off(" in state_off

    def test_report_effective_state_emits_once_per_process(self) -> None:
        """Construction emits the startup diagnostic exactly once per process (REQ-002)."""
        import agent.tool_loop_guard as tlg

        # Reset the module flag so the emit path runs for this test.
        tlg._STARTUP_REPORTED = False
        with patch.object(tlg, "logger", MagicMock()) as mock_logger:
            ToolLoopGuard(_make_ctx(_cfg()))
            ToolLoopGuard(_make_ctx(_cfg()))
        # __init__ logs via logger.info/warning (child mocks); exactly one emit
        # happens before the module flag suppresses the second.
        assert mock_logger.info.call_count + mock_logger.warning.call_count == 1

    def test_report_effective_state_logger_unavailable_does_not_raise(self) -> None:
        """An unavailable logger must not fail construction (REQ-003)."""
        import agent.tool_loop_guard as tlg

        tlg._STARTUP_REPORTED = False

        class _RaisingLogger:
            def info(self, *args: object, **kwargs: object) -> None:
                raise RuntimeError("logger down")

            def warning(self, *args: object, **kwargs: object) -> None:
                raise RuntimeError("logger down")

        with patch.object(tlg, "logger", _RaisingLogger()):
            # Must not propagate.
            ToolLoopGuard(_make_ctx(_cfg()))

    def test_defaults_unchanged(self) -> None:
        """Defaults unchanged: retry suppression ON, empty-result detection OFF (REQ-004)."""
        from agent.config_dataclasses import ToolConfig

        cfg = ToolConfig()
        assert cfg.tool_error_retry_max == 1
        assert cfg.tool_empty_result_max_repeats == 0
        assert cfg.tool_unavailable_repeat_max_repeats == 0


class TestNonRecordingScanIsEquivalentToTheCheck:
    @staticmethod
    def _guard(limit: int, counts: dict[str, int]) -> tuple[ToolLoopGuard, MagicMock]:
        ctx = _make_ctx()
        ctx.cfg.tool.tool_empty_result_max_repeats = limit
        ctx.diagnostics = MagicMock()
        guard = ToolLoopGuard(ctx)
        guard._empty_result_counts.update(counts)
        return guard, ctx

    def test_scan_returns_the_tripping_pair_and_writes_nothing(self) -> None:
        guard, ctx = self._guard(2, {"a": 1, "b": 2, "c": 3})

        assert guard.scan_empty_result_repeat() == ("b", 2)
        ctx.diagnostics.save.assert_not_called()

    def test_scan_returns_none_below_the_threshold(self) -> None:
        guard, _ = self._guard(3, {"a": 2})

        assert guard.scan_empty_result_repeat() is None

    def test_check_still_logs_writes_one_hint_and_returns_the_same_text(
        self, caplog
    ) -> None:
        guard, ctx = self._guard(2, {"a": 2})

        with caplog.at_level("WARNING", logger="agent.tool_loop_guard"):
            text = guard.check_empty_result_repeat({"role": "assistant"})

        assert text == "Repeated empty result from 'a' detected."
        assert "Empty result repeat detected: 'a' (2 times)" in caplog.text
        ctx.diagnostics.save.assert_called_once()
        kind = ctx.diagnostics.save.call_args.args[1]
        payload = orjson.loads(ctx.diagnostics.save.call_args.args[2])
        assert kind == "guard_hint"
        assert payload["guard_type"] == "empty_result_repeat"
        assert (payload["tool_name"], payload["repeat_count"]) == ("a", 2)

    def test_check_returns_none_and_writes_nothing_without_a_trip(self) -> None:
        guard, ctx = self._guard(2, {"a": 1})

        assert guard.check_empty_result_repeat({"role": "assistant"}) is None
        ctx.diagnostics.save.assert_not_called()


class TestDisabledOptionIsInert:
    def test_scan_and_check_are_inert_when_the_option_is_off(self) -> None:
        ctx = _make_ctx()
        ctx.cfg.tool.tool_empty_result_max_repeats = 0
        ctx.diagnostics = MagicMock()
        guard = ToolLoopGuard(ctx)
        guard._empty_result_counts["a"] = 99

        assert guard.scan_empty_result_repeat() is None
        assert guard.check_empty_result_repeat({"role": "assistant"}) is None
        ctx.diagnostics.save.assert_not_called()


def _hinted_result(
    server_key: str,
    reason: Literal["server_unavailable", "half_open_trial_in_progress"] = (
        "server_unavailable"
    ),
) -> ToolCallResult:
    """Genuine ToolCallResult carrying a dynamic availability hint."""
    circuit_state = (
        McpServerHealthState.UNAVAILABLE
        if reason == "server_unavailable"
        else McpServerHealthState.HALF_OPEN
    )
    return ToolCallResult(
        output="",
        is_error=True,
        request_id="",
        server_key=server_key,
        source="mcp",
        error_type="transport",
        availability_hint=DynamicAvailabilityHint(
            reason=reason,
            circuit_state=circuit_state,
            retry_after_seconds=5 if reason == "server_unavailable" else None,
        ),
    )


def _plain_result(server_key: str) -> ToolCallResult:
    """Genuine unhinted success ToolCallResult (recovery-path fixture)."""
    return ToolCallResult(
        output="ok",
        is_error=False,
        request_id="",
        server_key=server_key,
        source="mcp",
        error_type="",
    )


class TestUnavailableRepeat:
    @staticmethod
    def _guard(limit: int) -> tuple[ToolLoopGuard, MagicMock]:
        ctx = _make_ctx()
        ctx.cfg.tool.tool_unavailable_repeat_max_repeats = limit
        ctx.diagnostics = MagicMock()
        return ToolLoopGuard(ctx), ctx

    def test_counting_fires_at_bound_and_saves_one_hint(self) -> None:
        guard, ctx = self._guard(2)
        guard.observe_availability(_hinted_result("srv"))
        assert guard.scan_unavailable_repeat() is None

        text = guard.check_unavailable_repeat()
        assert text is None  # one count is below the bound

        guard.observe_availability(_hinted_result("srv"))
        text = guard.check_unavailable_repeat()
        assert text == "Repeated unavailability from server 'srv' detected."
        ctx.diagnostics.save.assert_called_once()
        kind = ctx.diagnostics.save.call_args.args[1]
        payload = orjson.loads(ctx.diagnostics.save.call_args.args[2])
        assert kind == "guard_hint"
        assert payload["guard_type"] == "unavailable_repeat"
        assert (payload["server_key"], payload["repeat_count"]) == ("srv", 2)
        # The emitted hint is the fixed module constant: server-supplied free
        # text can never enter this channel.
        assert payload["hint"] == UNAVAILABLE_REPEAT_HINT

    def test_unhinted_result_clears_the_accumulated_count(self) -> None:
        """Models HALF_OPEN trial success = recovery (AC-3)."""
        guard, _ = self._guard(3)
        guard.observe_availability(_hinted_result("srv"))
        guard.observe_availability(_hinted_result("srv"))
        guard.observe_availability(_plain_result("srv"))
        assert guard._unavailable_counts["srv"] == 0

        guard.observe_availability(_hinted_result("srv"))
        assert guard.scan_unavailable_repeat() is None
        assert guard._unavailable_counts["srv"] == 1

    def test_limit_zero_disables_regardless_of_counts(self) -> None:
        guard, ctx = self._guard(0)
        for _ in range(5):
            guard.observe_availability(_hinted_result("srv"))
        assert guard.scan_unavailable_repeat() is None
        assert guard.check_unavailable_repeat() is None
        ctx.diagnostics.save.assert_not_called()

    def test_counts_are_scoped_per_server_key(self) -> None:
        guard, ctx = self._guard(2)
        guard.observe_availability(_hinted_result("srv_a"))
        guard.observe_availability(_hinted_result("srv_b"))
        assert guard.scan_unavailable_repeat() is None

        guard.observe_availability(_hinted_result("srv_b"))
        text = guard.check_unavailable_repeat()
        assert text == "Repeated unavailability from server 'srv_b' detected."
        assert guard._unavailable_counts["srv_a"] == 1
        assert guard._unavailable_counts["srv_b"] == 2

    def test_half_open_hint_counts_toward_the_bound(self) -> None:
        guard, _ = self._guard(2)
        guard.observe_availability(_hinted_result("srv", "half_open_trial_in_progress"))
        assert guard.scan_unavailable_repeat() is None
        guard.observe_availability(_hinted_result("srv"))
        hit = guard.scan_unavailable_repeat()
        assert hit == ("srv", 2)


class TestGuardsToggleIndependently:
    """REQ-005: each repeat guard is armed only by its own threshold knob."""

    @staticmethod
    def _guard(empty_limit: int, unavail_limit: int) -> tuple[ToolLoopGuard, MagicMock]:
        ctx = _make_ctx()
        ctx.cfg.tool.tool_empty_result_max_repeats = empty_limit
        ctx.cfg.tool.tool_unavailable_repeat_max_repeats = unavail_limit
        ctx.diagnostics = MagicMock()
        return ToolLoopGuard(ctx), ctx

    @pytest.mark.parametrize(
        ("empty_limit", "unavail_limit"),
        [(0, 0), (0, 2), (2, 0), (2, 2)],
    )
    def test_empty_and_unavailable_guards_toggle_independently(
        self, empty_limit: int, unavail_limit: int
    ) -> None:
        guard, _ = self._guard(empty_limit, unavail_limit)
        guard.record_tool_result("tool_a", "")
        guard.record_tool_result("tool_a", "")
        guard.observe_availability(_hinted_result("srv"))
        guard.observe_availability(_hinted_result("srv"))

        armed_empty = guard.scan_empty_result_repeat() is not None
        armed_unavailable = guard.scan_unavailable_repeat() is not None
        assert armed_empty is (empty_limit > 0)
        assert armed_unavailable is (unavail_limit > 0)


class TestUnavailableRepeatKnobWiring:
    """REQ-006: the new knob defaults to 0 and loads additively via the builder."""

    def test_new_knob_defaults_to_zero_and_accepts_override(self) -> None:
        assert _cfg().tool.tool_unavailable_repeat_max_repeats == 0
        cfg = _cfg(tool_unavailable_repeat_max_repeats=3)
        assert cfg.tool.tool_unavailable_repeat_max_repeats == 3


class TestStaticFieldImmutability:
    """REQ-007/AC-1: health transitions and availability hints never touch
    static registration data (RuntimeTool fields, LLM tool definitions)."""

    def test_registry_data_identical_across_health_transitions(self) -> None:
        tool_a = build_runtime_tool(
            "tool_a",
            "srv",
            is_write=False,
            requires_serial=False,
            resource_scope_kind="path",
            resource_scope_keys=cast("Any", ("path",)),
            policy_version="2.1",
            preview_capability="none",
            idempotency_required=False,
            reconciliation_policy="not_required",
            retry_policy="safe_read_retry",
            side_effect_class="read_only",
            agent_safety_tier="READ_ONLY",
            enabled_for_llm=True,
        )
        tool_b = build_runtime_tool(
            "tool_b",
            "srv",
            is_write=True,
            requires_serial=True,
            resource_scope_kind="path",
            resource_scope_keys=cast("Any", ("path",)),
            policy_version="2.1",
            preview_capability="none",
            idempotency_required=True,
            reconciliation_policy="local_state",
            retry_policy="never",
            side_effect_class="local_write",
            agent_safety_tier="WRITE_SAFE",
            enabled_for_llm=True,
        )
        registry = RuntimeToolRegistry(
            {tool_a.name: tool_a, tool_b.name: tool_b},
            allowed_servers=frozenset({"srv"}),
        )
        tool_snapshot = list(registry.all_tools())
        definition_snapshot = registry.llm_tool_definitions()
        assert definition_snapshot  # non-empty: both tools are LLM-visible

        ctx = _make_ctx()
        ctx.cfg.tool.tool_empty_result_max_repeats = 2
        guard = ToolLoopGuard(ctx)
        health = McpServerHealthRegistry(
            failure_threshold=2, half_open_cooldown_sec=0.0
        )

        # HEALTHY → DEGRADED → UNAVAILABLE → HALF_OPEN → HEALTHY, each
        # interleaved with an observe_availability call.
        health.record_failure("srv")
        assert health.get_state("srv") == McpServerHealthState.DEGRADED
        guard.observe_availability(_hinted_result("srv"))

        health.record_failure("srv")
        assert health.get_state("srv") == McpServerHealthState.UNAVAILABLE
        guard.observe_availability(_hinted_result("srv"))

        health.is_unavailable("srv")  # cooldown elapsed → HALF_OPEN trial window
        assert health.get_state("srv") == McpServerHealthState.HALF_OPEN
        guard.observe_availability(_hinted_result("srv", "half_open_trial_in_progress"))
        health.release_trial("srv")

        health.record_success("srv")
        assert health.get_state("srv") == McpServerHealthState.HEALTHY
        guard.observe_availability(_plain_result("srv"))

        # Field-level equality for every registered RuntimeTool.
        current = registry.all_tools()
        assert current == tool_snapshot
        for before, after in zip(tool_snapshot, current, strict=True):
            for field in dataclasses.fields(before):
                assert getattr(before, field.name) == getattr(after, field.name)
            assert before.enabled_for_llm is True

        # The LLM tool-definition mapping is unchanged.
        assert registry.llm_tool_definitions() == definition_snapshot


class TestSaveGuardHintContainment:
    """REQ-001/REQ-002: the guard-hint persist step contains a save() refusal instead
    of letting it escape the interactive LLM turn."""

    def test_persist_guard_hint_does_not_propagate_on_sensitive_refusal(
        self, caplog
    ) -> None:
        """A DiagnosticStore.save() sensitive-pattern refusal must not escape the persist step."""
        ctx = _make_ctx()
        ctx.diagnostics.save.side_effect = RuntimeError(
            "Sensitive information detected in diagnostic content without encryption enabled."
        )

        with caplog.at_level(logging.WARNING, logger="agent.tool_loop_guard"):
            ToolLoopGuard._persist_guard_hint_payload(
                ctx, {"guard_type": "dedup", "tool": "write_file"}
            )

        # REQ-001: no exception propagated; REQ-002: a warning was logged.
        assert any(r.levelno >= logging.WARNING for r in caplog.records)
        assert "kind=guard_hint" in caplog.text


class TestGuardHintDeferral:
    """REQ-001/REQ-006: defer_hints records guard-hint payloads at event time and
    flush_guard_hints persists them in order, off the event loop."""

    @staticmethod
    def _defer_guard(**cfg_overrides: object) -> tuple[MagicMock, ToolLoopGuard]:
        cfg = _cfg(**cfg_overrides)
        ctx = _make_ctx(cfg)
        ctx.diagnostics = MagicMock()
        guard = ToolLoopGuard(ctx, defer_hints=True)
        return ctx, guard

    @staticmethod
    def _payloads(ctx: MagicMock) -> list[dict]:
        return [orjson.loads(c.args[2]) for c in ctx.diagnostics.save.call_args_list]

    @staticmethod
    def _trip_dedup(guard: ToolLoopGuard) -> None:
        seen: dict[str, int] = {}
        guard.check_dedup(seen, _msg("write_file"))
        guard.check_dedup(seen, _msg("write_file"))

    async def test_deferred_hint_is_saved_only_on_flush(self) -> None:
        ctx, guard = self._defer_guard(tool_dedup_max_repeats=2)
        self._trip_dedup(guard)
        ctx.diagnostics.save.assert_not_called()

        await guard.flush_guard_hints()

        payloads = self._payloads(ctx)
        assert len(payloads) == 1
        assert payloads[0]["guard_type"] == "dedup"

    async def test_two_hints_flush_in_recorded_order(self) -> None:
        ctx, guard = self._defer_guard(tool_dedup_max_repeats=2)
        self._trip_dedup(guard)

        from shared.tool_executor_helpers import tool_hash_key

        key = tool_hash_key("write_file", {})
        guard.check_retry({key}, _msg("write_file"))

        ctx.diagnostics.save.assert_not_called()
        await guard.flush_guard_hints()
        assert [d["guard_type"] for d in self._payloads(ctx)] == ["dedup", "retry"]
        # A second flush finds nothing pending.
        await guard.flush_guard_hints()
        assert len(self._payloads(ctx)) == 2

    async def test_payload_timestamp_is_event_time(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        ctx, guard = self._defer_guard(tool_dedup_max_repeats=2)
        monkeypatch.setattr("agent.tool_loop_guard.now_iso_raw", lambda: "EVENT-TIME")
        self._trip_dedup(guard)
        monkeypatch.setattr("agent.tool_loop_guard.now_iso_raw", lambda: "FLUSH-TIME")

        await guard.flush_guard_hints()
        assert self._payloads(ctx)[0]["timestamp"] == "EVENT-TIME"

    async def test_flush_contains_save_failure_and_keeps_flushing(
        self, caplog: pytest.LogCaptureFixture, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        ctx, guard = self._defer_guard(tool_dedup_max_repeats=2)
        self._trip_dedup(guard)

        from shared.tool_executor_helpers import tool_hash_key

        key = tool_hash_key("write_file", {})
        guard.check_retry({key}, _msg("write_file"))

        calls = {"n": 0}

        def refusing_save(*a: object) -> None:
            calls["n"] += 1
            if calls["n"] == 1:
                raise RuntimeError(
                    "Sensitive information detected in diagnostic content"
                )

        ctx.diagnostics.save = refusing_save
        with caplog.at_level(logging.WARNING, logger="agent.tool_loop_guard"):
            await guard.flush_guard_hints()

        assert "kind=guard_hint" in caplog.text
        assert (
            calls["n"] == 2
        )  # the failure is contained; the remaining hint still flushes

    async def test_flush_with_nothing_pending_makes_no_thread_hop(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        _ctx, guard = self._defer_guard()
        hops = []

        async def spy(func, *args: object) -> object:
            hops.append(func)
            return func(*args)

        monkeypatch.setattr(asyncio, "to_thread", spy)
        await guard.flush_guard_hints()
        assert hops == []

    async def test_flush_blocks_only_the_worker_thread_not_the_loop(self) -> None:
        ctx, guard = self._defer_guard(tool_dedup_max_repeats=2)
        self._trip_dedup(guard)

        gate = threading.Event()

        def blocking_save(*a: object) -> None:
            gate.wait(timeout=5)

        ctx.diagnostics.save = blocking_save

        task = asyncio.create_task(guard.flush_guard_hints())
        fired = asyncio.Event()
        asyncio.get_running_loop().call_soon(fired.set)

        # The loop keeps running scheduled callbacks while the write blocks.
        await asyncio.wait_for(fired.wait(), timeout=2)
        assert not task.done()

        gate.set()
        await asyncio.wait_for(task, timeout=5)
