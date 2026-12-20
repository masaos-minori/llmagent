#!/usr/bin/env python3
"""scripts/agent/commands/cmd_debug.py

Debug-mode toggle mixin for CommandRegistry.

Provides _DebugMixin with:
  _cmd_debug  — /debug: toggle debug output, change log level
"""

import logging

from agent.commands.exceptions import UnknownSubcommandError
from agent.commands.mixin_base import MixinBase

logger = logging.getLogger(__name__)

_DEBUG_LOGGER_NAMES = ("agent_repl", "orchestrator")


class _DebugMixin(MixinBase):
    """Debug-mode slash-command handlers."""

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
            # Aggregate counters only, read through the read-only accessor: candidates,
            # selected, and exclusions print stage names and counts, never a content excerpt,
            # path, or secret value (REQ-004). The block is skipped before the first turn builds
            # one, and no other reason group prints a row: no aggregate source records a scope,
            # dedup, fallback, or budget count, so a number for them would be invented. Neither
            # configuration, the database, nor content is read (REQ-010).
            snapshot = ctx.repository_context
            if snapshot is not None:
                self._out.write(
                    f"  Repo context candidates: {snapshot.candidate_count}"
                )
                self._out.write(f"  Repo context selected  : {snapshot.selected_count}")
                reasons = ", ".join(snapshot.exclusion_reasons) or "none"
                self._out.write(f"  Repo context exclusions: {reasons}")
            return

        if sub == "normal":
            self._set_log_level(logging.INFO, "INFO", "Log level restored to INFO")
            return

        # No subcommand — toggle the debug flag: display-only state that no pipeline step
        # reads and that /stats displays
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
