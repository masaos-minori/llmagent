"""tests/test_cmd_context_refactor.py
Unit tests for _ContextMixin._print_token_line extracted helper.
"""

from __future__ import annotations

import dataclasses
from typing import Any, cast
from unittest.mock import MagicMock, patch

from agent.commands.cmd_context import _ContextMixin, _token_source_label
from agent.repository_context import RepositoryContextSnapshot, SnapshotSourceEntry
from agent.services.context_view import (
    collect_context_state,
    format_repository_context_status,
)
from agent.services.models import ContextBudget, ContextStateView


class _CtxMixin(_ContextMixin):
    def __init__(self, ctx: Any) -> None:
        self._ctx = ctx


def _make_state(
    *,
    token_is_exact: bool = False,
    token_estimate: int = 1000,
    section_tokens: dict[str, int] | None = None,
    removed: dict[str, int] | None = None,
    tokenize_configured: bool = False,
) -> ContextStateView:
    """Build a minimal ContextStateView for _print_token_line."""
    return ContextStateView(
        total_chars=0,
        high_watermark=0.8,
        low_watermark=0.6,
        protected_tokens=4000,
        covered_rows=0,
        section_tokens=section_tokens or {},
        removed=removed or {},
        n_msgs=0,
        sys_preview="",
        compress_count=0,
        token_is_exact=token_is_exact,
        token_estimate=token_estimate,
        tokenize_configured=tokenize_configured,
        git_branch=None,
        git_commit=None,
        breakdown=cast("ContextBudget", {}),
    )


def _make_ctx_mock() -> Any:
    """Build a minimal AgentContext mock (unused after refactor but kept for _CtxMixin)."""
    ctx = MagicMock()
    ctx.conv.history = []
    return ctx


class TestTokenSourceLabel:
    def test_exact_returns_llm_usage(self) -> None:
        assert _token_source_label(True, False) == "LLM usage"

    def test_tokenize_configured_returns_label(self) -> None:
        assert _token_source_label(False, True) == "/tokenize (next turn)"

    def test_fallback_returns_chars4(self) -> None:
        assert _token_source_label(False, False) == "category-aware estimate"


class TestPrintTokenLine:
    def test_estimate_is_labelled(self, capsys: Any) -> None:
        mixin = _CtxMixin(_make_ctx_mock())
        mixin._print_token_line(_make_state(token_estimate=1000))
        out = capsys.readouterr().out
        assert "Token estimate" in out
        assert "1,000" in out

    def test_exact_token_shows_token_count_label(self, capsys: Any) -> None:
        mixin = _CtxMixin(_make_ctx_mock())
        state = _make_state(token_is_exact=True, token_estimate=500)
        mixin._print_token_line(state)
        out = capsys.readouterr().out
        assert "Token count  " in out
        assert "LLM usage" in out

    def test_no_hist_mgr_uses_chars_fallback(self, capsys: Any) -> None:
        mixin = _CtxMixin(_make_ctx_mock())
        # chars=400 // 4 = 100 (calculated by caller; pass pre-computed estimate)
        state = _make_state(token_estimate=100)
        mixin._print_token_line(state)
        out = capsys.readouterr().out
        assert "100" in out

    def test_tokenize_url_configured_uses_tokenize_label(self, capsys: Any) -> None:
        mixin = _CtxMixin(_make_ctx_mock())
        state = _make_state(tokenize_configured=True, token_estimate=250)
        mixin._print_token_line(state)
        out = capsys.readouterr().out
        assert "/tokenize" in out


class TestPrintAssemblyReport:
    def test_without_an_assembly_says_so(self, capsys: Any) -> None:
        mixin = _CtxMixin(_make_ctx_mock())
        mixin._print_assembly_report(_make_state())
        assert "none assembled yet" in capsys.readouterr().out

    def test_prints_section_tokens_and_removals(self, capsys: Any) -> None:
        mixin = _CtxMixin(_make_ctx_mock())
        state = _make_state(
            section_tokens={"earlier_turns": 1200}, removed={"memory_entries": 3}
        )
        mixin._print_assembly_report(state)
        out = capsys.readouterr().out
        assert "earlier_turns" in out
        assert "1,200" in out
        assert "memory_entries" in out


class TestFormatRepositoryContextStatus:
    """Row 14's formatter case: aggregate counts only, never a path or content (REQ-004)."""

    def _ctx(self, *, enabled: bool) -> Any:
        ctx = _make_ctx_mock()
        ctx.cfg.repository_context.repository_context_enabled = enabled
        return ctx

    def test_disabled_section_reports_disabled(self) -> None:
        ctx = self._ctx(enabled=False)
        ctx.repository_context = None
        assert format_repository_context_status(ctx) == "disabled"

    def test_enabled_before_the_first_turn_reports_the_empty_form(self) -> None:
        ctx = self._ctx(enabled=True)
        ctx.repository_context = None
        assert format_repository_context_status(ctx) == "enabled (not loaded)"

    def test_loaded_snapshot_reports_counts_and_sizes_only(self) -> None:
        ctx = self._ctx(enabled=True)
        ctx.repository_context = RepositoryContextSnapshot(
            sources=(
                SnapshotSourceEntry(
                    path="docs/private-note.md",
                    authority="canonical",
                    content="token-shaped content",
                    content_hash="h",
                ),
            ),
            source_count=1,
            aggregate_size=120,
        )
        out = format_repository_context_status(ctx)
        assert out == "enabled (sources=1, chars=120)"
        assert "private-note.md" not in out
        assert "token-shaped" not in out


# ── ContextBudget display fields ──────────────────────────────────────────────


class TestContextBudgetDisplayFields:
    def test_new_fields_are_populated_when_supplied(self) -> None:
        budget = ContextBudget(
            system=120,
            history=400,
            tool_messages=80,
            token_reserve=3200,
            token_margin=800,
            percentages={"conversation_history": 12},
        )
        assert budget.token_reserve == 3200
        assert budget.token_margin == 800
        assert budget.percentages == {"conversation_history": 12}

    def test_new_fields_default_so_existing_construction_sites_keep_working(
        self,
    ) -> None:
        # `context_view.budget_breakdown()` constructs the model without the new fields,
        # so each one needs a default.
        budget = ContextBudget(system=120, history=400, tool_messages=80)
        assert budget.token_reserve is None
        assert budget.token_margin is None
        assert budget.percentages == {}

    def test_field_order_and_shape_are_counts_only(self) -> None:
        # The existing character fields keep their position, and no field holds text.
        assert [f.name for f in dataclasses.fields(ContextBudget)] == [
            "system",
            "history",
            "tool_messages",
            "token_system",
            "token_history",
            "token_tool_messages",
            "token_reserve",
            "token_margin",
            "percentages",
        ]


# ── collect_context_state() effective budget values ────────────────────────────


class TestCollectContextStateBudgetView:
    """Row 17: the view reports reserve, margin and percentages from effective values."""

    _WINDOW = 1000

    def _ctx(self, *, token_input: int | None = None) -> Any:
        ctx = _make_ctx_mock()
        ctx.cfg.llm.context_protected_tokens = 0
        ctx.cfg.llm.context_token_limit = 0
        ctx.cfg.llm.tokenize_url = ""
        ctx.cfg.llm.llm_context_window_tokens = self._WINDOW
        ctx.cfg.llm.llm_response_reserve_tokens = 3200
        ctx.cfg.llm.llm_safety_margin_tokens = 800
        # Fixed lengths make the estimate counts deterministic: 100, 100 and 50.
        ctx.conv.history = [
            {"role": "system", "content": "s" * 350},
            {"role": "user", "content": "u" * 400},
            {"role": "tool", "content": "t" * 200},
        ]
        hist_mgr = MagicMock()
        hist_mgr.count_chars.return_value = 950
        hist_mgr.stat_compress_count = 0
        hist_mgr.stat_fallback_truncate_count = 0
        hist_mgr.count_tokens.return_value = None
        ctx.services_required.hist_mgr = hist_mgr
        ctx.services_required.memory = None
        ctx.stats.stat_input_tokens = token_input
        ctx.stats.stat_partial_completions = 0
        ctx.repository_context = None
        return ctx

    def _state(self, ctx: Any, **kwargs: Any) -> ContextStateView:
        with patch(
            "agent.services.context_view.get_repo_info",
            return_value=MagicMock(success=False, data=None),
        ):
            return collect_context_state(ctx, **kwargs)

    def test_estimate_path_renders_reserve_margin_and_percentages(self) -> None:
        state = self._state(self._ctx())
        breakdown = state.breakdown
        assert breakdown.token_reserve == 3200
        assert breakdown.token_margin == 800
        assert breakdown.percentages == {
            "system": 10,
            "history": 10,
            "tool_messages": 5,
        }
        # Each percentage is the category share of the effective window.
        assert breakdown.token_system == 100
        assert breakdown.token_history == 100
        assert breakdown.token_tool_messages == 50

    def test_estimate_percentages_are_distinguishable_from_exact_counts(self) -> None:
        # An exact count carries no per-category numbers here, so the exactness flag on the
        # state is what separates an estimate from an exact percentage (UNK-05).
        state = self._state(self._ctx(token_input=500))
        assert state.token_is_exact is True
        assert state.breakdown.percentages == {}
        assert state.breakdown.token_system is None
        assert state.breakdown.token_reserve == 3200

    def test_caller_values_take_priority_over_the_snapshot(self) -> None:
        state = self._state(
            self._ctx(),
            window=500,
            reserve=1600,
            margin=400,
        )
        assert state.breakdown.token_reserve == 1600
        assert state.breakdown.token_margin == 400
        assert state.breakdown.percentages == {
            "system": 20,
            "history": 20,
            "tool_messages": 10,
        }

    def test_unresolved_values_are_reported_as_none_not_zero(self) -> None:
        ctx = self._ctx()
        ctx.cfg.llm.llm_context_window_tokens = None
        ctx.cfg.llm.llm_response_reserve_tokens = None
        ctx.cfg.llm.llm_safety_margin_tokens = None
        state = self._state(ctx)
        assert state.breakdown.token_reserve is None
        assert state.breakdown.token_margin is None
        assert state.breakdown.percentages == {}
