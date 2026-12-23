#!/usr/bin/env python3
"""scripts/agent/signal_handler.py

SignalHandler — platform-specific signal handling for the REPL.

Responsibilities:
  - Registering SIGTERM and SIGINT handlers (loop.add_signal_handler)
  - SIGTERM begins graceful shutdown by
    arming the one ShutdownBudget and setting the shutdown_event owned by AgentREPL,
    so the global deadline starts when shutdown is requested, not when the first step
    runs
  - SIGINT acts by input state through
    ReplInputController: discard the prompt line, cancel the turn, request job
    cancellation, or report that shutdown is already in progress. Once the budget is
    armed it also asks the step in progress to stop, instead of killing the process
    (REQ-002, REQ-011)
  - An opt-in force exit on a second Ctrl-C during shutdown (off by default)
"""

from __future__ import annotations

import asyncio
import logging
import os
import signal
from collections.abc import Callable
from typing import TYPE_CHECKING

from agent.repl_input_controller import (
    InterruptAction,
    ReplInputController,
    get_input_controller,
)

if TYPE_CHECKING:
    from agent.context import AgentContext
    from agent.shutdown_budget import ShutdownBudget

logger = logging.getLogger(__name__)

_FORCE_EXIT_STATUS = 130


def _exit_process(status: int) -> None:
    """Exit immediately without cleanup (the default force-exit action)."""
    os._exit(status)


class SignalHandler:
    """Encapsulates platform-specific signal handling for the REPL.

    Responsibilities:
      - Registering SIGTERM/SIGINT handlers (loop.add_signal_handler)
      - Beginning graceful shutdown on SIGTERM, arming the
        process's one shutdown budget as it does
      - Acting on Ctrl-C by input state through the input controller, and asking the
        shutdown step in progress to stop once that budget is armed
    """

    def __init__(
        self,
        ctx: AgentContext,
        shutdown_event: asyncio.Event | None,
        *,
        controller: ReplInputController | None = None,
        budget: ShutdownBudget | None = None,
        force_exit: Callable[[int], None] | None = None,
    ) -> None:
        """Initialize with AgentContext and shutdown event references.

        Precondition: ctx must be an AgentContext instance. Passing other types
        will result in type checker errors but will not raise at runtime due to
        Python's dynamic typing. ``controller`` defaults to the process-shared input
        controller; ``budget`` is the process's one ShutdownBudget, and a handler
        without one keeps the pre-budget behavior of arming nothing. ``force_exit``
        defaults to an immediate process exit and is only called when the force-exit
        flag is set, which comes from ``shutdown_force_exit_on_second_sigint`` read
        once here rather than per signal.
        """
        self._ctx = ctx
        self._shutdown_event = shutdown_event
        self._controller = controller
        self._budget = budget
        # Read the configured flag once: a signal handler does no configuration work.
        # Identity, not truthiness: a non-bool stand-in for cfg must not enable os._exit.
        configured = getattr(ctx.cfg, "shutdown_force_exit_on_second_sigint", False)
        self._force_exit_on_second_sigint = configured is True
        self._force_exit = force_exit if force_exit is not None else _exit_process

    def _controller_obj(self) -> ReplInputController:
        return (
            self._controller if self._controller is not None else get_input_controller()
        )

    def _sigterm_handler(self) -> None:
        """Handle SIGTERM by arming the budget and beginning graceful shutdown."""
        if self._budget is not None:
            # The deadline starts at the request, so every step that follows is bounded
            # by what this request left rather than by a fresh window (REQ-002).
            self._budget.arm()
        self._ctx.conv.shutdown_requested = True
        if self._shutdown_event is not None:
            self._shutdown_event.set()
        self._controller_obj().shutdown()
        logger.info("SIGTERM received; graceful shutdown initiated")

    def _sigint_handler(self) -> None:
        """Handle Ctrl-C by the current input state; never starts shutdown itself."""
        action = self._controller_obj().handle_interrupt()
        logger.info("Interrupt received; action=%s", action.value)
        if self._budget is not None and self._budget.armed:
            # Shutdown is already running: ask the step in progress to stop at its next
            # boundary instead of killing the process (REQ-011). Which step that was,
            # and whether it says timed_out or outcome_unknown, is its own record.
            self._budget.request_interrupt()
            logger.warning("Interrupt requested for the shutdown step in progress")
        if (
            action is InterruptAction.SHUTDOWN_IN_PROGRESS
            and self._force_exit_on_second_sigint
        ):
            logger.warning("Second interrupt during shutdown; forcing exit")
            self._force_exit(_FORCE_EXIT_STATUS)

    def register(self, loop: asyncio.AbstractEventLoop) -> None:
        """Register signal handlers for SIGTERM and SIGINT."""
        loop.add_signal_handler(signal.SIGTERM, self._sigterm_handler)
        loop.add_signal_handler(signal.SIGINT, self._sigint_handler)
