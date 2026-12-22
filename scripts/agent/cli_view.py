#!/usr/bin/env python3
"""scripts/agent/cli_view.py

CLI presentation layer: readline setup and progress display.

CLIView renders only: stdin ownership, multiline input, and input state live in
agent.repl_input_controller. Writer functionality is provided via delegation to an
OutputPort instance.
"""

import asyncio
import logging
import readline
from pathlib import Path

from agent.output_port import PROGRESS_CLEAR_WIDTH, CliOutputPort, OutputPort

logger = logging.getLogger(__name__)

_SPINNER_FRAMES = ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"]


class CLIView:
    """Manages terminal output: readline history, tab completion, and progress status line.

    Owns the terminal management: readline, history, and the spinner. The spinner frames
    and their clear sequence are terminal control and write to stdout directly, bypassing
    the port. The remaining writers forward to the injected OutputPort, which is the one
    interface of the writer surface and is shared with the command registry through
    `port`. It satisfies ``agent.session_persister.WarningSink`` for
    session-finalization warnings.
    """

    HISTORY_FILE = Path.home() / ".agent_history"

    def __init__(
        self,
        slash_commands: list[str],
        port: OutputPort | None = None,
    ) -> None:
        """Initialize with available slash commands for tab completion.

        Args:
            slash_commands: Available slash commands for tab completion.
            port: OutputPort instance for delegating output operations.
                  Defaults to CliOutputPort if not provided.
        """
        self._slash_commands = slash_commands
        self._port = port or CliOutputPort()
        self._spinner_task: asyncio.Task[None] | None = None
        self._stop_spinner_event: asyncio.Event | None = None

    @property
    def port(self) -> OutputPort:
        """The OutputPort instance used for delegating output operations."""
        return self._port

    def setup_readline(self) -> None:
        """Configure readline for bash-equivalent editing and tab completion."""
        readline.parse_and_bind("tab: complete")
        readline.parse_and_bind("set editing-mode emacs")
        readline.set_history_length(1000)

        if self.HISTORY_FILE.exists():
            try:
                readline.read_history_file(str(self.HISTORY_FILE))
            except OSError as e:
                logger.debug("Could not read history file: %s", e)

        cmds = self._slash_commands

        def _completer(text: str, state: int) -> str | None:
            """Readline completer callback for slash commands."""
            options = [c for c in cmds if c.startswith(text)]
            return options[state] if state < len(options) else None

        readline.set_completer(_completer)
        # Delimit only on whitespace so slash commands complete correctly
        readline.set_completer_delims(" \t\n")

    def write_history(self) -> None:
        """Persist readline history to disk."""
        try:
            readline.write_history_file(str(self.HISTORY_FILE))
        except OSError as e:
            logger.debug("Could not write history file: %s", e)

    def write_token(self, token: str) -> None:
        """Write one streaming token to stdout without a trailing newline."""
        self.stop_spinner()
        self._port.write_token(token)

    def write_compress_notice(self, n: int) -> None:
        """Notify the user that history was compressed."""
        self._port.write_compress_notice(n)

    def write_turn_start(self) -> None:
        """Print a blank line before each LLM streaming turn."""
        self._port.write_turn_start()

    def write_turn_end(self) -> None:
        """Print a blank line after the final LLM answer."""
        self._port.write_turn_end()

    def write_llm_error(self, e: Exception) -> None:
        """Notify the user of an LLM request failure."""
        self._port.write_llm_error(e)

    def write_progress(self, msg: str) -> None:
        """Overwrite the current line with a progress indicator."""
        self.stop_spinner()
        self._port.write_progress(msg)

    async def start_spinner(self, msg: str = "Thinking") -> None:
        """Start an async spinner animation on the current line."""
        self.stop_spinner()
        self._stop_spinner_event = asyncio.Event()

        async def _spin() -> None:
            """Async spinner animation loop running on the current line."""
            assert self._stop_spinner_event is not None
            i = 0
            while not self._stop_spinner_event.is_set():
                frame = _SPINNER_FRAMES[i % len(_SPINNER_FRAMES)]
                print(f"\r  {frame} {msg}...", end="", flush=True)
                await asyncio.sleep(0.1)
                i += 1

        self._spinner_task = asyncio.create_task(_spin())

    def stop_spinner(self) -> None:
        """Stop the spinner and clear the line only when a spinner was running."""
        if self._spinner_task is not None and not self._spinner_task.done():
            assert self._stop_spinner_event is not None
            self._stop_spinner_event.set()
            print("\r" + " " * PROGRESS_CLEAR_WIDTH + "\r", end="", flush=True)

    def write_warning(self, msg: str) -> None:
        """Print a startup or runtime warning prefixed with [warn]."""
        self._port.write_warning(msg)

    def write_fatal(self, msg: str) -> None:
        """Print a fatal error prefixed with [fatal]."""
        self._port.write_fatal(msg)

    def write_turn_not_persisted(self) -> None:
        """Notify the user that a turn was not persisted (compensated, history rolled back)."""
        self._port.write_turn_not_persisted()

    def write_startup_banner(
        self,
        chunk_count: str,
        n_tools: int,
        workflow_status: str = "",
        memory_mode: str | None = None,
    ) -> None:
        """Print the agent startup line for display purposes."""
        self._port.write_startup_banner(
            chunk_count, n_tools, workflow_status, memory_mode
        )
