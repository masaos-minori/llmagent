"""tests/agent/commands/test_cmd_config_stats.py

Same-named companion module for scripts/agent/commands/cmd_config_stats.py
(testgap001 REQ-003): it imports `_ConfigStatsMixin` and `StatsViewModel`
directly and pins the stats output shape through the module's public entry
points — the ViewModel field mapping in `_collect_stats`, the guarded memory
counter read, and the `/stats` print block (label alignment, the partial-
completion hint branch, the memory-degradation lines, the Repository Context
aggregate line, and the token formatting) — so a rename or local behavior change
is caught at the module itself, not only through
`tests/agent/commands/test_agent_cmd_config.py`.

Marker: characterization. The pins record observed output shape.

All fixtures are tmp-safe: no live service is wired and no production config is
read.
"""

from __future__ import annotations

import dataclasses
from typing import Any
from unittest.mock import MagicMock

import pytest
from agent.commands.cmd_config_stats import (
    StatsViewModel,
    _ConfigStatsMixin,
    _memory_counters,
)
from agent.commands.mixin_base import MixinBase
from agent.memory.services import MemoryCounters
from agent.output_port import CliOutputPort

from tests.agent._config_test_defaults import reload_fixture_config

pytestmark = pytest.mark.characterization


class _StatsCmd(_ConfigStatsMixin):
    """Minimal host for the stats mixin: a ctx and the real CLI output port."""

    def __init__(self, ctx: Any) -> None:
        self._ctx = ctx
        self._out = CliOutputPort()


def _make_ctx(**config_overrides: Any) -> MagicMock:
    """A stats ctx with startup-built config and plain numeric stat fields."""
    ctx = MagicMock()
    ctx.cfg = reload_fixture_config(**config_overrides)
    ctx.session.session_id = "test-session"
    ctx.stats.stat_turns = 5
    ctx.stats.stat_tool_calls = 10
    ctx.stats.stat_tool_errors = 2
    ctx.stats.stat_input_tokens = 1000
    ctx.stats.stat_output_tokens = 500
    ctx.stats.stat_partial_completions = 0
    ctx.conv.plan_mode = False
    for name in ("llm", "memory", "hist_mgr", "tools", "rag"):
        setattr(ctx.services_required, name, None)
    return ctx


def _make_llm_svc() -> MagicMock:
    llm = MagicMock()
    llm.stat_reconnects = 2
    llm.stat_heartbeat_timeouts = 3
    llm.stat_parse_errors = 5
    return llm


def _make_memory_svc(counters: MemoryCounters) -> MagicMock:
    memory = MagicMock()
    memory.get_counters = lambda: counters
    return memory


class TestModuleSurface:
    """The stats module's public constructs."""

    def test_mixin_derives_from_mixin_base(self) -> None:
        assert issubclass(_ConfigStatsMixin, MixinBase)

    def test_stats_view_model_fields_and_defaults(self) -> None:
        vm = StatsViewModel(
            session_id="s",
            turns=1,
            tool_calls=2,
            tool_errors=3,
            llm_reconnects=4,
            llm_heartbeat_timeouts=5,
            llm_partial_completions=6,
            llm_parse_errors=7,
            compress_count=8,
            fallback_truncate_count=9,
        )
        assert vm.memory_mode is None
        assert vm.memory_circuit_open is False
        assert vm.memory_fts_fallback_count == 0
        assert vm.memory_embed_skip_count == 0
        assert vm.input_tokens is None
        assert vm.output_tokens is None
        # The view model is a frozen dataclass: assignment is refused at runtime.
        with pytest.raises(dataclasses.FrozenInstanceError):
            setattr(vm, "turns", 0)


class TestCollectStats:
    """`_collect_stats` maps ctx and services into the typed ViewModel."""

    def test_plain_ctx_fields_map_through(self) -> None:
        vm = _StatsCmd(_make_ctx())._collect_stats()
        assert vm.session_id == "test-session"
        assert vm.turns == 5
        assert vm.tool_calls == 10
        assert vm.tool_errors == 2
        assert vm.input_tokens == 1000
        assert vm.output_tokens == 500

    def test_absent_session_id_maps_to_none_wording(self) -> None:
        ctx = _make_ctx()
        ctx.session.session_id = None
        assert _StatsCmd(ctx)._collect_stats().session_id == "none"

    def test_absent_services_default_llm_and_history_counts_to_zero(self) -> None:
        vm = _StatsCmd(_make_ctx())._collect_stats()
        assert vm.llm_reconnects == 0
        assert vm.llm_heartbeat_timeouts == 0
        assert vm.llm_parse_errors == 0
        assert vm.compress_count == 0
        assert vm.fallback_truncate_count == 0
        assert vm.memory_mode is None
        assert vm.memory_circuit_open is False

    def test_llm_service_counts_are_carried(self) -> None:
        ctx = _make_ctx()
        ctx.services_required.llm = _make_llm_svc()
        vm = _StatsCmd(ctx)._collect_stats()
        assert vm.llm_reconnects == 2
        assert vm.llm_heartbeat_timeouts == 3
        assert vm.llm_parse_errors == 5

    def test_memory_counters_are_carried(self) -> None:
        ctx = _make_ctx()
        counters = MemoryCounters(
            mode="hybrid",
            circuit_open=False,
            fts_fallback_count=2,
            embed_skip_count=1,
        )
        ctx.services_required.memory = _make_memory_svc(counters)
        vm = _StatsCmd(ctx)._collect_stats()
        assert vm.memory_mode == "hybrid"
        assert vm.memory_fts_fallback_count == 2
        assert vm.memory_embed_skip_count == 1


class TestMemoryCounterGuard:
    """A failing or foreign counter read never breaks /stats."""

    def test_absent_memory_service_returns_none(self) -> None:
        assert _memory_counters(_make_ctx()) is None

    def test_raising_counter_read_is_swallowed(self) -> None:
        ctx = _make_ctx()
        memory = MagicMock()
        memory.get_counters = MagicMock(side_effect=RuntimeError("counter down"))
        ctx.services_required.memory = memory
        assert _memory_counters(ctx) is None

    def test_foreign_counter_type_is_treated_as_absent(self) -> None:
        ctx = _make_ctx()
        memory = MagicMock()
        ctx.services_required.memory = memory  # get_counters returns a MagicMock
        assert _memory_counters(ctx) is None
        assert _StatsCmd(ctx)._collect_stats().memory_mode is None


class TestCmdStatsOutput:
    """The `/stats` print block: labels, branches, and formatting."""

    def _run(self, capsys: Any, ctx: Any) -> str:
        _StatsCmd(ctx)._cmd_stats()
        return str(capsys.readouterr().out)

    def test_core_rows_and_alignment(self, capsys: Any) -> None:
        ctx = _make_ctx()
        ctx.services_required.llm = _make_llm_svc()
        out = self._run(capsys, ctx)
        assert out.startswith("Session statistics:")
        assert "  Session ID    : test-session" in out
        assert "  Turns         : 5" in out
        assert "  Tool calls    : 10" in out
        assert "  Tool errors   : 2" in out
        assert "  LLM reconnects: 2" in out
        assert "  HB timeouts   : 3" in out
        assert "  Parse errors  : 5" in out
        assert "  Compress      : 0" in out
        assert "  Fallback trunc: 0" in out

    def test_partial_completion_hint_branches(self, capsys: Any) -> None:
        ctx = _make_ctx()
        assert "  Partial compl : 0" in self._run(capsys, ctx)
        ctx.stats.stat_partial_completions = 4
        out = self._run(capsys, ctx)
        assert "  Partial compl : 4  (stored in session_diagnostics)" in out

    def test_token_formatting_commas_and_none(self, capsys: Any) -> None:
        ctx = _make_ctx()
        ctx.stats.stat_input_tokens = 1234567
        ctx.stats.stat_output_tokens = None
        out = self._run(capsys, ctx)
        assert "  Input tokens  : 1,234,567" in out
        assert "  Output tokens : N/A" in out

    def test_memory_lines_degradation_branches(self, capsys: Any) -> None:
        ctx = _make_ctx()
        counters = MemoryCounters(
            mode="hybrid",
            circuit_open=True,
            fts_fallback_count=2,
            embed_skip_count=1,
        )
        ctx.services_required.memory = _make_memory_svc(counters)
        out = self._run(capsys, ctx)
        assert "  Memory mode   : hybrid" in out
        assert "  Memory embed  : CIRCUIT OPEN [DEGRADED]" in out
        assert "  Embed skips   : 1" in out

        counters = MemoryCounters(
            mode="fts_only",
            circuit_open=False,
            fts_fallback_count=3,
            embed_skip_count=0,
        )
        ctx.services_required.memory = _make_memory_svc(counters)
        out = self._run(capsys, ctx)
        assert "  Memory embed  : fts_only x3 [degraded]" in out
        assert "CIRCUIT OPEN" not in out

    def test_no_memory_service_prints_no_memory_lines(self, capsys: Any) -> None:
        out = self._run(capsys, _make_ctx())
        assert "Memory mode" not in out
        assert "Embed skips" not in out

    def test_repo_context_line_is_aggregate_only(self, capsys: Any) -> None:
        out = self._run(capsys, _make_ctx())
        assert "  Repo context  : disabled" in out  # fixture keeps the section disabled
        assert "  Hint          : Run /session rag-consistency" in out
