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
from typing import TYPE_CHECKING, Any

from agent.commands.mixin_base import MixinBase
from agent.commands.models import LatencySnapshot, StatsViewModel
from agent.memory.services import MemoryCounters
from agent.services.context_view import _int_safe, format_repository_context_status

if TYPE_CHECKING:
    from agent.context import AgentContext

logger = logging.getLogger(__name__)


def _safe[T](obj: object | None, attr: str, default: T) -> T:
    """Return getattr(obj, attr) if obj is not None, else default."""
    return getattr(obj, attr) if obj is not None else default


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


def _get_rag_db_configured(ctx) -> bool:
    """Return True when a RAG DB path is configured."""
    try:
        from db.config import build_db_config as _build_db_cfg  # lazy
        from shared.config_loader import ConfigLoader  # lazy

        # This command module is the Agent-side owner of config/agent.toml, so it
        # loads the mapping here and supplies it to the typed builder.
        _build_db_cfg(ConfigLoader().load("agent.toml"))
        return True
    except (ValueError, RuntimeError):
        return False


class _ConfigStatsMixin(MixinBase):
    """Stats collection and display for slash commands."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        """Initialize the config stats mixin via MixinBase constructor."""
        super().__init__(*args, **kwargs)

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
            llm_reconnects=_safe(llm, "stat_reconnects", 0),
            llm_heartbeat_timeouts=_safe(llm, "stat_heartbeat_timeouts", 0),
            llm_partial_completions=_int_safe(ctx.stats, "stat_partial_completions", 0),
            llm_parse_errors=_safe(llm, "stat_parse_errors", 0),
            compress_count=_safe(
                ctx.services_required.hist_mgr, "stat_compress_count", 0
            ),
            fallback_truncate_count=_safe(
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
            latency=LatencySnapshot(data=ctx.stats.stat_latency)
            if ctx.stats is not None
            else None,
            rag_db_configured=_get_rag_db_configured(ctx),
        )

    def _cmd_stats(self) -> None:
        """Print session statistics: turns, tool calls, cache hits, latency."""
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
        if stats.rag_db_configured:
            self._out.write(
                "  Hint          : Run /session rag-consistency for index integrity status"
            )
        if stats.latency:
            self._out.write("Latency (mean / max, N samples):")
            for step in ["llm"]:
                samples = stats.latency.data.get(step)
                if not samples:
                    continue
                mean = sum(samples) / len(samples)
                mx = max(samples)
                self._out.write(
                    f"  {step:<12}: {mean:.2f}s / {mx:.2f}s ({len(samples)} samples)"
                )
