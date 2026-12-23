#!/usr/bin/env python3
"""scripts/agent/commands/cmd_debug.py

Log-level mixin for CommandRegistry.

Provides _DebugMixin with:
  _cmd_debug  — /debug: change log level
"""

import logging

from shared.logger import (
    AGENT_LOG_PATH,
    disable_debug_handlers,
    enable_debug_handlers,
)

from agent.commands.exceptions import UnknownSubcommandError
from agent.commands.mixin_base import MixinBase

logger = logging.getLogger(__name__)

# Every module of the agent package that logs through logging.getLogger.
_AGENT_PACKAGE_LOGGER = "agent"


class _DebugMixin(MixinBase):
    """Log-level slash-command handlers."""

    def _report_log_level(self, label: str, info_msg: str) -> None:
        """Report the new level to the operator and log info_msg."""
        self._out.write(f"Log level: {label}")
        logger.info(info_msg)

    def _cmd_debug(self, args: str = "") -> None:
        """Change the log level with '/debug verbose|normal'; bare '/debug' prints usage."""
        ctx = self._ctx
        sub = args.strip().lower()

        if sub == "verbose":
            enable_debug_handlers(_AGENT_PACKAGE_LOGGER, AGENT_LOG_PATH)
            self._report_log_level("DEBUG", "Log level set to DEBUG")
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
            disable_debug_handlers(_AGENT_PACKAGE_LOGGER)
            self._report_log_level("INFO", "Log level restored to INFO")
            return

        if not sub:
            self._out.write("Usage: /debug verbose | normal")
        else:
            # Unknown subcommand — reject through the shared command error contract (REQ-004).
            raise UnknownSubcommandError(sub, ("verbose", "normal"))
