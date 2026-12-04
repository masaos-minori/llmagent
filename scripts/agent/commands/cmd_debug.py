#!/usr/bin/env python3
"""scripts/agent/commands/cmd_debug.py

Debug-mode toggle mixin for CommandRegistry.

Provides _DebugMixin with:
  _cmd_debug  — /debug: toggle debug output, change log level
"""

import logging
from typing import Any

from agent.commands.exceptions import UnknownSubcommandError
from agent.commands.mixin_base import MixinBase

logger = logging.getLogger(__name__)

_DEBUG_LOGGER_NAMES = ("agent_repl", "orchestrator")


class _DebugMixin(MixinBase):
    """Debug-mode slash-command handlers."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        """Initialize the debug mixin via MixinBase constructor."""
        super().__init__(*args, **kwargs)

    def _set_log_level(self, level: int, label: str, info_msg: str) -> None:
        """Set _DEBUG_LOGGER_NAMES loggers to level, then report label and log info_msg."""
        for name in _DEBUG_LOGGER_NAMES:
            logging.getLogger(name).setLevel(level)
        self._out.write(f"Log level: {label}")
        logger.info(info_msg)

    def _cmd_debug(self, args: str = "") -> None:
        """Toggle RAG debug output, or change log level with '/debug verbose|normal'."""
        ctx = self._ctx
        sub = args.strip().lower()

        if sub == "verbose":
            self._set_log_level(logging.DEBUG, "DEBUG", "Log level set to DEBUG")
            # Aggregate counters only, read through the read-only accessor: stage
            # names and counts, never a content excerpt, path, or secret value
            # (REQ-004). The block is skipped before the first turn builds one.
            snapshot = ctx.repository_context
            if snapshot is not None:
                self._out.write(
                    f"  Repo context candidates: {snapshot.candidate_count}"
                )
                self._out.write(f"  Repo context selected  : {snapshot.selected_count}")
                reasons = ", ".join(snapshot.exclusion_reasons) or "none"
                self._out.write(f"  Repo context exclusions: {reasons}")
            # One line per reason group, in the order the requirement names them: selection and
            # exclusion are the lines above, the remaining groups are here. A group with no
            # aggregate source at HEAD prints "not tracked" instead of an unmeasured zero, because
            # a scope count, a dedup count and the last budget evaluation result are not recorded
            # anywhere at HEAD; printing a number for them would be invented. Fallback is the
            # retrieval counters the memory service holds in memory, so this block still reads
            # neither configuration, the database, nor content (REQ-010).
            mem = ctx.services_required.memory
            if mem is None:
                fallback = "not tracked"
            elif mem.retriever.fts_fallback_count == 0:
                fallback = "none"
            else:
                fallback = f"{mem.retriever.last_retrieval_mode} x{mem.retriever.fts_fallback_count}"
            for label, value in (
                ("scope", "not tracked"),
                ("duplicate", "not tracked"),
                ("fallback", fallback),
                ("budget", "not tracked"),
            ):
                self._out.write(f"  reason {label:<9}: {value}")
            return

        if sub == "normal":
            self._set_log_level(logging.INFO, "INFO", "Log level restored to INFO")
            return

        # No subcommand — toggle RAG pipeline step debug output
        if not sub:
            ctx.conv.debug_mode = not ctx.conv.debug_mode
            state = "ON" if ctx.conv.debug_mode else "OFF"
            logger.info("Debug mode toggled: %s", state)
            self._out.write(
                f"Debug mode: {state}  (use /debug verbose | normal for log level control)",
            )
        else:
            # Unknown subcommand — reject through the shared command error contract (REQ-004).
            raise UnknownSubcommandError(sub, ("verbose", "normal"))
