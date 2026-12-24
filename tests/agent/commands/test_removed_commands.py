"""tests/test_removed_commands.py
Regression tests for removed slash commands — ensures they stay removed.
"""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest


class TestRemovedDbAliases:
    """Verify flat /db aliases are not registered as commands."""

    def test_db_urls_not_registered(self) -> None:
        """/db urls is not a registered command."""
        from agent.commands.registry import _COMMANDS

        command_names = {cmd.name for cmd in _COMMANDS}
        assert "/db" not in command_names, "/db should not be a registered command"

    def test_db_clean_not_registered(self) -> None:
        """/db clean is not a registered command."""
        from agent.commands.registry import _COMMANDS

        command_names = {cmd.name for cmd in _COMMANDS}
        assert "/db" not in command_names, "/db should not be a registered command"

    def test_db_rebuild_fts_not_registered(self) -> None:
        """/db rebuild-fts is not a registered command."""
        from agent.commands.registry import _COMMANDS

        command_names = {cmd.name for cmd in _COMMANDS}
        assert "/db" not in command_names, "/db should not be a registered command"

    def test_db_recover_not_registered(self) -> None:
        """/db recover is not a registered command."""
        from agent.commands.registry import _COMMANDS

        command_names = {cmd.name for cmd in _COMMANDS}
        assert "/db" not in command_names, "/db should not be a registered command"


class TestRemovedNoteCommand:
    """Verify /note is not registered as a built-in command."""

    def test_note_not_in_registry(self) -> None:
        """/note is not registered as a built-in command."""
        from agent.commands.registry import _COMMANDS

        command_names = {cmd.name for cmd in _COMMANDS}
        assert "/note" not in command_names, "/note should not be a registered command"


class TestRemovedSkillCommand:
    """Verify /skill is not registered as a built-in command."""

    def test_skill_not_in_registry(self) -> None:
        """/skill is not registered as a built-in command."""
        from agent.commands.registry import _COMMANDS

        command_names = {cmd.name for cmd in _COMMANDS}
        assert "/skill" not in command_names, (
            "/skill should not be a registered command"
        )


class TestRemovedMdqCommand:
    """Verify /mdq is not registered as a built-in command."""

    def test_mdq_not_in_registry(self) -> None:
        """/mdq is not registered as a built-in command."""
        from agent.commands.registry import _COMMANDS

        command_names = {cmd.name for cmd in _COMMANDS}
        assert "/mdq" not in command_names, "/mdq should not be a registered command"


class TestRemovedApproveCommand:
    """Verify /approve is not registered as a built-in command."""

    def test_approve_not_in_registry(self) -> None:
        """/approve is not registered as a built-in command."""
        from agent.commands.registry import _COMMANDS

        command_names = {cmd.name for cmd in _COMMANDS}
        assert "/approve" not in command_names, (
            "/approve should not be a registered command"
        )


class TestRemovedRejectCommand:
    """Verify /reject is not registered as a built-in command."""

    def test_reject_not_in_registry(self) -> None:
        """/reject is not registered as a built-in command."""
        from agent.commands.registry import _COMMANDS

        command_names = {cmd.name for cmd in _COMMANDS}
        assert "/reject" not in command_names, (
            "/reject should not be a registered command"
        )


class TestRemovedRagVectorSubcommand:
    """Verify the retired RAG vector subcommand stays unregistered after the rename.

    The operation is still registered, only under the name that matches what it does, so
    the retired name must not resolve as an alias (REQ-007, AC-8).
    """

    def test_retired_vector_subcommand_is_not_registered(self) -> None:
        from agent.commands.command_defs_list import _COMMANDS

        session = next(cmd for cmd in _COMMANDS if cmd.name == "/session")
        assert "rag-rebuild-vec" not in [spec.name for spec in session.subcommands]

    def test_retired_vector_subcommand_is_not_in_the_usage_lines(self) -> None:
        from agent.commands.command_defs_list import _COMMANDS

        session = next(cmd for cmd in _COMMANDS if cmd.name == "/session")
        usages = "\n".join(session.usages())
        assert "rag-rebuild-vec" not in usages
        assert "rag-prune-vec" in usages


# Locks in REQ-004: the registry-only removed commands route to nothing —
# they fail like unknown commands on dispatch, are absent from completion and
# /help, alongside the existing registry-membership assertions above.
_REMOVED_REJECTION_NAMES: tuple[str, ...] = (
    "/history",
    "/undo",
    "/db",
    "/memory",
    "/note",
    "/skill",
    "/mdq",
    "/approve",
    "/reject",
)


def _registry_ctx() -> MagicMock:
    ctx = MagicMock()
    ctx.cfg.tool.tool_definitions = []
    ctx.cfg.llm.llm_url = "http://localhost/v1"
    return ctx


@pytest.mark.asyncio
@pytest.mark.parametrize("removed_name", _REMOVED_REJECTION_NAMES)
async def test_removed_names_dispatch_fails_like_unknown(removed_name: str) -> None:
    from agent.commands.registry import CommandRegistry

    registry = CommandRegistry(_registry_ctx(), None)
    assert await registry.dispatch(removed_name) is False


@pytest.mark.parametrize("removed_name", _REMOVED_REJECTION_NAMES)
def test_removed_names_absent_from_completion(removed_name: str) -> None:
    from agent.repl import completion_command_names

    assert removed_name not in completion_command_names()


@pytest.mark.parametrize("removed_name", _REMOVED_REJECTION_NAMES)
def test_removed_names_absent_from_help(capsys, removed_name: str) -> None:
    from agent.commands.registry import CommandRegistry
    from agent.output_port import CliOutputPort

    registry = CommandRegistry(_registry_ctx(), CliOutputPort())
    registry._cmd_help()
    out = capsys.readouterr().out
    assert removed_name not in out
