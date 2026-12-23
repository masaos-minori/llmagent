"""tests/agent/commands/test_agent_rag.py
Unit tests for the /debug verbose and normal subcommands.
"""

from __future__ import annotations

import logging
from collections.abc import Iterator
from pathlib import Path
from unittest.mock import MagicMock

import pytest
from shared.logger import LOG_DIR_ENV, disable_debug_handlers


@pytest.fixture
def log_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    monkeypatch.setenv(LOG_DIR_ENV, str(tmp_path))
    yield tmp_path
    disable_debug_handlers("agent")


# ── _ToolingMixin._cmd_debug verbose/normal ───────────────────────────────────


class TestCmdDebugVerboseNormal:
    """_cmd_debug verbose/normal write to and stop writing to the agent log."""

    def _make_mixin(self) -> object:
        from agent.commands.cmd_debug import _DebugMixin

        class Mixin(_DebugMixin):
            def __init__(self) -> None:
                self._ctx = MagicMock()
                self._ctx.cfg.rag_audit_log_path = ""
                self._ctx.conv.debug_mode = False

        return Mixin()

    def _log_text(self, log_dir: Path) -> str:
        path = log_dir / "agent.log"
        return path.read_text() if path.exists() else ""

    def test_verbose_writes_agent_debug_records_once(self, log_dir: Path) -> None:
        mixin = self._make_mixin()
        mixin._cmd_debug("verbose")  # type: ignore[attr-defined]
        mixin._cmd_debug("verbose")  # type: ignore[attr-defined]

        logging.getLogger("agent.tool_runner").debug("probe-record")

        assert self._log_text(log_dir).count("probe-record") == 1

    def test_normal_stops_writing_debug_records(self, log_dir: Path) -> None:
        mixin = self._make_mixin()
        mixin._cmd_debug("verbose")  # type: ignore[attr-defined]
        mixin._cmd_debug("normal")  # type: ignore[attr-defined]

        logging.getLogger("agent.tool_runner").debug("after-normal")

        assert "after-normal" not in self._log_text(log_dir)
