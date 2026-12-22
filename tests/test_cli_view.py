"""
tests/test_cli_view.py
Behavior-lock tests for CLIView.

readline is a C extension that reads/writes real files.  All readline
calls are patched so tests run without a real terminal or history file.
"""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING
from unittest.mock import MagicMock, patch

import pytest
from agent.cli_view import CLIView
from agent.output_port import PROGRESS_CLEAR_WIDTH, CliOutputPort, OutputPort

if TYPE_CHECKING:
    from pytest import CaptureFixture

# ── Fixtures ──────────────────────────────────────────────────────────────────


@pytest.fixture
def mock_rl():
    """Patch the readline module used by cli_view."""
    with patch("agent.cli_view.readline") as rl:
        rl.get_history_length.return_value = 0
        yield rl


@pytest.fixture
def view(mock_rl: MagicMock) -> CLIView:
    return CLIView(["/help", "/exit", "/session"])


# ── setup_readline() ─────────────────────────────────────────────────────────


class TestSetupReadline:
    def test_calls_parse_and_bind(self, view: CLIView, mock_rl: MagicMock) -> None:
        view.setup_readline()
        assert mock_rl.parse_and_bind.called

    def test_no_error_when_history_file_missing(
        self, view: CLIView, mock_rl: MagicMock
    ) -> None:
        # HISTORY_FILE does not exist → read_history_file should not be called
        with patch.object(CLIView, "HISTORY_FILE") as fake_path:
            fake_path.exists.return_value = False
            view.setup_readline()
        mock_rl.read_history_file.assert_not_called()

    def test_silences_oserror_on_history_read(
        self, view: CLIView, mock_rl: MagicMock
    ) -> None:
        mock_rl.read_history_file.side_effect = OSError("permission denied")
        with patch.object(CLIView, "HISTORY_FILE") as fake_path:
            fake_path.exists.return_value = True
            fake_path.__str__ = lambda _: "/fake/.agent_history"  # type: ignore[method-assign, misc, assignment]  # MagicMock dunder override
            view.setup_readline()
        # No exception propagated

    def test_sets_history_length(self, view: CLIView, mock_rl: MagicMock) -> None:
        view.setup_readline()
        mock_rl.set_history_length.assert_called_once_with(1000)

    def test_registers_completer_for_slash_commands(
        self, view: CLIView, mock_rl: MagicMock
    ) -> None:
        view.setup_readline()
        mock_rl.set_completer.assert_called_once()
        completer_fn = mock_rl.set_completer.call_args[0][0]
        # Completer should suggest "/help" when given "/h"
        assert completer_fn("/h", 0) == "/help"
        assert completer_fn("/h", 1) is None  # no second match


# ── write_history() ───────────────────────────────────────────────────────────


class TestWriteHistory:
    def test_calls_write_history_file(self, view: CLIView, mock_rl: MagicMock) -> None:
        view.write_history()
        mock_rl.write_history_file.assert_called_once()

    def test_silences_oserror(self, view: CLIView, mock_rl: MagicMock) -> None:
        mock_rl.write_history_file.side_effect = OSError("disk full")
        view.write_history()  # must not raise


# ── input ownership ──────────────────────────────────────────────────────────


class TestCliViewHoldsNoInputPolicy:
    def test_view_has_no_multiline_reader_or_timeout(self, view: CLIView) -> None:
        import agent.cli_view as cli_view_module

        assert not hasattr(view, "read_multiline")
        assert not hasattr(view, "_stdin_reader")
        assert not hasattr(cli_view_module, "Reader")
        assert not hasattr(cli_view_module, "_INPUT_TIMEOUT_S")

    def test_view_does_not_import_the_stdin_reader(self) -> None:
        import agent.cli_view as cli_view_module

        assert not hasattr(cli_view_module, "get_stdin_reader")


class TestDisplayHelpers:
    def test_write_token(self, view: CLIView, capsys: CaptureFixture[str]) -> None:
        view.write_token("hello")
        captured = capsys.readouterr()
        assert "hello" in captured.out

    def test_write_compress_notice(
        self, view: CLIView, capsys: CaptureFixture[str]
    ) -> None:
        view.write_compress_notice(3)
        captured = capsys.readouterr()
        assert (
            captured.out == "  [context] history compressed (3 messages summarized)\n"
        )

    def test_write_turn_start(self, view: CLIView, capsys: CaptureFixture[str]) -> None:
        view.write_turn_start()
        captured = capsys.readouterr()
        assert captured.out == "\n"

    def test_write_turn_end(self, view: CLIView, capsys: CaptureFixture[str]) -> None:
        view.write_turn_end()
        captured = capsys.readouterr()
        assert captured.out == "\n"

    def test_write_llm_error(self, view: CLIView, capsys: CaptureFixture[str]) -> None:
        view.write_llm_error(RuntimeError("connection failed"))
        captured = capsys.readouterr()
        assert "connection failed" in captured.out

    def test_write_progress(self, view: CLIView, capsys: CaptureFixture[str]) -> None:
        view.write_progress("searching...")
        captured = capsys.readouterr()
        assert "searching..." in captured.out

    def test_clear_progress(self, view: CLIView, capsys: CaptureFixture[str]) -> None:
        view.port.clear_progress()
        captured = capsys.readouterr()
        assert len(captured.out) >= 32

    def test_write_warning(self, view: CLIView, capsys: CaptureFixture[str]) -> None:
        view.write_warning("disk space low")
        captured = capsys.readouterr()
        assert captured.out == "[warn] disk space low\n"


# ── Delegation verification (T-002) ────────────────────────────────────────────


class TestDelegationVerification:
    """Verify CLIView delegates to OutputPort instance rather than implementing Writer directly."""

    @pytest.fixture
    def mock_port(self) -> MagicMock:
        return MagicMock(spec=OutputPort)

    @pytest.fixture
    def view_with_mock_port(self, mock_rl: MagicMock, mock_port: MagicMock) -> CLIView:
        return CLIView(["/help", "/exit", "/session"], port=mock_port)

    def test_delegates_write_token_to_outputport(
        self, view_with_mock_port: CLIView, mock_port: MagicMock
    ) -> None:
        view_with_mock_port.write_token("hello")
        mock_port.write_token.assert_called_once_with("hello")

    def test_delegates_write_compress_notice_to_outputport(
        self, view_with_mock_port: CLIView, mock_port: MagicMock
    ) -> None:
        view_with_mock_port.write_compress_notice(3)
        mock_port.write_compress_notice.assert_called_once_with(3)

    def test_delegates_write_turn_start_to_outputport(
        self, view_with_mock_port: CLIView, mock_port: MagicMock
    ) -> None:
        view_with_mock_port.write_turn_start()
        mock_port.write_turn_start.assert_called_once()

    def test_delegates_write_turn_end_to_outputport(
        self, view_with_mock_port: CLIView, mock_port: MagicMock
    ) -> None:
        view_with_mock_port.write_turn_end()
        mock_port.write_turn_end.assert_called_once()

    def test_delegates_write_llm_error_to_outputport(
        self, view_with_mock_port: CLIView, mock_port: MagicMock
    ) -> None:
        exc = RuntimeError("connection failed")
        view_with_mock_port.write_llm_error(exc)
        mock_port.write_llm_error.assert_called_once_with(exc)

    def test_delegates_write_progress_to_outputport(
        self, view_with_mock_port: CLIView, mock_port: MagicMock
    ) -> None:
        view_with_mock_port.write_progress("searching...")
        mock_port.write_progress.assert_called_once_with("searching...")

    def test_delegates_write_warning_to_outputport(
        self, view_with_mock_port: CLIView, mock_port: MagicMock
    ) -> None:
        view_with_mock_port.write_warning("disk space low")
        mock_port.write_warning.assert_called_once_with("disk space low")

    def test_delegates_write_fatal_to_outputport(
        self, view_with_mock_port: CLIView, mock_port: MagicMock
    ) -> None:
        view_with_mock_port.write_fatal("unrecoverable error")
        mock_port.write_fatal.assert_called_once_with("unrecoverable error")

    def test_delegates_write_turn_not_persisted_to_outputport(
        self, view_with_mock_port: CLIView, mock_port: MagicMock
    ) -> None:
        view_with_mock_port.write_turn_not_persisted()
        mock_port.write_turn_not_persisted.assert_called_once()

    def test_delegates_write_startup_banner_to_outputport(
        self, view_with_mock_port: CLIView, mock_port: MagicMock
    ) -> None:
        view_with_mock_port.write_startup_banner("12345", 10)
        mock_port.write_startup_banner.assert_called_once_with("12345", 10, "", None)

    def test_cliview_uses_default_cliooutputport_when_none_provided(
        self, mock_rl: MagicMock
    ) -> None:
        view = CLIView(["/help"])
        assert isinstance(view.port, CliOutputPort)

    def test_cliview_uses_injected_outputport(
        self, mock_rl: MagicMock, mock_port: MagicMock
    ) -> None:
        view = CLIView(["/help"], port=mock_port)
        assert view.port is mock_port

    def test_t002_cliooutputport_satisfies_merged_protocol(self) -> None:
        """T-002: CliOutputPort satisfies the merged Protocol."""
        port = CliOutputPort()
        assert isinstance(port, OutputPort)

    def test_write_fatal(self, view: CLIView, capsys: CaptureFixture[str]) -> None:
        view.write_fatal("unrecoverable error")
        captured = capsys.readouterr()
        assert captured.out == "[fatal] unrecoverable error\n"


# ── write_startup_banner ───────────────────────────────────────────────────────


class TestWriteStartupBanner:
    def test_basic_banner(self, view: CLIView, capsys: CaptureFixture[str]) -> None:
        view.write_startup_banner("12345", 10)
        captured = capsys.readouterr()
        assert "DB: 12345 chunks | Tools: 10" in captured.out
        assert "Memory:" not in captured.out
        assert "Workflow:" not in captured.out
        assert "/help" in captured.out

    def test_with_workflow_status(
        self, view: CLIView, capsys: CaptureFixture[str]
    ) -> None:
        view.write_startup_banner("12345", 10, workflow_status="running")
        captured = capsys.readouterr()
        assert "Workflow: running" in captured.out

    def test_with_memory_mode_enabled(
        self, view: CLIView, capsys: CaptureFixture[str]
    ) -> None:
        view.write_startup_banner("12345", 10, memory_mode="enabled")
        captured = capsys.readouterr()
        assert "Memory: enabled" in captured.out

    def test_with_memory_mode_disabled(
        self, view: CLIView, capsys: CaptureFixture[str]
    ) -> None:
        view.write_startup_banner("12345", 10, memory_mode="disabled")
        captured = capsys.readouterr()
        assert "Memory: disabled" in captured.out

    def test_with_custom_memory_mode(
        self, view: CLIView, capsys: CaptureFixture[str]
    ) -> None:
        view.write_startup_banner(
            "12345", 10, memory_mode="Hybrid mode (semantic + FTS)"
        )
        captured = capsys.readouterr()
        assert "Memory: Hybrid mode (semantic + FTS)" in captured.out

    def test_all_fields_together(
        self, view: CLIView, capsys: CaptureFixture[str]
    ) -> None:
        view.write_startup_banner(
            "12345", 10, workflow_status="running", memory_mode="enabled"
        )
        captured = capsys.readouterr()
        assert "DB: 12345 chunks | Tools: 10" in captured.out
        assert "Memory: enabled" in captured.out
        assert "Workflow: running" in captured.out
        assert "/help" in captured.out


# ── spinner ──────────────────────────────────────────────────────────────────


class TestSpinner:
    @pytest.mark.asyncio
    async def test_start_stop_spinner(
        self, view: CLIView, capsys: CaptureFixture[str]
    ) -> None:
        await view.start_spinner("Loading")
        await asyncio.sleep(0.05)
        view.stop_spinner()
        captured = capsys.readouterr()
        assert "Loading" in captured.out

    @pytest.mark.asyncio
    async def test_stop_spinner_is_idempotent(
        self, view: CLIView, capsys: CaptureFixture[str]
    ) -> None:
        await view.start_spinner()
        view.stop_spinner()
        view.stop_spinner()
        view.stop_spinner()
        captured = capsys.readouterr()
        assert captured.out.count("\r") >= 3

    @pytest.mark.asyncio
    async def test_write_token_stops_spinner(
        self, view: CLIView, capsys: CaptureFixture[str]
    ) -> None:
        await view.start_spinner("Waiting")
        await asyncio.sleep(0.05)
        view.write_token("hello")
        await asyncio.sleep(0.15)
        view.stop_spinner()
        captured = capsys.readouterr()
        assert "hello" in captured.out
        assert "Waiting" in captured.out

    def test_write_token_without_spinner_emits_only_the_token(
        self, view: CLIView, capsys: CaptureFixture[str]
    ) -> None:
        view.write_token("hello")
        assert capsys.readouterr().out == "hello"

    @pytest.mark.asyncio
    async def test_spinner_clear_is_emitted_once_not_per_token(
        self, view: CLIView, capsys: CaptureFixture[str]
    ) -> None:
        clear = "\r" + " " * PROGRESS_CLEAR_WIDTH + "\r"
        await view.start_spinner("Waiting")
        await asyncio.sleep(0.05)
        capsys.readouterr()
        view.write_token("a")
        assert capsys.readouterr().out.count(clear) == 1
        await asyncio.sleep(0.15)
        capsys.readouterr()
        view.write_token("b")
        assert capsys.readouterr().out == "b"

    @pytest.mark.asyncio
    async def test_start_spinner_stops_previous(
        self, view: CLIView, capsys: CaptureFixture[str]
    ) -> None:
        await view.start_spinner("First")
        await asyncio.sleep(0.05)
        await view.start_spinner("Second")
        await asyncio.sleep(0.05)
        view.stop_spinner()
        captured = capsys.readouterr()
        assert "Second" in captured.out


# ── Output port protocol ──────────────────────────────────────────────────────


def test_the_view_port_satisfies_the_output_port_protocol() -> None:
    view = CLIView([])
    assert isinstance(view.port, OutputPort)
