#!/usr/bin/env python3
"""scripts/agent/commands/cmd_config_stats.py

Stats collection and display for _ConfigMixin.

Provides:
  _collect_stats  — session statistics from ctx and services
  _cmd_stats      — /stats: print session statistics

Import from here:  from agent.commands.cmd_config_stats import _ConfigStatsMixin
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import TYPE_CHECKING

from agent.commands.mixin_base import MixinBase
from agent.memory.services import MemoryCounters
from agent.services.context_view import _int_safe, format_repository_context_status

if TYPE_CHECKING:
    from agent.context import AgentContext

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class StatsViewModel:
    """Aggregated statistics from an active agent session."""

    session_id: str
    turns: int
    tool_calls: int
    tool_errors: int
    llm_reconnects: int
    llm_heartbeat_timeouts: int
    llm_partial_completions: int
    llm_parse_errors: int
    compress_count: int
    fallback_truncate_count: int
    memory_mode: str | None = None
    memory_circuit_open: bool = False
    memory_fts_fallback_count: int = 0
    memory_embed_skip_count: int = 0
    input_tokens: int | None = None
    output_tokens: int | None = None
    debug_mode: bool = False


def _memory_counters(ctx: AgentContext) -> MemoryCounters | None:
    """Return the memory layer's live counters, or None when it is absent or unreadable.

    The read is guarded so a failing counter never breaks `/stats`; a value that is not a
    `MemoryCounters` (a test double) is treated as absent.
    """
    memory = ctx.services_required.memory
    if memory is None:
        return None
    try:
        counters = memory.get_counters()
    except Exception:  # noqa: BLE001 — a counter failure must not break /stats
        logger.debug("Memory counters unavailable", exc_info=True)
        return None
    return counters if isinstance(counters, MemoryCounters) else None


class _ConfigStatsMixin(MixinBase):
    """Stats collection and display for slash commands."""

    def _collect_stats(self) -> StatsViewModel:
        """Collect session statistics from ctx and services into a typed ViewModel."""
        ctx = self._ctx
        llm = ctx.services_required.llm
        counters = _memory_counters(ctx)
        return StatsViewModel(
            session_id=str(ctx.session.session_id)
            if ctx.session.session_id
            else "none",
            turns=ctx.stats.stat_turns,
            tool_calls=ctx.stats.stat_tool_calls,
            tool_errors=ctx.stats.stat_tool_errors,
            llm_reconnects=_int_safe(llm, "stat_reconnects", 0),
            llm_heartbeat_timeouts=_int_safe(llm, "stat_heartbeat_timeouts", 0),
            llm_partial_completions=_int_safe(ctx.stats, "stat_partial_completions", 0),
            llm_parse_errors=_int_safe(llm, "stat_parse_errors", 0),
            compress_count=_int_safe(
                ctx.services_required.hist_mgr, "stat_compress_count", 0
            ),
            fallback_truncate_count=_int_safe(
                ctx.services_required.hist_mgr, "stat_fallback_truncate_count", 0
            ),
            memory_mode=counters.mode if counters is not None else None,
            memory_circuit_open=counters.circuit_open
            if counters is not None
            else False,
            memory_fts_fallback_count=(
                counters.fts_fallback_count if counters is not None else 0
            ),
            memory_embed_skip_count=(
                counters.embed_skip_count if counters is not None else 0
            ),
            input_tokens=ctx.stats.stat_input_tokens,
            output_tokens=ctx.stats.stat_output_tokens,
            debug_mode=ctx.conv.debug_mode,
        )

    def _cmd_stats(self) -> None:
        """Print session statistics rows for the groups the method prints: turns,
        tool calls, error counts, token counts, memory embedding state, Repository
        Context aggregate state."""
        stats = self._collect_stats()

        def _fmt_tokens(v: int | None) -> str:
            """Format an integer with comma separators, or 'N/A' for None values."""
            return f"{v:,}" if v is not None else "N/A"

        self._out.write("Session statistics:")
        self._out.write(f"  Session ID    : {stats.session_id}")
        self._out.write(f"  Turns         : {stats.turns}")
        self._out.write(f"  Tool calls    : {stats.tool_calls}")
        self._out.write(f"  Tool errors   : {stats.tool_errors}")
        self._out.write(f"  LLM reconnects: {stats.llm_reconnects}")
        self._out.write(f"  HB timeouts   : {stats.llm_heartbeat_timeouts}")
        if stats.llm_partial_completions > 0:
            self._out.write(
                f"  Partial compl : {stats.llm_partial_completions}  (stored in session_diagnostics)"
            )
        else:
            self._out.write("  Partial compl : 0")
        self._out.write(f"  Parse errors  : {stats.llm_parse_errors}")
        self._out.write(f"  Compress      : {stats.compress_count}")
        self._out.write(f"  Fallback trunc: {stats.fallback_truncate_count}")
        if stats.memory_mode is not None:
            self._out.write(f"  Memory mode   : {stats.memory_mode}")
            if stats.memory_circuit_open:
                self._out.write("  Memory embed  : CIRCUIT OPEN [DEGRADED]")
            elif stats.memory_fts_fallback_count > 0:
                self._out.write(
                    f"  Memory embed  : fts_only x{stats.memory_fts_fallback_count} "
                    "[degraded]"
                )
            self._out.write(f"  Embed skips   : {stats.memory_embed_skip_count}")
        # Aggregate state only: the formatter reads the read-only accessor, so the
        # line prints counts and sizes and never a path, content, or secret value
        # (REQ-004), and it renders the disabled or empty form before the first turn.
        repo_status = format_repository_context_status(self._ctx)
        self._out.write(f"  Repo context  : {repo_status}")
        self._out.write(f"  Input tokens  : {_fmt_tokens(stats.input_tokens)}")
        self._out.write(f"  Output tokens : {_fmt_tokens(stats.output_tokens)}")
        self._out.write(f"  Debug mode    : {'ON' if stats.debug_mode else 'OFF'}")
        self._out.write(
            "  Hint          : Run /session rag-consistency for index integrity status"
        )
