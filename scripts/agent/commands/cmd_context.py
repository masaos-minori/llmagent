#!/usr/bin/env python3
"""scripts/agent/commands/cmd_context.py

Context and history mixin for CommandRegistry.

Provides _ContextMixin with:
  _cmd_context   — /context: runtime state and budget breakdown
  _cmd_clear     — /clear: reset in-memory conversation history and session stats
  _cmd_undo      — /undo: roll back the last turn
  _cmd_history   — /history: show recent messages
  _cmd_compact   — /compact: force immediate context compression

Data collection delegates to agent.services.context_view.
Undo logic delegates to agent.services.undo_service.
Clear/system logic delegates to agent.services.conversation_service.
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from agent.commands.command_defs_list import command_def
from agent.commands.mixin_base import MixinBase
from agent.commands.utils import parse_command_args, parse_int_arg
from agent.history import HistoryCompressionError
from agent.services.context_view import collect_context_state
from agent.services.conversation_service import clear_conversation
from agent.services.exceptions import ContextStateBuildError
from agent.turn_persistence import (
    ConversationPersistenceError,
    commit_compressed_history,
)

if TYPE_CHECKING:
    from agent.services.models import ContextStateView

logger = logging.getLogger(__name__)

CONTEXT_PREVIEW_LENGTH = 120


def _token_source_label(token_is_exact: bool, tokenize_configured: bool) -> str:
    """Return a human-readable label for the token count source."""
    if token_is_exact:
        return "LLM usage"
    if tokenize_configured:
        return "/tokenize (next turn)"
    return "category-aware estimate"


class _ContextMixin(MixinBase):
    """Context, history, and database slash-command handlers."""

    def _print_token_line(self, state: ContextStateView) -> None:
        """Print token count / estimate with source label and optional limit info."""
        token_estimate = state.token_estimate or 0
        token_limit = state.token_limit
        token_limit_str = f"{token_limit:,}" if token_limit > 0 else "disabled"
        token_label = "Token count  " if state.token_is_exact else "Token estimate"
        src = _token_source_label(state.token_is_exact, state.tokenize_configured)
        if token_limit > 0:
            token_pct = int(token_estimate * 100 / token_limit)
            token_value = f"{token_estimate:,} ({src}, limit={token_limit:,} [active] {token_pct}%)"
        else:
            token_value = f"{token_estimate:,} ({src})"
        self._out.write_kv(
            [
                (token_label, token_value),
                ("Token limit     ", token_limit_str),
            ]
        )

    def _print_budget_breakdown(self, state: ContextStateView, total_bd: int) -> None:
        """Print the per-category char shares, and token estimates when not exact."""
        breakdown = state.breakdown
        self._out.write("Budget breakdown:")
        for cat, n in [
            ("system", breakdown.system),
            ("history", breakdown.history),
            ("tool_messages", breakdown.tool_messages),
        ]:
            pct = n * 100 // total_bd
            self._out.write(f"  {cat:<14}: {n:>8,} chars ({pct:>3}%)")
        if not state.token_is_exact:
            ts = breakdown.token_system
            th = breakdown.token_history
            tt = breakdown.token_tool_messages
            if ts is not None and th is not None and tt is not None:
                total_tokens = ts + th + tt
                self._out.write("Token estimate:")
                for cat, n in [
                    ("system", ts),
                    ("history", th),
                    ("tool_messages", tt),
                ]:
                    pct = n * 100 // total_tokens if total_tokens > 0 else 0
                    self._out.write(f"  {cat:<14}: {n:>8,} tokens ({pct:>3}%)")

    def _cmd_context(self) -> None:
        """Print runtime conversation context state."""
        ctx = self._ctx
        try:
            state = collect_context_state(ctx)
        except ContextStateBuildError as e:
            self._out.write_no_data(str(e))
            return
        breakdown = state.breakdown
        total_bd = (breakdown.system + breakdown.history + breakdown.tool_messages) or 1
        git_str = (
            f"{state.git_branch} @ {state.git_commit}"
            if state.git_branch and state.git_commit
            else "unavailable"
        )
        self._out.write_kv(
            [
                ("Messages        ", str(state.n_msgs)),
                ("Total chars     ", f"{state.total_chars:,}"),
                ("Compress limit  ", f"{state.compress_limit:,}"),
                (
                    "Remaining       ",
                    f"{state.compress_limit - state.total_chars:,} chars until compression",
                ),
                ("Compress count  ", str(state.compress_count)),
                ("Fallback trunc  ", str(state.fallback_truncate_count)),
                ("System prompt   ", ctx.conv.system_prompt_name),
                ("System preview  ", repr(state.sys_preview)),
            ]
        )
        if state.partial_completions > 0:
            self._out.write_kv(
                [
                    (
                        "Partial compl   ",
                        f"{state.partial_completions} (stored in session_diagnostics)",
                    ),
                ]
            )
        self._print_token_line(state)
        self._out.write_kv(
            [
                ("Repo context    ", state.repo_status),
                ("Git             ", git_str),
            ]
        )
        self._print_budget_breakdown(state, total_bd)
        # Reserve and margin are the rest of the budget, so the two values the view resolved are
        # printed as they are; nothing is calculated here. An unresolved value keeps the empty form,
        # because a zero would read as a zero-size budget.
        reserve = breakdown.token_reserve
        margin = breakdown.token_margin
        self._out.write_kv(
            [
                (
                    "Reserve         ",
                    f"{reserve:,}" if reserve is not None else "not resolved",
                ),
                (
                    "Margin          ",
                    f"{margin:,}" if margin is not None else "not resolved",
                ),
            ]
        )

    async def _cmd_clear(self, args: str = "") -> None:
        """Reset in-memory conversation history to the system prompt; clear stats.

        Saved messages are not deleted; ``/clear new`` also starts a new session
        through the transition service (the old session is finalized first).
        """
        from agent.services.session_transition import (  # lazy import
            SessionTransitionRefusedError,
        )

        parsed = parse_command_args(args.split())
        new_session = parsed.subcommand == "new"
        try:
            result = await clear_conversation(
                self._ctx, new_session=new_session, out=self._out
            )
        except SessionTransitionRefusedError as e:
            self._out.write_validation_error(str(e))
            return
        self._out.write_success(result.message)

    async def _cmd_undo(self) -> None:
        """Roll back the last user+assistant turn, gated by the compression boundary."""
        from agent.services.undo_service import (  # lazy import
            UndoReloadError,
            undo_last_turn,
        )

        try:
            result = await undo_last_turn(self._ctx)
        except UndoReloadError as e:
            self._out.write_error(
                f"Undo removed {e.deleted_count} message(s) from the saved session, "
                "but the in-memory conversation history could not be reloaded and "
                "now differs from it. "
                f"Run /session load {e.session_id} to reload the saved messages."
            )
            return
        if result.block_reason:  # blocked by the boundary (rows 05/06)
            self._out.write_no_data(result.block_reason)
        else:
            self._out.write_success(
                f"Last turn undone. ({result.n_removed} messages removed)"
            )

    def _cmd_history(self, args: str) -> None:
        """Print last N user/assistant messages in compact form."""
        parsed = parse_command_args(args.split())
        n = parse_int_arg(
            parsed.subcommand or "5",
            usage=command_def("/history").usage(""),
            default=5,
            minimum=1,
            maximum=200,
        )
        ctx = self._ctx
        turns = [m for m in ctx.conv.history if m["role"] in ("user", "assistant")]
        recent = turns[-n:]
        if not recent:
            self._out.write_no_data("No conversation history.")
            return
        for msg in recent:
            content_raw = msg.get("content")
            content = content_raw if isinstance(content_raw, str) else ""
            preview = content[:CONTEXT_PREVIEW_LENGTH].replace("\n", " ")
            if len(content) > CONTEXT_PREVIEW_LENGTH:
                preview += "..."
            self._out.write(f"[{msg['role']}] {preview}")

    async def _cmd_compact(self) -> None:
        """Force immediate compression of conversation history.

        Bypasses the context_char_limit threshold and compresses the oldest
        context_compress_turns pairs unconditionally.
        """
        ctx = self._ctx
        if ctx.services_required.hist_mgr is None:
            self._out.write("History manager not available.")
            return
        turn_msgs = [m for m in ctx.conv.history if m["role"] != "system"]
        # compress_turns * 2: each "turn" = 1 user + 1 assistant message
        n_compress = ctx.services_required.hist_mgr.compress_turns * 2
        if len(turn_msgs) <= n_compress:
            self._out.write("Nothing to compact: history too short.")
            return
        if ctx.session.is_degraded:
            self._out.write_error("Compression refused: session is degraded")
            return
        try:
            # The boundary is built before the compress: compensation restores
            # memory from the snapshot it takes here.
            boundary = await ctx.session.turn_boundary(ctx.conv)
            base = ctx.conv.history
            base_len = len(base)
            new_history, result = await ctx.services_required.hist_mgr.force_compress(
                base
            )
            await ctx.conv.swap_history(new_history, base, base_len)
            if (
                result.compressed_count > 0
                or result.summary_added
                or result.is_fallback
            ):
                await commit_compressed_history(boundary, ctx.conv, ctx.conv.history)
        except (HistoryCompressionError, ConversationPersistenceError) as e:
            self._out.write_error(f"Compression failed: {e}")
            return
