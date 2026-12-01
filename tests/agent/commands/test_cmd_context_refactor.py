"""tests/test_cmd_context_refactor.py
Unit tests for _ContextMixin._print_token_line extracted helper.
"""

from __future__ import annotations

from typing import Any
from unittest.mock import MagicMock

from agent.commands.cmd_context import _ContextMixin
from agent.commands.token_display import _token_source_label
from agent.repository_context import RepositoryContextSnapshot, SnapshotSourceEntry
from agent.services.context_view import format_repository_context_status
from agent.services.models import ContextStateView


class _CtxMixin(_ContextMixin):
    def __init__(self, ctx: Any) -> None:
        self._ctx = ctx  # type: ignore[assignment]


def _make_state(
    *,
    token_is_exact: bool = False,
    token_estimate: int = 1000,
    token_limit: int = 0,
    tokenize_configured: bool = False,
) -> ContextStateView:
    """Build a minimal ContextStateView for _print_token_line."""
    return ContextStateView(
        total_chars=0,
        compress_limit=0,
        n_msgs=0,
        sys_preview="",
        compress_count=0,
        token_is_exact=token_is_exact,
        token_estimate=token_estimate,
        token_limit=token_limit,
        tokenize_configured=tokenize_configured,
        mem_status="",
        git_branch=None,
        git_commit=None,
        breakdown={},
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
    def test_no_limit_prints_estimate(self, capsys: Any) -> None:
        mixin = _CtxMixin(_make_ctx_mock())
        state = _make_state(token_limit=0, token_estimate=1000)
        mixin._print_token_line(state)
        out = capsys.readouterr().out
        assert "Token estimate" in out
        # limit=disabled → no percentage shown
        assert "disabled" in out

    def test_with_limit_prints_percentage(self, capsys: Any) -> None:
        mixin = _CtxMixin(_make_ctx_mock())
        # token_estimate=1000; limit=8000 → 12%
        state = _make_state(token_limit=8000, token_estimate=1000)
        mixin._print_token_line(state)
        out = capsys.readouterr().out
        assert "limit=" in out
        assert "%" in out
        assert "[active]" in out

    def test_exact_token_shows_token_count_label(self, capsys: Any) -> None:
        mixin = _CtxMixin(_make_ctx_mock())
        state = _make_state(token_is_exact=True, token_estimate=500, token_limit=0)
        mixin._print_token_line(state)
        out = capsys.readouterr().out
        assert "Token count  " in out
        assert "LLM usage" in out

    def test_no_hist_mgr_uses_chars_fallback(self, capsys: Any) -> None:
        mixin = _CtxMixin(_make_ctx_mock())
        # chars=400 // 4 = 100 (calculated by caller; pass pre-computed estimate)
        state = _make_state(token_limit=0, token_estimate=100)
        mixin._print_token_line(state)
        out = capsys.readouterr().out
        assert "100" in out

    def test_tokenize_url_configured_uses_tokenize_label(self, capsys: Any) -> None:
        mixin = _CtxMixin(_make_ctx_mock())
        state = _make_state(tokenize_configured=True, token_estimate=250, token_limit=0)
        mixin._print_token_line(state)
        out = capsys.readouterr().out
        assert "/tokenize" in out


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
