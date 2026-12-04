"""tests/test_cmd_debug.py

Tests for _DebugMixin._cmd_debug() CLI behavior after /debug audit removal.
"""

from __future__ import annotations

import re
from types import SimpleNamespace
from typing import Any
from unittest.mock import patch

import pytest
from agent.commands.exceptions import UnknownSubcommandError
from agent.repository_context import RepositoryContextSnapshot, SnapshotSourceEntry


def _make_mixin():
    """Return a _DebugMixin instance with minimal stubs."""
    from agent.commands.cmd_debug import _DebugMixin

    ctx = SimpleNamespace(
        conv=SimpleNamespace(debug_mode=False),
        # The verbose block reads the read-only accessor, so the fixture carries the
        # value; None keeps the block skipped in the existing cases.
        repository_context=None,
        # The reason block reads the memory service through the same accessor, so the fixture
        # carries it; None keeps the fallback group in the not-tracked form.
        services_required=SimpleNamespace(memory=None),
    )
    messages: list[str] = []

    def write(msg: str) -> None:
        messages.append(msg)

    out = SimpleNamespace(write=write)

    mixin = _DebugMixin.__new__(_DebugMixin)
    mixin._ctx = ctx
    mixin._out = out
    return mixin, messages


class TestDebugUnknownSubcommand:
    """REQ-004: an unknown subcommand raises instead of writing, so the command
    boundary renders it as a usage error."""

    def test_debug_audit_rejected(self) -> None:
        """Unknown subcommand /debug audit raises and writes nothing."""
        mixin, msgs = _make_mixin()
        with pytest.raises(UnknownSubcommandError) as excinfo:
            mixin._cmd_debug("audit")
        assert "Unknown subcommand 'audit'" in str(excinfo.value)
        assert msgs == []

    def test_debug_foo_rejected(self) -> None:
        """Unknown subcommand /debug foo raises."""
        mixin, msgs = _make_mixin()
        with pytest.raises(UnknownSubcommandError) as excinfo:
            mixin._cmd_debug("foo")
        assert "Unknown subcommand 'foo'" in str(excinfo.value)
        assert msgs == []

    def test_debug_audit_does_not_toggle(self) -> None:
        """/debug audit does not toggle debug mode."""
        mixin, _ = _make_mixin()
        with pytest.raises(UnknownSubcommandError):
            mixin._cmd_debug("audit")
        assert mixin._ctx.conv.debug_mode is False, "debug_mode should remain False"

    def test_debug_audit_does_not_read_log(self) -> None:
        """/debug audit does not attempt to read the audit log."""
        mixin, _ = _make_mixin()
        with patch("pathlib.Path.exists") as mock_exists:
            with pytest.raises(UnknownSubcommandError):
                mixin._cmd_debug("audit")
        assert not mock_exists.called, "should not read audit log"

    def test_debug_usage_hint_in_raised_message(self) -> None:
        """The raised error carries the valid subcommands so the boundary can render
        it as a usage error."""
        mixin, _ = _make_mixin()
        with pytest.raises(UnknownSubcommandError) as excinfo:
            mixin._cmd_debug("invalid")
        assert "verbose, normal" in str(excinfo.value)


class TestDebugValidSubcommands:
    def test_debug_toggles_mode(self) -> None:
        """/debug without args toggles debug mode."""
        mixin, msgs = _make_mixin()
        mixin._cmd_debug("")
        assert mixin._ctx.conv.debug_mode is True, "debug_mode should be toggled ON"

    def test_debug_toggle_off(self) -> None:
        """Second /debug toggle turns debug mode OFF."""
        mixin, msgs = _make_mixin()
        mixin._cmd_debug("")
        mixin._cmd_debug("")
        assert mixin._ctx.conv.debug_mode is False, "debug_mode should be toggled OFF"

    def test_debug_verbose_sets_debug_level(self) -> None:
        """/debug verbose sets DEBUG log level."""
        mixin, msgs = _make_mixin()
        with (
            patch("logging.getLogger") as mock_get_logger,
            patch("logging.DEBUG", 10),
        ):
            mock_logger = SimpleNamespace(setLevel=lambda level: None)
            mock_get_logger.return_value = mock_logger
            mixin._cmd_debug("verbose")
        assert any("DEBUG" in m for m in msgs), msgs

    def test_debug_verbose_prints_counters_when_a_snapshot_is_held(self) -> None:
        """Row 16: the verbose block reports the counters from the read-only accessor."""
        mixin, msgs = _make_mixin()
        mixin._ctx.repository_context = RepositoryContextSnapshot(
            sources=(),
            candidate_count=7,
            selected_count=3,
            exclusion_reasons=("no-match:4", "budget:1"),
        )
        with (
            patch("logging.getLogger") as mock_get_logger,
            patch("logging.DEBUG", 10),
        ):
            mock_logger = SimpleNamespace(setLevel=lambda level: None)
            mock_get_logger.return_value = mock_logger
            mixin._cmd_debug("verbose")
        assert any("Repo context candidates: 7" in m for m in msgs), msgs
        assert any("Repo context selected  : 3" in m for m in msgs), msgs
        assert any(
            "Repo context exclusions: no-match:4, budget:1" in m for m in msgs
        ), msgs

    def test_debug_verbose_skips_the_block_before_the_first_turn(self) -> None:
        """No snapshot yet, so the verbose block writes nothing and does not raise."""
        mixin, msgs = _make_mixin()
        with (
            patch("logging.getLogger") as mock_get_logger,
            patch("logging.DEBUG", 10),
        ):
            mock_logger = SimpleNamespace(setLevel=lambda level: None)
            mock_get_logger.return_value = mock_logger
            mixin._cmd_debug("verbose")
        assert not any("Repo context" in m for m in msgs), msgs

    def test_debug_normal_sets_info_level(self) -> None:
        """/debug normal sets INFO log level."""
        mixin, msgs = _make_mixin()
        with (
            patch("logging.getLogger") as mock_get_logger,
            patch("logging.INFO", 20),
        ):
            mock_logger = SimpleNamespace(setLevel=lambda level: None)
            mock_get_logger.return_value = mock_logger
            mixin._cmd_debug("normal")
        assert any("INFO" in m for m in msgs), msgs


def _run_verbose(mixin: Any, msgs: list[str]) -> None:
    """Run the verbose branch with the log level patched, so only the printed lines are read."""
    with (
        patch("logging.getLogger") as mock_get_logger,
        patch("logging.DEBUG", 10),
    ):
        mock_get_logger.return_value = SimpleNamespace(setLevel=lambda level: None)
        mixin._cmd_debug("verbose")


def _reason_value(msgs: list[str], label: str) -> str:
    """Return the printed value of one reason group."""
    line = next(m for m in msgs if f"reason {label}" in m)
    return line.split(": ", 1)[1]


class TestDebugVerboseReasonGroups:
    """REQ-009, REQ-010 / AC-4: each reason group prints a code and a count, never content."""

    @staticmethod
    def _memory(mode: str, count: int) -> SimpleNamespace:
        """The memory service as the verbose block receives it: the retrieval counters only."""
        return SimpleNamespace(
            retriever=SimpleNamespace(
                last_retrieval_mode=mode, fts_fallback_count=count
            )
        )

    @staticmethod
    def _snapshot() -> RepositoryContextSnapshot:
        """A snapshot that carries content the printed lines must not show."""
        return RepositoryContextSnapshot(
            sources=(
                SnapshotSourceEntry(
                    path="/opt/llm/AGENTS.md",
                    authority="project",
                    content="episodic content",
                    content_hash="a1b2c3",
                ),
            ),
            candidate_count=7,
            selected_count=3,
            exclusion_reasons=("no-match:4", "budget:1"),
        )

    def test_all_six_reason_groups_print(self) -> None:
        mixin, msgs = _make_mixin()
        mixin._ctx.repository_context = self._snapshot()
        mixin._ctx.services_required.memory = self._memory("fts_only", 2)
        _run_verbose(mixin, msgs)
        # Selection and exclusion are the existing lines; the other four groups are the added ones.
        assert any("Repo context candidates: 7" in m for m in msgs), msgs
        assert any(
            "Repo context exclusions: no-match:4, budget:1" in m for m in msgs
        ), msgs
        assert [
            _reason_value(msgs, label)
            for label in ("scope", "duplicate", "fallback", "budget")
        ] == ["not tracked", "not tracked", "fts_only x2", "not tracked"]

    def test_a_group_with_no_source_prints_not_tracked_not_a_zero(self) -> None:
        mixin, msgs = _make_mixin()
        mixin._ctx.repository_context = self._snapshot()
        mixin._ctx.services_required.memory = self._memory("fts_only", 2)
        _run_verbose(mixin, msgs)
        for label in ("scope", "duplicate", "budget"):
            value = _reason_value(msgs, label)
            assert value == "not tracked", value
            assert "0" not in value, value

    def test_an_empty_group_prints_none(self) -> None:
        mixin, msgs = _make_mixin()
        mixin._ctx.repository_context = self._snapshot()
        mixin._ctx.services_required.memory = self._memory("hybrid", 0)
        _run_verbose(mixin, msgs)
        assert _reason_value(msgs, "fallback") == "none"

    def test_reason_values_are_codes_and_counts_only(self) -> None:
        mixin, msgs = _make_mixin()
        mixin._ctx.repository_context = self._snapshot()
        mixin._ctx.services_required.memory = self._memory("fts_only", 2)
        _run_verbose(mixin, msgs)
        for label in ("scope", "duplicate", "fallback", "budget"):
            value = _reason_value(msgs, label)
            assert re.fullmatch(r"[A-Za-z0-9_:, x-]+", value), value
        # The stand-in carries a path, a content string and a hash that the reason lines do not
        # print, so prohibited content would appear here if the block read it.
        joined = "\n".join(msgs)
        assert "episodic content" not in joined, joined
        assert "/opt/llm/AGENTS.md" not in joined, joined
        assert "a1b2c3" not in joined, joined

    def test_the_group_lines_print_before_the_first_turn_without_raising(self) -> None:
        mixin, msgs = _make_mixin()
        _run_verbose(mixin, msgs)
        # The snapshot block is still skipped, so the group lines print the stable form.
        assert not any("Repo context" in m for m in msgs), msgs
        assert [
            _reason_value(msgs, label)
            for label in ("scope", "duplicate", "fallback", "budget")
        ] == ["not tracked"] * 4
