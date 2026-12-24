"""
tests/test_agent_cmd_context.py
Behavior-lock tests for _ContextMixin: _cmd_clear.
"""

from __future__ import annotations

from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from agent.commands.cmd_context import _ContextMixin
from agent.commands.command_defs_list import _COMMANDS
from agent.commands.registry import CommandRegistry
from agent.context import RuntimeStats
from agent.output_port import CliOutputPort
from agent.reduction_state import ReductionState
from agent.repl import completion_command_names
from agent.services.context_view import _build_budget
from agent.services.context_view import budget_breakdown as _budget_breakdown
from shared.types import LLMMessage

# ── Test harness ──────────────────────────────────────────────────────────────


class _FakeCmd(_ContextMixin):
    def __init__(self, ctx: Any) -> None:
        self._ctx = ctx


def _make_ctx() -> MagicMock:
    ctx = MagicMock()
    # Real RuntimeStats: the reset now delegates to reset_session(), which a
    # MagicMock attribute would silently no-op.
    ctx.stats = RuntimeStats(stat_turns=3, stat_tool_calls=5, stat_tool_errors=1)
    ctx.conv.plan_mode = False
    ctx.conv.system_prompt_name = "default"
    ctx.conv.system_prompt_content = "You are helpful."
    ctx.conv.history = []
    ctx.conv.reduction = ReductionState()
    ctx.conv.last_assembly = None
    ctx.session.session_id = 1
    ctx.services_required.hist_mgr = None
    ctx.services_required.llm = None
    ctx.cfg.llm.context_protected_tokens = 8000
    ctx.cfg.llm.context_high_watermark = 0.8
    ctx.cfg.llm.context_low_watermark = 0.6
    ctx.cfg.llm.tokenize_url = ""
    ctx.cfg.tool.allowed_tools = ("git_diff",)
    return ctx


def _user_msg(content: str = "hello") -> dict:
    return {"role": "user", "content": content}


def _assistant_msg(content: str = "world") -> dict:
    return {"role": "assistant", "content": content}


def _system_msg(content: str = "sys") -> dict:
    return {"role": "system", "content": content}


def _injected_msg() -> dict:
    return {"role": "user", "content": "[memory]", "_memory_injected": True}


def _ephemeral_msg() -> dict:
    return {"role": "system", "content": "[mode hint]", "_ephemeral": True}


# ── _cmd_clear ────────────────────────────────────────────────────────────────


def _service_patch(clear_new: Any) -> Any:
    service = MagicMock()
    service.clear_new = clear_new
    return patch(
        "agent.services.conversation_service.SessionTransitionService.for_context",
        return_value=service,
    )


class TestCmdClear:
    async def test_clear_keeps_system_message(self) -> None:
        ctx = _make_ctx()
        ctx.conv.history = [_system_msg(), _user_msg(), _assistant_msg()]
        cmd = _FakeCmd(ctx)
        await cmd._cmd_clear()
        assert ctx.conv.history == [_system_msg()]

    async def test_clear_resets_stats(self) -> None:
        ctx = _make_ctx()
        ctx.conv.history = [_system_msg()]
        ctx.stats.stat_turns = 5
        ctx.stats.stat_tool_calls = 10
        cmd = _FakeCmd(ctx)
        await cmd._cmd_clear()
        assert ctx.stats.stat_turns == 0
        assert ctx.stats.stat_tool_calls == 0

    async def test_clear_new_goes_through_the_transition_service(
        self, capsys: Any
    ) -> None:
        ctx = _make_ctx()
        ctx.conv.history = [_system_msg()]
        cmd = _FakeCmd(ctx)
        clear_new = AsyncMock(return_value=2)
        with _service_patch(clear_new):
            await cmd._cmd_clear("new")
        clear_new.assert_awaited_once_with()
        ctx.session.start.assert_not_called()
        assert "New session" in capsys.readouterr().out

    async def test_clear_message_says_in_memory_and_that_saved_rows_remain(
        self, capsys: Any
    ) -> None:
        ctx = _make_ctx()
        ctx.conv.history = [_system_msg(), _user_msg()]
        cmd = _FakeCmd(ctx)
        await cmd._cmd_clear()
        out = capsys.readouterr().out
        assert "In-memory conversation history cleared" in out
        assert "Saved messages and long-term Memory are unchanged" in out
        assert "/session load" in out
        ctx.session.delete_session.assert_not_called()

    async def test_clear_new_message_says_in_memory_and_that_saved_rows_remain(
        self, capsys: Any
    ) -> None:
        ctx = _make_ctx()
        ctx.conv.history = [_system_msg(), _user_msg()]
        cmd = _FakeCmd(ctx)
        with _service_patch(AsyncMock(return_value=2)):
            await cmd._cmd_clear("new")
        out = capsys.readouterr().out
        assert "In-memory conversation history cleared" in out
        assert "saved messages remain in the database" in out

    async def test_clear_new_refused_during_a_turn_is_reported_without_success(
        self, capsys: Any
    ) -> None:
        from agent.services.session_transition import SessionTransitionRefusedError

        ctx = _make_ctx()
        cmd = _FakeCmd(ctx)
        refusal = AsyncMock(
            side_effect=SessionTransitionRefusedError("A turn is running.")
        )
        with _service_patch(refusal):
            await cmd._cmd_clear("new")
        out = capsys.readouterr().out
        assert "A turn is running." in out
        assert "cleared" not in out

    def test_clear_handler_is_a_coroutine_declared_async(self) -> None:
        import inspect

        clear_def = next(c for c in _COMMANDS if c.name == "/clear")
        assert clear_def.is_async is True
        assert inspect.iscoroutinefunction(_FakeCmd._cmd_clear)


# ── removed command rejection ─────────────────────────────────────────────────
#
# Locks in REQ-001/REQ-002/REQ-003/REQ-005: the removed slash commands
# (/diff, /system, /audit, /workflow) route to nothing — they fail like any
# unknown command, have no handler to mutate state, and are absent from /help.


_REMOVED_COMMAND_NAMES: tuple[str, ...] = (
    "/diff",
    "/system",
    "/audit",
    "/workflow",
    "/history",
    "/undo",
)


def _registry_ctx() -> MagicMock:
    """Minimal context: enough for the integrity check and _cmd_help rendering."""
    ctx = MagicMock()
    ctx.cfg.tool.tool_definitions = []
    ctx.cfg.llm.llm_url = "http://localhost/v1"
    return ctx


@pytest.mark.parametrize("removed_name", _REMOVED_COMMAND_NAMES)
def test_removed_names_absent_from_command_defs(removed_name: str) -> None:
    names = {cmd.name for cmd in _COMMANDS}
    assert removed_name not in names


@pytest.mark.asyncio
@pytest.mark.parametrize("removed_name", _REMOVED_COMMAND_NAMES)
async def test_removed_names_dispatch_fails_like_unknown(removed_name: str) -> None:
    registry = CommandRegistry(_registry_ctx(), None)
    assert await registry.dispatch(removed_name) is False


@pytest.mark.asyncio
@pytest.mark.parametrize("removed_name", _REMOVED_COMMAND_NAMES)
async def test_removed_names_dispatch_changes_no_state(removed_name: str) -> None:
    ctx = _registry_ctx()
    out = MagicMock()
    registry = CommandRegistry(ctx, out)
    ctx.reset_mock()
    out.reset_mock()

    assert await registry.dispatch(removed_name) is False
    assert await registry.dispatch(f"{removed_name} some argument") is False

    # No handler ran: the context was neither read through a service nor written, and
    # nothing was printed (the Unknown-command hint belongs to the REPL input loop).
    assert ctx.mock_calls == []
    assert out.mock_calls == []


@pytest.mark.parametrize("removed_name", _REMOVED_COMMAND_NAMES)
def test_removed_names_absent_from_completion(removed_name: str) -> None:
    assert removed_name not in completion_command_names()


@pytest.mark.parametrize("removed_name", _REMOVED_COMMAND_NAMES)
def test_removed_names_absent_from_help(capsys: Any, removed_name: str) -> None:
    registry = CommandRegistry(_registry_ctx(), CliOutputPort())
    registry._cmd_help()
    out = capsys.readouterr().out
    assert removed_name not in out


# ── _budget_breakdown ─────────────────────────────────────────────────────────


class TestBudgetBreakdown:
    def test_budget_breakdown_counts_system(self) -> None:
        messages: list[LLMMessage] = [{"role": "system", "content": "hello"}]
        result = _budget_breakdown(messages)
        assert result.system == 5

    def test_budget_breakdown_counts_tool(self) -> None:
        messages: list[LLMMessage] = [{"role": "tool", "content": "result"}]
        result = _budget_breakdown(messages)
        assert result.tool_messages == 6

    def test_budget_breakdown_counts_assistant(self) -> None:
        messages: list[LLMMessage] = [{"role": "assistant", "content": "answer"}]
        result = _budget_breakdown(messages)
        assert result.history == 6

    def test_budget_breakdown_counts_tool_calls(self) -> None:
        messages: list[LLMMessage] = [
            {
                "role": "assistant",
                "content": "",
                "tool_calls": [
                    {
                        "id": "t1",
                        "type": "function",
                        "function": {"name": "f", "arguments": "{}"},
                    }
                ],
            }
        ]
        result = _budget_breakdown(messages)
        assert result.tool_messages > 0

    def test_budget_breakdown_counts_user_as_history(self) -> None:
        messages: list[LLMMessage] = [{"role": "user", "content": "question"}]
        result = _budget_breakdown(messages)
        assert result.history == 8


# ── _token_breakdown ──────────────────────────────────────────────────────────


class TestTokenBreakdown:
    """Equivalence guard for _token_breakdown's category-aware ratio arithmetic.

    Pins today's token counts for a representative mixed message list. Tied to the
    current RATIO_TEXT/RATIO_TOOL_CALL/RATIO_SYSTEM values (4.0/2.5/3.5) — if those
    ratios are intentionally retuned in the future, update these expected values
    rather than treating a failure here as a regression.
    """

    def test_token_breakdown_representative_mix(self) -> None:
        messages: list[LLMMessage] = [
            {
                "role": "system",
                "content": "You are a helpful assistant that writes concise code.",
            },
            {
                "role": "user",
                "content": "Please read the config file and summarize it.",
            },
            {
                "role": "assistant",
                "content": "Sure, let me check.",
                "tool_calls": [
                    {
                        "id": "call_1",
                        "type": "function",
                        "function": {
                            "name": "read_file",
                            "arguments": '{"path": "config.yaml"}',
                        },
                    }
                ],
            },
            {"role": "tool", "content": "key: value\nother_key: other_value\n"},
            {
                "role": "assistant",
                "content": "The config file defines two keys: key and other_key.",
            },
        ]
        result = _build_budget(messages, token_is_exact=False)
        assert result.token_system == 15
        assert result.token_history == 28
        assert result.token_tool_messages == 50


# ── collect_context_state ─────────────────────────────────────────────────────


class TestCollectContextState:
    def test_collect_context_state_returns_context_state_view(self) -> None:
        from agent.services.context_view import collect_context_state
        from agent.services.models import ContextStateView

        ctx = _make_ctx()
        ctx.conv.history = [_system_msg("sys")]
        hist_mgr = MagicMock()
        hist_mgr.count_chars.return_value = 3
        hist_mgr.stat_compress_count = 0
        hist_mgr.count_tokens.return_value = None
        ctx.services_required.hist_mgr = hist_mgr
        result = collect_context_state(ctx)
        assert isinstance(result, ContextStateView)
        assert result.total_chars == 3
        assert result.n_msgs == 1

    def test_collect_context_state_with_hist_mgr(self) -> None:
        from agent.services.context_view import collect_context_state

        ctx = _make_ctx()
        ctx.conv.history = [_system_msg("sys")]
        hist_mgr = MagicMock()
        hist_mgr.count_chars.return_value = 100
        hist_mgr.stat_compress_count = 5
        hist_mgr.count_tokens.return_value = 25
        ctx.services_required.hist_mgr = hist_mgr
        result = collect_context_state(ctx)
        assert result.total_chars == 100

    def test_collect_context_state_no_hist_mgr_raises(self) -> None:
        from agent.services.context_view import collect_context_state
        from agent.services.exceptions import ContextStateBuildError

        ctx = _make_ctx()
        ctx.services_required.hist_mgr = None
        with pytest.raises(ContextStateBuildError, match="hist_mgr"):
            collect_context_state(ctx)

    def test_collect_context_state_carries_the_repository_context_line(self) -> None:
        """The row 30 field is the only path that carries the aggregate string to the handler,
        so this case pins the pass-through row 14 deferred to row 30's cycle."""
        from agent.services.context_view import collect_context_state

        ctx = _make_ctx()
        ctx.conv.history = [_system_msg("sys")]
        hist_mgr = MagicMock()
        hist_mgr.count_chars.return_value = 0
        hist_mgr.stat_compress_count = 0
        hist_mgr.count_tokens.return_value = None
        ctx.services_required.hist_mgr = hist_mgr
        ctx.cfg.repository_context.repository_context_enabled = False
        result = collect_context_state(ctx)
        assert result.repo_status == "disabled"


# ── _cmd_context ──────────────────────────────────────────────────────────────


class TestCmdContext:
    def _add_hist_mgr(self, ctx: MagicMock, n_chars: int = 10) -> None:
        hist_mgr = MagicMock()
        hist_mgr.count_chars.return_value = n_chars
        hist_mgr.stat_compress_count = 0
        hist_mgr.count_tokens.return_value = None
        ctx.services_required.hist_mgr = hist_mgr

    def test_cmd_context_prints_state(self, capsys: Any) -> None:
        ctx = _make_ctx()
        ctx.conv.history = [_system_msg("system prompt")]
        self._add_hist_mgr(ctx)
        cmd = _FakeCmd(ctx)
        cmd._cmd_context()
        out = capsys.readouterr().out
        assert "Messages" in out

    def test_cmd_context_prints_the_repository_context_line(self, capsys: Any) -> None:
        """The handler prints the aggregate string it receives through the state view, so the
        line carries the formatter form and nothing else (REQ-004)."""
        ctx = _make_ctx()
        ctx.conv.history = [_system_msg("system prompt")]
        self._add_hist_mgr(ctx)
        ctx.cfg.repository_context.repository_context_enabled = False
        cmd = _FakeCmd(ctx)
        cmd._cmd_context()
        out = capsys.readouterr().out
        line = next(line for line in out.splitlines() if "Repo context" in line)
        assert line.split(": ", 1)[1] == "disabled"

    def test_cmd_context_prints_breakdown(self, capsys: Any) -> None:
        ctx = _make_ctx()
        ctx.conv.history = [
            _system_msg("sys"),
            _user_msg("user msg"),
            {"role": "tool", "content": "tool result"},
        ]
        self._add_hist_mgr(ctx)
        cmd = _FakeCmd(ctx)
        cmd._cmd_context()
        out = capsys.readouterr().out
        assert "Budget breakdown" in out
        assert "system" in out
        assert "history" in out

    def _value_line(self, out: str, label: str) -> str:
        """Return the printed line for a write_kv label, including the aligned key column."""
        return next(
            line for line in out.splitlines() if line.lstrip().startswith(label)
        )

    def test_cmd_context_prints_reserve_and_margin_lines(self, capsys: Any) -> None:
        ctx = _make_ctx()
        ctx.cfg.llm.llm_context_window_tokens = 8192
        ctx.cfg.llm.llm_response_reserve_tokens = 1638
        ctx.cfg.llm.llm_safety_margin_tokens = 410
        ctx.conv.history = [_system_msg("sys"), _user_msg("hello")]
        self._add_hist_mgr(ctx)
        cmd = _FakeCmd(ctx)
        cmd._cmd_context()
        out = capsys.readouterr().out
        # The values are the ones the view resolved, printed after the percentage lines.
        assert self._value_line(out, "Reserve").split(": ", 1)[1] == "1,638"
        assert self._value_line(out, "Margin").split(": ", 1)[1] == "410"

    def test_reserve_and_margin_print_the_empty_form_when_not_resolved(
        self, capsys: Any
    ) -> None:
        ctx = _make_ctx()
        ctx.conv.history = [_system_msg("sys")]
        self._add_hist_mgr(ctx)
        cmd = _FakeCmd(ctx)
        cmd._cmd_context()
        out = capsys.readouterr().out
        # The view reports None for a value nothing was resolved for, so the line keeps the
        # empty form instead of reading as a zero-size budget.
        assert self._value_line(out, "Reserve").split(": ", 1)[1] == "not resolved"
        assert self._value_line(out, "Margin").split(": ", 1)[1] == "not resolved"

    def test_percentage_lines_are_unchanged_by_the_new_lines(self, capsys: Any) -> None:
        ctx = _make_ctx()
        ctx.cfg.llm.llm_context_window_tokens = 8192
        ctx.conv.history = [_system_msg("sys"), _user_msg("hello")]
        self._add_hist_mgr(ctx)
        cmd = _FakeCmd(ctx)
        cmd._cmd_context()
        out = capsys.readouterr().out
        lines = out.splitlines()
        pct_lines = [line for line in lines if " chars (" in line]
        assert len(pct_lines) == 3, pct_lines
        # The percentage rows come from the breakdown, so the new lines do not change them, and
        # the label column width they use is the existing one the new lines follow: two spaces of
        # indent plus the 14-wide category column.
        assert all(len(line.split(": ", 1)[0]) == 16 for line in pct_lines), pct_lines
        assert lines.index(self._value_line(out, "Reserve")) > lines.index(
            pct_lines[-1]
        )

    def test_an_estimate_derived_percentage_stays_distinguishable_from_an_exact_count(
        self, capsys: Any
    ) -> None:
        ctx = _make_ctx()
        ctx.cfg.llm.llm_context_window_tokens = 8192
        ctx.cfg.llm.tokenize_url = ""
        ctx.conv.history = [_system_msg("sys"), _user_msg("hello")]
        self._add_hist_mgr(ctx)
        cmd = _FakeCmd(ctx)
        cmd._cmd_context()
        out = capsys.readouterr().out
        assert "category-aware estimate" in out

        ctx.stats.stat_input_tokens = 100
        cmd._cmd_context()
        exact = capsys.readouterr().out
        assert "LLM usage" in exact
        assert "category-aware estimate" not in exact

    def test_reserve_and_margin_lines_carry_counts_only(self, capsys: Any) -> None:
        ctx = _make_ctx()
        ctx.cfg.llm.llm_context_window_tokens = 8192
        ctx.cfg.llm.llm_response_reserve_tokens = 1638
        ctx.cfg.llm.llm_safety_margin_tokens = 410
        ctx.conv.history = [_system_msg("episodic content"), _user_msg("hello")]
        self._add_hist_mgr(ctx)
        cmd = _FakeCmd(ctx)
        cmd._cmd_context()
        out = capsys.readouterr().out
        for label in ("Reserve", "Margin"):
            value = self._value_line(out, label).split(": ", 1)[1]
            assert value.replace(",", "").isdigit(), value
            assert "episodic content" not in value

    def test_cmd_context_prints_the_budget_settings(self, capsys: Any) -> None:
        ctx = _make_ctx()
        ctx.conv.history = [_system_msg("sys")]
        hist_mgr = MagicMock()
        hist_mgr.count_chars.return_value = 100
        hist_mgr.stat_compress_count = 0
        hist_mgr.count_tokens.return_value = 25
        ctx.services_required.hist_mgr = hist_mgr
        cmd = _FakeCmd(ctx)
        cmd._cmd_context()
        out = capsys.readouterr().out
        assert "high 80% / low 60%" in out
        assert "Protected tokens" in out
