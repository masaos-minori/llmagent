"""tests/test_agent_cmd_session.py
Behavior-lock tests for _SessionMixin slash-command handlers.
"""

from __future__ import annotations

import asyncio
import dataclasses
import json
import logging
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast
from unittest.mock import ANY, AsyncMock, MagicMock, patch

import pytest
from agent.commands.cmd_session import _SessionMixin
from agent.commands.command_defs_list import command_def
from agent.commands.exceptions import (
    CommandValidationError,
    UnknownSubcommandError,
)
from agent.commands.maintenance_job_runner import MaintenanceJobRunner
from agent.memory.enums import EventType
from agent.memory.exceptions import MemoryStorageError
from agent.memory.models import EpisodicEvent
from agent.memory.operator_ops import list_events
from agent.memory.write_ops import save_event
from agent.repl_input_controller import (
    InputState,
    InterruptAction,
    ReplInputController,
    get_input_controller,
    reset_input_controller,
)
from agent.services.maintenance_jobs import (
    ApprovalLevel,
    JobState,
    MaintenanceJob,
    MaintenanceJobRegistry,
    StoreTarget,
)
from agent.services.models import (
    DbRecoverResult,
    SessionRestoreResult,
    SessionRow,
    SessionTarget,
)
from agent.session import AgentSession
from db.config import DbConfig
from db.create_schema import create_session_schema
from shared.session_lock import SessionLockedError

from tests.agent._config_test_defaults import (
    MEMORY_RETENTION_DEFAULTS,
    MIN_DB_CONFIG,
    MIN_MAINTENANCE_CONFIG,
)
from tests.conftest import attach_audit


def _make_session(
    *,
    session_id: int | None = 1,
    list_return: list[SessionRow] | None = None,
    delete_return: bool = True,
    title_pending: bool = False,
) -> MagicMock:
    s = MagicMock()
    s.session_id = session_id
    s.list_sessions.return_value = list_return or []
    s.delete_session.return_value = delete_return
    s.is_title_pending.return_value = title_pending
    s.capture_target.return_value = SessionTarget(session_id, 1)
    return s


@contextmanager
def _captured_records(logger_name: str) -> Iterator[list[str]]:
    """Collect the lines one logger emits, so a redaction assertion can read both routes."""
    records: list[str] = []

    class _Capture(logging.Handler):
        def emit(self, record: logging.LogRecord) -> None:
            records.append(record.getMessage())

    handler = _Capture()
    log = logging.getLogger(logger_name)
    log.addHandler(handler)
    previous = log.level
    log.setLevel(logging.DEBUG)
    try:
        yield records
    finally:
        log.removeHandler(handler)
        log.setLevel(previous)


def _make_cmd(
    *,
    session_id: int | None = 1,
    sessions: list | None = None,
    title_pending: bool = False,
    job_registry: MaintenanceJobRegistry | None = None,
    confirmed: bool = True,
    guard_ok: bool = True,
) -> Any:
    """Build one command instance with the registry and the approval answer.

    The existing fixture shape is kept: the single registry instance the command path
    reaches is the one on `ctx.services`, as in the factory-built process, so the job
    record a test asserts on is the one the dispatch actually created.
    """
    session = _make_session(
        session_id=session_id, list_return=sessions, title_pending=title_pending
    )
    ctx: Any = SimpleNamespace(
        session=session,
        conv=SimpleNamespace(history=[], llm_url=""),
        cfg=SimpleNamespace(
            # The command handlers receive the typed configuration from the process that
            # owns the file; the fixture supplies it rather than reading a config file.
            db=MIN_DB_CONFIG,
            maintenance=MIN_MAINTENANCE_CONFIG,
            llm=SimpleNamespace(context_protected_tokens=8000),
            # A retention run builds its policy from the Memory section, so the fixture
            # supplies the approved retention defaults from the shared table.
            memory=SimpleNamespace(**MEMORY_RETENTION_DEFAULTS),
        ),
        services=SimpleNamespace(
            hist_mgr=MagicMock(),
            llm=MagicMock(),
            http=MagicMock(),
            audit_client=MagicMock(),
            # The single registry instance the command path reaches, as AppServices does.
            job_registry=job_registry or MaintenanceJobRegistry(),
        ),
    )
    ctx.services_required = (
        ctx.services
    )  # alias for AgentContext.services_required property
    # The alias is set first so the fixture binds the slot the append path reads; otherwise the
    # slot keeps the helper's mock client and the recorded events stay empty.
    attach_audit(ctx)
    cmd = object.__new__(_SessionMixin)
    cmd._ctx = ctx
    from agent.commands.session_title import SessionTitleGen

    cmd._title_gen = SessionTitleGen(ctx, cmd._out)
    from agent.commands.db_session_ops import DbSessionOps

    setattr(cmd, "_db_session_ops", DbSessionOps(ctx))
    # The approval step reads stdin; the fixture answers it so the run is recorded.
    cmd._job_runner = MaintenanceJobRunner(ctx, cmd._out)
    setattr(cmd._job_runner, "_confirm_for_job", AsyncMock(return_value=confirmed))
    setattr(cmd._job_runner, "_free_space_guard", MagicMock(return_value=guard_ok))
    return cmd


def _reported_job(out: str, registry: MaintenanceJobRegistry) -> MaintenanceJob:
    """Return the job record behind the reported line.

    The emitted line is `job {job_id} {terminal state}`; the record is the one the run
    created, so the test compares the message with the record rather than the text alone
    (row 42, step 2).
    """
    line = next(line for line in out.splitlines() if line.startswith("  job "))
    _, job_id, state = line.split()
    job = registry.lookup(job_id)
    assert job is not None, f"no job record for the reported id {job_id}"
    assert job.state == state
    return job


class TestCmdSessionList:
    @pytest.mark.asyncio
    async def test_list_no_sessions_prints_message(
        self, capsys: pytest.CaptureFixture
    ) -> None:
        cmd = _make_cmd(sessions=[])
        await cmd._cmd_session("list")
        assert "No sessions" in capsys.readouterr().out

    @pytest.mark.asyncio
    async def test_list_shows_sessions(self, capsys: pytest.CaptureFixture) -> None:
        sessions = [
            SessionRow(
                session_id=1,
                title="Test",
                created_at="2026-01-01",
                is_current=True,
                message_count=0,
            )
        ]
        cmd = _make_cmd(sessions=sessions)
        await cmd._cmd_session("list")
        out = capsys.readouterr().out
        assert "Test" in out

    @pytest.mark.asyncio
    async def test_list_default_limit_is_20(self) -> None:
        cmd = _make_cmd(sessions=[])
        await cmd._cmd_session("list")
        cmd._ctx.session.list_sessions.assert_called_once_with(20)

    @pytest.mark.asyncio
    async def test_list_custom_limit(self) -> None:
        cmd = _make_cmd(sessions=[])
        await cmd._cmd_session("list 5")
        cmd._ctx.session.list_sessions.assert_called_once_with(5)

    @pytest.mark.asyncio
    @pytest.mark.parametrize("args", ["list abc", "list 0", "list -1"])
    async def test_list_rejects_invalid_limit(self, args: str) -> None:
        cmd = _make_cmd(sessions=[])
        with pytest.raises(CommandValidationError, match="/session list"):
            await cmd._cmd_session(args)
        cmd._ctx.session.list_sessions.assert_not_called()

    @pytest.mark.asyncio
    async def test_list_shows_generating_when_title_pending(
        self, capsys: pytest.CaptureFixture
    ) -> None:
        sessions = [
            SessionRow(
                session_id=1,
                title="Test",
                created_at="2026-01-01",
                is_current=True,
                message_count=0,
            )
        ]
        cmd = _make_cmd(sessions=sessions, title_pending=True)
        await cmd._cmd_session("list")
        out = capsys.readouterr().out
        assert "(generating...)" in out

    @pytest.mark.asyncio
    async def test_list_shows_no_title_when_title_is_none(
        self, capsys: pytest.CaptureFixture
    ) -> None:
        sessions = [
            SessionRow(
                session_id=2,
                title=None,
                created_at="2026-01-01",
                is_current=False,
                message_count=0,
            )
        ]
        cmd = _make_cmd(sessions=sessions)
        await cmd._cmd_session("list")
        out = capsys.readouterr().out
        assert "(no title)" in out

    @pytest.mark.asyncio
    async def test_list_shows_no_title_when_title_is_empty_string(
        self, capsys: pytest.CaptureFixture
    ) -> None:
        sessions = [
            SessionRow(
                session_id=3,
                title="",
                created_at="2026-01-01",
                is_current=False,
                message_count=0,
            )
        ]
        cmd = _make_cmd(sessions=sessions)
        await cmd._cmd_session("list")
        out = capsys.readouterr().out
        assert "(no title)" in out

    @pytest.mark.asyncio
    async def test_list_roundtrip_load_and_delete(
        self, capsys: pytest.CaptureFixture
    ) -> None:
        sessions = [
            SessionRow(
                session_id=5,
                title="Roundtrip",
                created_at="2026-01-01",
                is_current=False,
                message_count=3,
            )
        ]
        cmd = _make_cmd(session_id=1, sessions=sessions)
        await cmd._cmd_session("list")
        out = capsys.readouterr().out
        data_line = next(line for line in out.splitlines() if "Roundtrip" in line)
        listed_id = int(data_line.lstrip().split()[0])
        assert listed_id == 5
        with patch.object(cmd, "_load_session") as mock_load:
            await cmd._cmd_session(f"load {listed_id}")
        mock_load.assert_called_once_with(listed_id)
        await cmd._cmd_session(f"delete {listed_id}")
        assert "deleted" in capsys.readouterr().out.lower()


class TestCmdSessionDelete:
    @pytest.mark.asyncio
    async def test_delete_success(self, capsys: pytest.CaptureFixture) -> None:
        cmd = _make_cmd(session_id=1)
        cmd._ctx.session.delete_session.return_value = True
        await cmd._cmd_session("delete 2")
        assert "deleted" in capsys.readouterr().out.lower()

    @pytest.mark.asyncio
    async def test_delete_not_found(self, capsys: pytest.CaptureFixture) -> None:
        cmd = _make_cmd(session_id=1)
        cmd._ctx.session.delete_session.return_value = False
        await cmd._cmd_session("delete 99")
        assert "not found" in capsys.readouterr().out.lower()

    @pytest.mark.asyncio
    async def test_delete_current_session_blocked(
        self, capsys: pytest.CaptureFixture
    ) -> None:
        cmd = _make_cmd(session_id=1)
        await cmd._cmd_session("delete 1")
        assert "Cannot delete" in capsys.readouterr().out
        cmd._ctx.session.delete_session.assert_not_called()

    @pytest.mark.asyncio
    async def test_delete_invalid_id(self, capsys: pytest.CaptureFixture) -> None:
        cmd = _make_cmd()
        with pytest.raises(CommandValidationError, match="Invalid session ID"):
            await cmd._cmd_session("delete abc")


class TestCmdSessionLoad:
    """Characterization tests for _session_load_safe — previously untested."""

    @pytest.mark.asyncio
    async def test_load_valid_id_calls_load_session(self) -> None:
        cmd = _make_cmd()
        with patch.object(cmd, "_load_session") as mock_load:
            await cmd._cmd_session("load 5")
        mock_load.assert_called_once_with(5)

    @pytest.mark.asyncio
    async def test_load_invalid_id_shows_validation_error(
        self, capsys: pytest.CaptureFixture
    ) -> None:
        cmd = _make_cmd()
        with patch.object(cmd, "_load_session") as mock_load:
            with pytest.raises(CommandValidationError, match="Invalid session ID"):
                await cmd._cmd_session("load abc")
        mock_load.assert_not_called()

    @pytest.mark.asyncio
    async def test_load_zero_id_shows_validation_error(
        self, capsys: pytest.CaptureFixture
    ) -> None:
        cmd = _make_cmd()
        with patch.object(cmd, "_load_session") as mock_load:
            with pytest.raises(CommandValidationError, match="Invalid session ID"):
                await cmd._cmd_session("load 0")
        mock_load.assert_not_called()


class TestLoadSessionViaTransitionService:
    """REQ-002/REQ-009: load goes through the service and reports four counts."""

    @staticmethod
    def _service(**kwargs):
        service = MagicMock()
        service.load = AsyncMock(**kwargs)
        return service

    @pytest.mark.asyncio
    async def test_load_uses_the_transition_service_and_reports_four_counts(
        self, capsys: pytest.CaptureFixture
    ) -> None:
        from agent.services.models import SessionRestoreResult

        cmd = _make_cmd()
        result = SessionRestoreResult(
            session_id=7, fetched=9, synthesized=2, dropped=1, restored=10
        )
        service = self._service(return_value=result)
        with patch(
            "agent.services.session_transition.SessionTransitionService.for_context",
            return_value=service,
        ) as for_context:
            await cmd._load_session(7)

        for_context.assert_called_once_with(cmd._ctx, view=cmd._out)
        service.load.assert_awaited_once_with(7)
        assert (
            "Session 7 loaded: 9 fetched, 2 synthesized, 1 dropped, 10 restored."
            in capsys.readouterr().out
        )

    @pytest.mark.asyncio
    async def test_not_found_is_reported_as_no_data(
        self, capsys: pytest.CaptureFixture
    ) -> None:
        from agent.services.exceptions import SessionNotFoundError

        cmd = _make_cmd()
        service = self._service(
            side_effect=SessionNotFoundError("Session 9 not found.")
        )
        with patch(
            "agent.services.session_transition.SessionTransitionService.for_context",
            return_value=service,
        ):
            await cmd._load_session(9)

        assert "Session 9 not found." in capsys.readouterr().out

    @pytest.mark.asyncio
    async def test_empty_session_is_reported_as_no_data(
        self, capsys: pytest.CaptureFixture
    ) -> None:
        from agent.services.exceptions import SessionNoMessagesError

        cmd = _make_cmd()
        service = self._service(
            side_effect=SessionNoMessagesError("Session 9 has no messages.")
        )
        with patch(
            "agent.services.session_transition.SessionTransitionService.for_context",
            return_value=service,
        ):
            await cmd._load_session(9)

        assert "Session 9 has no messages." in capsys.readouterr().out

    @pytest.mark.asyncio
    async def test_active_turn_refusal_is_reported_with_its_reason(
        self, capsys: pytest.CaptureFixture
    ) -> None:
        from agent.services.session_transition import SessionTransitionRefusedError

        cmd = _make_cmd()
        service = self._service(
            side_effect=SessionTransitionRefusedError("A turn is still running; wait.")
        )
        with patch(
            "agent.services.session_transition.SessionTransitionService.for_context",
            return_value=service,
        ):
            await cmd._load_session(3)

        out = capsys.readouterr().out
        assert "A turn is still running; wait." in out
        assert "loaded" not in out

    @pytest.mark.asyncio
    async def test_other_failures_propagate_after_the_service_rolled_back(self) -> None:
        cmd = _make_cmd()
        service = self._service(side_effect=RuntimeError("commit failed"))
        with (
            patch(
                "agent.services.session_transition.SessionTransitionService.for_context",
                return_value=service,
            ),
            pytest.raises(RuntimeError, match="commit failed"),
        ):
            await cmd._load_session(3)


class TestSessionListPendingPerSession:
    @pytest.mark.asyncio
    async def test_generating_is_shown_per_session_not_only_for_the_current_one(
        self, capsys: pytest.CaptureFixture
    ) -> None:
        sessions = [
            SessionRow(
                session_id=1,
                title="Current",
                created_at="t",
                is_current=True,
                message_count=0,
            ),
            SessionRow(
                session_id=2,
                title="Other",
                created_at="t",
                is_current=False,
                message_count=0,
            ),
        ]
        cmd = _make_cmd(session_id=1, sessions=sessions)
        cmd._ctx.session.is_title_pending.side_effect = lambda sid: sid == 2

        await cmd._cmd_session("list")

        out = capsys.readouterr().out
        lines = {
            int(line.split()[0].rstrip("*")): line
            for line in out.splitlines()
            if line.strip()[:1].isdigit()
        }
        assert "(generating...)" in lines[2]
        assert "Current" in lines[1]
        assert "(generating...)" not in lines[1]


class TestCmdSessionRename:
    @pytest.mark.asyncio
    async def test_rename_updates_title(self, capsys: pytest.CaptureFixture) -> None:
        cmd = _make_cmd()
        await cmd._cmd_session("rename My New Title")
        cmd._ctx.session.set_title.assert_called_once_with("My New Title")
        assert "renamed" in capsys.readouterr().out.lower()

    @pytest.mark.asyncio
    async def test_rename_without_active_session_prints_validation_error(
        self, capsys: pytest.CaptureFixture
    ) -> None:
        cmd = _make_cmd(session_id=None)
        cmd._ctx.session.set_title.return_value = False
        with pytest.raises(CommandValidationError, match="/session rename <title>"):
            await cmd._cmd_session("rename Should Fail")
        out = capsys.readouterr().out
        cmd._ctx.session.set_title.assert_called_once_with("Should Fail")
        assert "renamed" not in out.lower()


class TestCmdSessionUsage:
    @pytest.mark.asyncio
    async def test_unknown_subcommand_lists_every_defined_name(self) -> None:
        cmd = _make_cmd()
        with pytest.raises(UnknownSubcommandError) as excinfo:
            await cmd._cmd_session("unknown")
        assert excinfo.value.valid == tuple(
            spec.name for spec in command_def("/session").subcommands
        )

    @pytest.mark.asyncio
    async def test_empty_args_defaults_to_list(self) -> None:
        cmd = _make_cmd(sessions=[])
        await cmd._cmd_session("")
        cmd._ctx.session.list_sessions.assert_called_once()


class TestGenerateSessionTitle:
    @pytest.mark.asyncio
    async def test_fallback_empty_input_sets_new_session_title(self) -> None:
        from unittest.mock import patch

        cmd = _make_cmd()
        from agent.services.exceptions import SessionTitleGenerationError

        with patch(
            "agent.commands.session_title.SessionTitleService",
        ) as MockSvc:
            MockSvc.return_value.generate = AsyncMock(
                side_effect=SessionTitleGenerationError("test fail")
            )
            await cmd.generate_session_title("")

        cmd._ctx.session.set_generated_title.assert_called_with(
            "(New Session)", target=SessionTarget(1, 1)
        )

    @pytest.mark.asyncio
    async def test_fallback_long_input_truncates_with_ellipsis(self) -> None:
        from unittest.mock import patch

        cmd = _make_cmd()
        from agent.services.exceptions import SessionTitleGenerationError

        long_input = "a" * 40
        with patch(
            "agent.commands.session_title.SessionTitleService",
        ) as MockSvc:
            MockSvc.return_value.generate = AsyncMock(
                side_effect=SessionTitleGenerationError("test fail")
            )
            await cmd.generate_session_title(long_input)

        call_args = cmd._ctx.session.set_generated_title.call_args.args[0]
        assert call_args.endswith("...")
        assert len(call_args) <= 32

    @pytest.mark.asyncio
    async def test_fallback_short_input_uses_as_is(self) -> None:
        from unittest.mock import patch

        cmd = _make_cmd()
        from agent.services.exceptions import SessionTitleGenerationError

        with patch(
            "agent.commands.session_title.SessionTitleService",
        ) as MockSvc:
            MockSvc.return_value.generate = AsyncMock(
                side_effect=SessionTitleGenerationError("test fail")
            )
            await cmd.generate_session_title("Hello World")

        cmd._ctx.session.set_generated_title.assert_called_with(
            "Hello World", target=SessionTarget(1, 1)
        )

    @pytest.mark.asyncio
    async def test_pending_state_cleared_on_success(self) -> None:
        from unittest.mock import patch

        cmd = _make_cmd()
        with patch(
            "agent.commands.session_title.SessionTitleService",
        ) as MockSvc:
            MockSvc.return_value.generate = AsyncMock(return_value=None)
            await cmd.generate_session_title("hello")

        cmd._ctx.session.set_title_pending.assert_any_call(True, 1)
        cmd._ctx.session.set_title_pending.assert_called_with(False, 1)

    @pytest.mark.asyncio
    async def test_pending_state_cleared_on_failure(self) -> None:
        from unittest.mock import patch

        cmd = _make_cmd()
        from agent.services.exceptions import SessionTitleGenerationError

        with patch(
            "agent.commands.session_title.SessionTitleService",
        ) as MockSvc:
            MockSvc.return_value.generate = AsyncMock(
                side_effect=SessionTitleGenerationError("fail")
            )
            await cmd.generate_session_title("test")

        cmd._ctx.session.set_title_pending.assert_called_with(False, 1)


class TestGenerateSessionTitleVisibility:
    """audit_client.warning is called on fallback; fallback write DB error is handled."""

    @pytest.mark.asyncio
    async def test_fallback_records_the_event_and_logs_the_warning(self) -> None:
        from agent.services.exceptions import SessionTitleGenerationError

        cmd = _make_cmd()
        audit = cmd._ctx.audit
        with _captured_records("agent.commands.session_title") as records:
            with patch("agent.commands.session_title.SessionTitleService") as MockSvc:
                MockSvc.return_value.generate = AsyncMock(
                    side_effect=SessionTitleGenerationError("LLM error")
                )
                await cmd.generate_session_title("first user message")

        # Row 20: the failure is one contract record, and the warning route is the log line. The
        # record carries the vocabulary code, never the exception name or the raw reason.
        event = dataclasses.asdict(audit.events[0])
        assert event["event_type"] == "privileged_action"
        assert event["outcome"] == "error"
        assert event["error_code"] == "provider_error"
        assert event["details_json"]["generation"] == "1"
        assert event["session_id"] == "1"
        assert any(
            "Session title generation failed, using fallback" in r for r in records
        )
        assert any("generation=1" in r for r in records)
        assert "LLM error" not in " ".join(records)

    @pytest.mark.asyncio
    async def test_fallback_title_write_db_error_does_not_propagate(self) -> None:
        """If fallback write raises, the exception is logged but not re-raised."""
        import sqlite3
        from unittest.mock import patch

        from agent.services.exceptions import SessionTitleGenerationError

        cmd = _make_cmd()
        cmd._ctx.session.set_generated_title.side_effect = sqlite3.Error("disk full")

        with patch("agent.commands.session_title.SessionTitleService") as MockSvc:
            MockSvc.return_value.generate = AsyncMock(
                side_effect=SessionTitleGenerationError("fail")
            )
            await cmd.generate_session_title("hello")

        cmd._ctx.session.set_title_pending.assert_called_with(False, 1)


class TestGenerateSessionTitleTargeting:
    """REQ-004/REQ-005: writes follow the captured target; logs and audit stay redacted."""

    SECRET_INPUT = "my confidential launch plan for the quarter that is long enough"
    SECRET_REASON = "internal-host-10.1.2.3 refused"

    @staticmethod
    def _failing_service(reason: str):
        from agent.services.exceptions import SessionTitleGenerationError

        err = SessionTitleGenerationError(reason)
        err.__cause__ = ConnectionError(reason)
        return AsyncMock(side_effect=err)

    @pytest.mark.asyncio
    async def test_fallback_title_goes_to_the_captured_target_not_the_current_session(
        self,
    ) -> None:
        from agent.bg_task_monitor import TaskIdentity, bind_task_identity

        cmd = _make_cmd(session_id=2)  # the live session moved on to 2
        identity = TaskIdentity("session_title", "i-1", 1, 1)  # task created in 1

        with (
            patch("agent.commands.session_title.SessionTitleService") as MockSvc,
            bind_task_identity(identity),
        ):
            MockSvc.return_value.generate = self._failing_service("x")
            await cmd.generate_session_title("Hello")

        session = cmd._ctx.session
        session.set_generated_title.assert_called_once_with(
            "Hello", target=SessionTarget(1, 1)
        )
        session.set_title_pending.assert_any_call(True, 1)
        session.set_title_pending.assert_called_with(False, 1)
        assert all(
            call.args[1] == 1 for call in session.set_title_pending.call_args_list
        )

    @pytest.mark.asyncio
    async def test_audit_and_warning_carry_no_title_text_and_no_raw_reason(
        self,
    ) -> None:
        cmd = _make_cmd()
        with _captured_records("agent.commands.session_title") as records:
            with patch("agent.commands.session_title.SessionTitleService") as MockSvc:
                MockSvc.return_value.generate = self._failing_service(
                    self.SECRET_REASON
                )
                await cmd.generate_session_title(self.SECRET_INPUT)

        # Row 20: the record carries the vocabulary code, the log line keeps the exception name.
        # Both routes must stay free of the title text and the raw failure reason.
        event = dataclasses.asdict(cmd._ctx.audit.events[0])
        assert event["event_type"] == "privileged_action"
        assert event["outcome"] == "error"
        assert event["error_code"] == "provider_error"
        assert event["details_json"]["generation"] == "1"
        assert event["session_id"] == "1"
        line = next(r for r in records if "Session title generation failed" in r)
        assert "ConnectionError" in line
        everything = " ".join([json.dumps(event, sort_keys=True), *records])
        assert "confidential" not in everything
        assert "10.1.2.3" not in everything

    @pytest.mark.asyncio
    async def test_stale_fallback_write_is_not_audited(self) -> None:
        cmd = _make_cmd()
        cmd._ctx.session.set_generated_title.return_value = (
            False  # target no longer current
        )
        with patch("agent.commands.session_title.SessionTitleService") as MockSvc:
            MockSvc.return_value.generate = self._failing_service("x")
            await cmd.generate_session_title("Hello")

        # Only the persisted fallback is recorded, so a stale write leaves no event.
        assert not cmd._ctx.audit.events
        cmd._ctx.session.set_title_pending.assert_called_with(False, 1)

    @pytest.mark.asyncio
    async def test_title_flow_refuses_write_after_midcall_session_change(self) -> None:
        """Pending flag, the one write, and the audit decision all name session 1."""
        import orjson

        class _AdvancingSession:
            """Stateful fake whose live identity advances to session 2 mid-call."""

            def __init__(self) -> None:
                self.session_id: int | None = 1
                self.generation = 1
                self.titles: dict[int, str] = {}
                self.title_writes: list[tuple[str, SessionTarget | None]] = []
                self.pending: list[tuple[bool, int | None]] = []

            def capture_target(self) -> SessionTarget:
                return SessionTarget(self.session_id, self.generation)

            def advance(self) -> None:
                self.session_id = 2
                self.generation = 2

            def set_title_pending(
                self, pending: bool, session_id: int | None = None
            ) -> None:
                self.pending.append((pending, session_id))

            def needs_title(self, session_id: int) -> bool:
                return session_id not in self.titles

            def set_generated_title(self, title: str, *, target: SessionTarget) -> bool:
                self.title_writes.append((title, target))
                if target != SessionTarget(self.session_id, self.generation):
                    return False  # stale target: refused, nothing written
                self.titles[cast("int", self.session_id)] = title
                return True

        fake = _AdvancingSession()
        cmd = _make_cmd(session_id=1)
        cmd._ctx.session = fake

        # The real SessionTitleGen and the real service run; only the HTTP
        # client is faked, and its side effect advances the fake mid-call.
        cfg_llm = cmd._ctx.cfg.llm
        cfg_llm.llm_url = "http://llm.test"
        cfg_llm.title_llm_temperature = 0.3
        cfg_llm.title_llm_max_tokens = 32
        resp = MagicMock()
        resp.raise_for_status = MagicMock()
        resp.content = orjson.dumps(
            {"choices": [{"message": {"content": "My Session Title"}}]}
        )

        def _advance_then_respond(*_args: object, **_kwargs: object) -> MagicMock:
            fake.advance()
            return resp

        cmd._ctx.services_required.http.post = AsyncMock(
            side_effect=_advance_then_respond
        )

        await cmd.generate_session_title("hello")

        # One write, against the captured target, never against None.
        assert len(fake.title_writes) == 1
        title, target = fake.title_writes[0]
        assert title == "My Session Title"
        assert target is not None and target == SessionTarget(1, 1)

        # The pending flag names the same captured session throughout.
        assert (True, 1) in fake.pending
        assert fake.pending[-1] == (False, 1)
        assert all(session_id == 1 for _, session_id in fake.pending)

        # A refused success-path write audits nothing: no fallback event.
        assert not cmd._ctx.audit.events

        # The fake really advanced, so the refusal is meaningful and session 2
        # carries no title (no write ever persisted anywhere).
        assert fake.session_id == 2
        assert fake.titles == {}


# ── /session health ─────────────────────────────────────────────────────────────


class TestCmdSessionHealth:
    @pytest.mark.asyncio
    async def test_health_prints_metrics(self, capsys: pytest.CaptureFixture) -> None:
        from unittest.mock import patch

        from agent.services.models import DbHealth

        cmd = _make_cmd()
        with patch("agent.commands.db_session_ops.DbMaintenanceService") as MockSvc:
            mock_svc = MagicMock()
            mock_svc.health.return_value = DbHealth(
                integrity_ok=True, wal_pages=0, size_bytes=10240
            )
            MockSvc.return_value = mock_svc
            await cmd._cmd_session("health")
            out = capsys.readouterr().out
            assert "integrity_ok" in out
            assert "True" in out

    @pytest.mark.asyncio
    async def test_health_error_raises(self) -> None:
        import sqlite3
        from unittest.mock import patch

        cmd = _make_cmd()
        with patch("agent.commands.db_session_ops.DbMaintenanceService") as MockSvc:
            mock_svc = MagicMock()
            mock_svc.health.side_effect = sqlite3.Error("health error")
            MockSvc.return_value = mock_svc
            with pytest.raises(sqlite3.Error, match="health error"):
                await cmd._cmd_session("health")


# ── /session checkpoint ─────────────────────────────────────────────────────────


class TestCmdSessionCheckpoint:
    @pytest.mark.asyncio
    async def test_checkpoint_success(self, capsys: pytest.CaptureFixture) -> None:
        from unittest.mock import patch

        from agent.services.models import DbCheckpointResult

        cmd = _make_cmd()
        with patch("agent.commands.db_session_ops.DbMaintenanceService") as MockSvc:
            mock_svc = MagicMock()
            mock_svc.checkpoint.return_value = DbCheckpointResult(
                mode="TRUNCATE", pages_written=10
            )
            MockSvc.return_value = mock_svc
            await cmd._cmd_session("checkpoint")
            out = capsys.readouterr().out
            assert "complete" in out.lower()

    @pytest.mark.asyncio
    async def test_checkpoint_with_mode(self, capsys: pytest.CaptureFixture) -> None:
        from unittest.mock import patch

        from agent.services.models import DbCheckpointResult

        cmd = _make_cmd()
        with patch("agent.commands.db_session_ops.DbMaintenanceService") as MockSvc:
            mock_svc = MagicMock()
            mock_svc.checkpoint.return_value = DbCheckpointResult(
                mode="FULL", pages_written=5
            )
            MockSvc.return_value = mock_svc
            await cmd._cmd_session("checkpoint FULL")
            out = capsys.readouterr().out
            assert "complete" in out.lower()


# ── /session vacuum ─────────────────────────────────────────────────────────────


class TestCmdSessionVacuum:
    @pytest.mark.asyncio
    async def test_vacuum_success(self, capsys: pytest.CaptureFixture) -> None:
        from unittest.mock import patch

        from agent.services.models import DbVacuumResult

        cmd = _make_cmd()
        with patch("agent.commands.db_session_ops.DbMaintenanceService") as MockSvc:
            mock_svc = MagicMock()
            mock_svc.vacuum.return_value = DbVacuumResult(mode="STRICT")
            MockSvc.return_value = mock_svc
            await cmd._cmd_session("vacuum")
            out = capsys.readouterr().out
            job = _reported_job(out, cmd._ctx.services.job_registry)
            assert job.operation == "vacuum"
            # The guard is the approval for this operation; the fixture grants it.
            assert job.state is JobState.COMPLETED
            assert "completed" in out.lower()

    @pytest.mark.asyncio
    async def test_vacuum_error_raises(self) -> None:
        import sqlite3
        from unittest.mock import patch

        cmd = _make_cmd()
        with patch("agent.commands.db_session_ops.DbMaintenanceService") as MockSvc:
            mock_svc = MagicMock()
            mock_svc.vacuum.side_effect = sqlite3.Error("vac error")
            MockSvc.return_value = mock_svc
            with pytest.raises(sqlite3.Error, match="vac error"):
                await cmd._cmd_session("vacuum")


# ── /session purge ──────────────────────────────────────────────────────────────


class TestCmdSessionPurge:
    @pytest.mark.asyncio
    async def test_purge_success(self, capsys: pytest.CaptureFixture) -> None:
        from unittest.mock import patch

        from agent.services.models import DbPurgeResult

        cmd = _make_cmd()
        with patch("agent.commands.db_session_ops.DbMaintenanceService") as MockSvc:
            mock_svc = MagicMock()
            mock_svc.purge.return_value = DbPurgeResult(sessions_removed=8)
            MockSvc.return_value = mock_svc
            await cmd._cmd_session("purge")
            out = capsys.readouterr().out
            job = _reported_job(out, cmd._ctx.services.job_registry)
            assert job.operation == "purge"
            assert job.state is JobState.COMPLETED
            assert "8" in out

    @pytest.mark.asyncio
    async def test_purge_with_max_sessions(self, capsys: pytest.CaptureFixture) -> None:
        from unittest.mock import patch

        from agent.services.models import DbPurgeResult

        cmd = _make_cmd()
        with patch("agent.commands.db_session_ops.DbMaintenanceService") as MockSvc:
            mock_svc = MagicMock()
            mock_svc.purge.return_value = DbPurgeResult(sessions_removed=0)
            MockSvc.return_value = mock_svc
            await cmd._cmd_session("purge --max-sessions 10")
            job = _reported_job(capsys.readouterr().out, cmd._ctx.services.job_registry)
            # The run receives the job's own cancellation event, not one it created.
            mock_svc.purge.assert_called_once_with(
                10, None, current_session_id=1, stop=job.stop_event
            )

    @pytest.mark.asyncio
    async def test_purge_with_max_age_days(self, capsys: pytest.CaptureFixture) -> None:
        from unittest.mock import patch

        from agent.services.models import DbPurgeResult

        cmd = _make_cmd()
        with patch("agent.commands.db_session_ops.DbMaintenanceService") as MockSvc:
            mock_svc = MagicMock()
            mock_svc.purge.return_value = DbPurgeResult(sessions_removed=0)
            MockSvc.return_value = mock_svc
            await cmd._cmd_session("purge --max-age-days 30")
            job = _reported_job(capsys.readouterr().out, cmd._ctx.services.job_registry)
            mock_svc.purge.assert_called_once_with(
                None, 30, current_session_id=1, stop=job.stop_event
            )

    @pytest.mark.asyncio
    async def test_purge_error_raises(self) -> None:
        import sqlite3
        from unittest.mock import patch

        cmd = _make_cmd()
        with patch("agent.commands.db_session_ops.DbMaintenanceService") as MockSvc:
            mock_svc = MagicMock()
            mock_svc.purge.side_effect = sqlite3.Error("purge error")
            MockSvc.return_value = mock_svc
            with pytest.raises(sqlite3.Error, match="purge error"):
                await cmd._cmd_session("purge")

    @pytest.mark.asyncio
    async def test_purge_non_numeric_max_sessions_rejected(
        self, capsys: pytest.CaptureFixture
    ) -> None:
        """A non-numeric --max-sessions value is rejected; purge is not called."""
        from unittest.mock import patch

        from agent.services.models import DbPurgeResult

        cmd = _make_cmd()
        registry = cmd._ctx.services.job_registry
        register_spy = MagicMock(wraps=registry.register)
        registry.register = register_spy
        with patch("agent.commands.db_session_ops.DbMaintenanceService") as MockSvc:
            mock_svc = MagicMock()
            mock_svc.purge.return_value = DbPurgeResult(sessions_removed=0)
            MockSvc.return_value = mock_svc
            with pytest.raises(CommandValidationError, match="/session purge"):
                await cmd._cmd_session("purge --max-sessions not-a-number")
            mock_svc.purge.assert_not_called()
            # No job was registered and no approval was asked (REQ-001).
            register_spy.assert_not_called()
            cmd._job_runner._confirm_for_job.assert_not_called()
            out = capsys.readouterr().out
            assert not any(line.startswith("  job ") for line in out.splitlines())

    @pytest.mark.asyncio
    async def test_purge_non_numeric_max_age_days_rejected(
        self, capsys: pytest.CaptureFixture
    ) -> None:
        """A non-numeric --max-age-days value is rejected; purge is not called."""
        from unittest.mock import patch

        from agent.services.models import DbPurgeResult

        cmd = _make_cmd()
        registry = cmd._ctx.services.job_registry
        register_spy = MagicMock(wraps=registry.register)
        registry.register = register_spy
        with patch("agent.commands.db_session_ops.DbMaintenanceService") as MockSvc:
            mock_svc = MagicMock()
            mock_svc.purge.return_value = DbPurgeResult(sessions_removed=0)
            MockSvc.return_value = mock_svc
            with pytest.raises(CommandValidationError, match="/session purge"):
                await cmd._cmd_session("purge --max-age-days not-a-number")
            mock_svc.purge.assert_not_called()
            # No job was registered and no approval was asked (REQ-001).
            register_spy.assert_not_called()
            cmd._job_runner._confirm_for_job.assert_not_called()
            out = capsys.readouterr().out
            assert not any(line.startswith("  job ") for line in out.splitlines())

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        "args",
        [
            "purge --max-sessions",
            "purge --max-age-days",
            "purge --max-sessions -3",
            "purge --max-age-days -1",
        ],
    )
    async def test_purge_bare_flag_or_negative_rejected(
        self, args: str, capsys: pytest.CaptureFixture
    ) -> None:
        """A bare flag (True) or a negative value is rejected; purge is not called."""
        from unittest.mock import patch

        cmd = _make_cmd()
        registry = cmd._ctx.services.job_registry
        register_spy = MagicMock(wraps=registry.register)
        registry.register = register_spy
        with patch("agent.commands.db_session_ops.DbMaintenanceService") as MockSvc:
            mock_svc = MagicMock()
            MockSvc.return_value = mock_svc
            with pytest.raises(CommandValidationError, match="/session purge"):
                await cmd._cmd_session(args)
            mock_svc.purge.assert_not_called()
            # No job was registered and no approval was asked (REQ-001).
            register_spy.assert_not_called()
            cmd._job_runner._confirm_for_job.assert_not_called()
            out = capsys.readouterr().out
            assert not any(line.startswith("  job ") for line in out.splitlines())


class TestCmdSessionPurgeKeepsActive:
    @pytest.mark.asyncio
    async def test_purge_keeps_current_session_end_to_end(
        self, capsys: pytest.CaptureFixture
    ) -> None:
        import sqlite3
        from unittest.mock import patch

        from tests.db.test_db_maintenance import _SESSION_SCHEMA, _FakeDB

        # _cmd_session dispatches purge through asyncio.to_thread, so the
        # in-memory connection must be usable from the executor thread.
        conn = sqlite3.connect(":memory:", check_same_thread=False)
        # The service's postcondition counts through `count_table`, which reads the count by
        # column name, so the stand-in connection carries the row factory it asks for.
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys=ON")
        conn.executescript(_SESSION_SCHEMA)
        for title, created_at in [
            ("active", "2000-01-01 00:00:00"),  # session_id 1 = ctx session
            ("old", "2000-01-02 00:00:00"),  # expired decoy
            ("fresh", "2099-01-01 00:00:00"),
        ]:
            conn.execute(
                "INSERT INTO sessions (title, created_at) VALUES (?, ?)",
                (title, created_at),
            )
        conn.commit()
        db = _FakeDB(conn)
        cmd = _make_cmd(session_id=1)
        with patch("agent.services.db_maintenance_service.SQLiteHelper") as MockHelper:
            helper = MagicMock()
            helper.open.return_value.__enter__.return_value = db
            MockHelper.return_value = helper
            await cmd._cmd_session("purge --max-age-days 1")  # real service + ops
        out = capsys.readouterr().out
        job = _reported_job(out, cmd._ctx.services.job_registry)
        assert job.operation == "purge"
        assert job.state is JobState.COMPLETED
        assert "kept_active_session" in out and "1" in out
        assert db.conn is not None
        survived = {r[0] for r in db.conn.execute("SELECT session_id FROM sessions")}
        assert survived == {1, 3}  # decoy deleted; guarded row survives

        # The counts the message reports are the postcondition read after the commit, so
        # they are the rows the connection still holds rather than what the run assumed
        # while it was deleting (row 42, step 1).
        reported = {
            line[2:].split(":", 1)[0].strip(): line.split(":", 1)[1].strip()
            for line in out.splitlines()
            if line.startswith("  ") and ":" in line and not line.startswith("  job ")
        }
        assert reported["rows_before"] == "3"
        assert reported["rows_after"] == str(len(survived))
        assert job.verified is True


class TestCmdSessionJobRecords:
    """Row 42, steps 2 and 3: a maintenance call records a job and reports its state.

    The message is read from the job record, so a run that was stopped reports
    `cancelled` and never a success line.
    """

    @pytest.mark.asyncio
    async def test_maintenance_call_records_a_job_and_reports_its_state(
        self, capsys: pytest.CaptureFixture
    ) -> None:
        from unittest.mock import patch

        from agent.services.models import DbPurgeResult

        cmd = _make_cmd()
        registry = cmd._ctx.services.job_registry
        with patch("agent.commands.db_session_ops.DbMaintenanceService") as MockSvc:
            mock_svc = MagicMock()
            mock_svc.purge.return_value = DbPurgeResult(sessions_removed=2)
            MockSvc.return_value = mock_svc
            await cmd._cmd_session("purge")
            out = capsys.readouterr().out

        job = _reported_job(out, registry)
        assert job.operation == "purge"
        assert job.store is StoreTarget.SESSION
        target = cmd._ctx.session.capture_target()
        assert job.session_target == f"{target.session_id}:{target.generation}"
        assert job.state is JobState.COMPLETED

    @pytest.mark.asyncio
    async def test_run_stopped_at_a_progress_callback_reports_cancelled(
        self, capsys: pytest.CaptureFixture
    ) -> None:
        import sqlite3
        from unittest.mock import patch

        from tests.db.test_db_maintenance import _SESSION_SCHEMA, _FakeDB

        conn = sqlite3.connect(":memory:", check_same_thread=False)
        # The service's postcondition counts through `count_table`, which reads the count by
        # column name, so the stand-in connection carries the row factory it asks for.
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys=ON")
        conn.executescript(_SESSION_SCHEMA)
        conn.execute(
            "INSERT INTO sessions (title, created_at) VALUES ('old', '2000-01-01 00:00:00')"
        )
        conn.commit()
        db = _FakeDB(conn)

        def cancelling_handler(
            stop: threading.Event, *, check_every: int = 1000
        ) -> None:
            """The cancellation arrives while the run is in progress, at the next statement."""
            _FakeDB.interrupt_when(db, stop, check_every=check_every)
            stop.set()

        db.interrupt_when = cancelling_handler

        cmd = _make_cmd(session_id=1)
        registry = cmd._ctx.services.job_registry
        with patch("agent.services.db_maintenance_service.SQLiteHelper") as MockHelper:
            helper = MagicMock()
            helper.open.return_value.__enter__.return_value = db
            MockHelper.return_value = helper
            await cmd._cmd_session("purge --max-age-days 1")

        out = capsys.readouterr().out
        job = _reported_job(out, registry)
        assert job.operation == "purge"
        assert job.state is JobState.CANCELLED
        assert "success" not in out.lower()

    @pytest.mark.asyncio
    async def test_run_that_did_not_measure_its_postcondition_is_not_reported_success(
        self, capsys: pytest.CaptureFixture
    ) -> None:
        """REQ-004: the outcome is the job record, so an unverified run cannot read as success.

        The postcondition here shows pages left to reclaim, which is the state the record
        carries; the message reports the job, not a fixed success string.
        """
        from unittest.mock import patch

        from agent.services.models import DbVacuumResult

        cmd = _make_cmd()
        registry = cmd._ctx.services.job_registry
        with patch("agent.commands.db_session_ops.DbMaintenanceService") as MockSvc:
            mock_svc = MagicMock()
            mock_svc.vacuum.return_value = DbVacuumResult(
                mode="STRICT",
                page_count_before=12,
                page_count_after=12,
                pages_reclaimed=0,
                verified=False,
            )
            MockSvc.return_value = mock_svc
            await cmd._cmd_session("vacuum")
            out = capsys.readouterr().out

        job = _reported_job(out, registry)
        assert job.verified is False
        assert "success" not in out.lower()


# ── Ctrl-C during a maintenance job ────────────────────────────────────────────────


@pytest.fixture
def job_input_controller() -> Iterator[ReplInputController]:
    """Give one case the shared controller the signal handler reaches, then drop it.

    The interrupt cases move the controller state, so the instance does not outlive
    the case (Plan Risks).
    """
    reset_input_controller()
    try:
        yield get_input_controller()
    finally:
        reset_input_controller()


class TestCmdSessionJobInterrupt:
    """REQ-001, REQ-002, REQ-003: Ctrl-C cancels the job, not the awaiting command.

    The interrupt arrives through the process-shared controller, exactly as the
    signal handler reaches it while the command awaits the worker thread.
    """

    @pytest.mark.asyncio
    async def test_ctrl_c_during_a_cooperative_job_cancels_the_job(
        self,
        capsys: pytest.CaptureFixture,
        job_input_controller: ReplInputController,
    ) -> None:
        from agent.services.models import DbPurgeResult

        cmd = _make_cmd()
        registry = cmd._ctx.services.job_registry
        started = threading.Event()

        def fake_purge(*args: object, **kwargs: object) -> DbPurgeResult:
            """Wait for the job's own stop event, as the cooperative run does."""
            stop = kwargs["stop"]
            assert isinstance(stop, threading.Event)
            started.set()
            return DbPurgeResult(
                sessions_removed=0,
                verified=False,
                interrupted=stop.wait(timeout=5.0),
            )

        with patch("agent.commands.db_session_ops.DbMaintenanceService") as MockSvc:
            mock_svc = MagicMock()
            mock_svc.purge.side_effect = fake_purge
            MockSvc.return_value = mock_svc
            task = asyncio.create_task(cmd._cmd_session("purge --max-age-days 1"))
            await asyncio.to_thread(started.wait, 5.0)
            action = job_input_controller.handle_interrupt()
            assert action is InterruptAction.CANCEL_JOB
            await task

        out = capsys.readouterr().out
        job = _reported_job(out, registry)
        # AC-1: the stop event the run received is the one the interrupt set.
        assert job.stop_event.is_set()
        assert job.state is JobState.CANCELLED
        assert job.verified is False
        assert "success" not in out.lower()
        # AC-2: the command ran to its own report and the state is restored.
        assert job_input_controller.state is InputState.PROMPT

    @pytest.mark.asyncio
    async def test_the_job_state_is_entered_and_restored_on_completion(
        self, job_input_controller: ReplInputController
    ) -> None:
        from agent.services.models import DbPurgeResult

        cmd = _make_cmd()
        started = threading.Event()
        release = threading.Event()

        def fake_purge(*args: object, **kwargs: object) -> DbPurgeResult:
            """Hold the worker open so the state is read while the job runs."""
            started.set()
            release.wait(timeout=5.0)
            return DbPurgeResult(sessions_removed=1, verified=True)

        with patch("agent.commands.db_session_ops.DbMaintenanceService") as MockSvc:
            mock_svc = MagicMock()
            mock_svc.purge.side_effect = fake_purge
            MockSvc.return_value = mock_svc
            task = asyncio.create_task(cmd._cmd_session("purge --max-age-days 1"))
            await asyncio.to_thread(started.wait, 5.0)
            # AC-2: the running job owns the interrupt state.
            assert job_input_controller.state is InputState.JOB
            release.set()
            await task

        assert job_input_controller.state is InputState.PROMPT

    @pytest.mark.asyncio
    async def test_the_job_state_is_restored_when_the_run_raises(
        self, job_input_controller: ReplInputController
    ) -> None:
        cmd = _make_cmd()
        started = threading.Event()
        release = threading.Event()

        def fake_purge(*args: object, **kwargs: object) -> object:
            """Fail after the release, so the failure path is the one under test."""
            started.set()
            release.wait(timeout=5.0)
            raise RuntimeError("worker failed")

        with patch("agent.commands.db_session_ops.DbMaintenanceService") as MockSvc:
            mock_svc = MagicMock()
            mock_svc.purge.side_effect = fake_purge
            MockSvc.return_value = mock_svc
            task = asyncio.create_task(cmd._cmd_session("purge --max-age-days 1"))
            await asyncio.to_thread(started.wait, 5.0)
            assert job_input_controller.state is InputState.JOB
            release.set()
            with pytest.raises(RuntimeError):
                await task

        assert job_input_controller.state is InputState.PROMPT

    @pytest.mark.asyncio
    async def test_ctrl_c_during_a_not_cancelable_job_prints_the_refusal(
        self,
        capsys: pytest.CaptureFixture,
        job_input_controller: ReplInputController,
    ) -> None:
        from agent.services.models import DbVacuumResult

        cmd = _make_cmd()
        registry = cmd._ctx.services.job_registry
        started = threading.Event()
        release = threading.Event()

        def fake_vacuum(*args: object, **kwargs: object) -> DbVacuumResult:
            """A single statement with no progress callback, ended by the release."""
            started.set()
            release.wait(timeout=5.0)
            return DbVacuumResult(
                mode="STRICT",
                page_count_before=12,
                page_count_after=10,
                pages_reclaimed=2,
                verified=True,
            )

        with patch("agent.commands.db_session_ops.DbMaintenanceService") as MockSvc:
            mock_svc = MagicMock()
            mock_svc.vacuum.side_effect = fake_vacuum
            MockSvc.return_value = mock_svc
            task = asyncio.create_task(cmd._cmd_session("vacuum"))
            await asyncio.to_thread(started.wait, 5.0)
            action = job_input_controller.handle_interrupt()
            assert action is InterruptAction.CANCEL_JOB
            release.set()
            await task

        out = capsys.readouterr().out
        job = _reported_job(out, registry)
        # AC-3: the registry refused, so the job ended with its own result.
        assert job.operation == "vacuum"
        assert job.stop_event.is_set() is False
        assert job.state is JobState.COMPLETED
        assert job.verified is True
        assert f"job {job.job_id}: operation cannot be interrupted" in out
        assert job_input_controller.state is InputState.PROMPT


# ── /session retention ─────────────────────────────────────────────────────────────


class TestCmdSessionRetention:
    """AC-06, AC-07: the dispatch records the declared profile and renders the run's counts.

    The service is mocked here because this module asserts the command and job path; the
    engine's eligibility behavior is asserted by tests/db/test_episodic_retention.py.
    """

    @pytest.mark.asyncio
    async def test_retention_run_records_the_declared_profile_and_reports_counts(
        self, capsys: pytest.CaptureFixture
    ) -> None:
        from unittest.mock import patch

        from agent.services.models import RetentionRunResult
        from db.episodic_retention import EpisodicRetentionPolicy

        cmd = _make_cmd()
        registry = cmd._ctx.services.job_registry
        with patch("agent.commands.db_session_ops.DbMaintenanceService") as MockSvc:
            mock_svc = MagicMock()
            mock_svc.run_retention.return_value = RetentionRunResult(
                result="completed",
                deleted=7,
                blocked=2,
                verified=True,
            )
            MockSvc.return_value = mock_svc
            await cmd._cmd_session("retention")
            out = capsys.readouterr().out
            call = mock_svc.run_retention.call_args

        job = _reported_job(out, registry)
        assert job.operation == "retention"
        # The profile is the approval the operation carries, not the command line's flag.
        assert job.approval_level is ApprovalLevel.CONFIRM
        assert job.store is StoreTarget.SESSION
        assert job.state is JobState.COMPLETED
        # The run receives the job's own cancellation event, as the other write runs do.
        assert call.kwargs["stop"] is job.stop_event
        # The policy is the one built from the configured values, not a run-local default.
        assert call.args[0] == EpisodicRetentionPolicy(
            periods=MEMORY_RETENTION_DEFAULTS["memory_episodic_retention_periods"],
            batch_size=MEMORY_RETENTION_DEFAULTS[
                "memory_episodic_retention_batch_size"
            ],
            max_rows_per_cycle=MEMORY_RETENTION_DEFAULTS[
                "memory_episodic_retention_max_rows_per_cycle"
            ],
            importance_threshold=MEMORY_RETENTION_DEFAULTS[
                "memory_episodic_retention_importance_threshold"
            ],
            recurrence_step=MEMORY_RETENTION_DEFAULTS[
                "memory_episodic_retention_recurrence_step"
            ],
        )
        assert "7" in out
        assert "2" in out

    @pytest.mark.asyncio
    async def test_second_retention_run_is_refused_naming_the_running_job(
        self, capsys: pytest.CaptureFixture
    ) -> None:
        """REQ-001: the session store already has a writer, so the run is refused, not queued."""
        from unittest.mock import patch

        cmd = _make_cmd()
        registry = cmd._ctx.services.job_registry
        running = registry.register(operation="retention", store=StoreTarget.SESSION)
        registry.authorize(running, confirmed=True)
        registry.start(running)

        with patch("agent.commands.db_session_ops.DbMaintenanceService") as MockSvc:
            mock_svc = MagicMock()
            MockSvc.return_value = mock_svc
            await cmd._cmd_session("retention")
            out = capsys.readouterr().out

        mock_svc.run_retention.assert_not_called()
        assert running.job_id in out
        assert registry.lookup(running.job_id) is running
        assert running.state is JobState.RUNNING


# ── /session recover ────────────────────────────────────────────────────────────


class TestCmdSessionRecover:
    def _make_recovery_result(
        self, success: bool, action: str = "vacuum"
    ) -> DbRecoverResult:
        """Build the result object the recovery operation returns, not a stand-in."""
        return DbRecoverResult(
            integrity_ok=success,
            recovered=action == "restored",
            detail="integrity ok" if success else "integrity failed",
        )

    @pytest.mark.asyncio
    async def test_recover_success(self, capsys: pytest.CaptureFixture) -> None:
        from unittest.mock import patch

        cmd = _make_cmd()
        with patch("agent.commands.db_session_ops.DbMaintenanceService") as MockSvc:
            mock_svc = MagicMock()
            mock_svc.recover_session.return_value = self._make_recovery_result(True)
            MockSvc.return_value = mock_svc
            await cmd._cmd_session("recover")
            out = capsys.readouterr().out
            job = _reported_job(out, cmd._ctx.services.job_registry)
            assert job.operation == "recover"
            assert job.state is JobState.COMPLETED
            assert "integrity ok" in out

    @pytest.mark.asyncio
    async def test_recover_with_backup_path(
        self, capsys: pytest.CaptureFixture
    ) -> None:
        from unittest.mock import patch

        cmd = _make_cmd()
        transition = MagicMock()
        transition.restart_after_restore = AsyncMock(return_value=2)
        with (
            patch("agent.commands.db_session_ops.DbMaintenanceService") as MockSvc,
            patch(
                "agent.services.session_transition.SessionTransitionService.for_context",
                return_value=transition,
            ),
        ):
            mock_svc = MagicMock()
            mock_svc.recover_session.return_value = self._make_recovery_result(
                True, "restored"
            )
            MockSvc.return_value = mock_svc
            await cmd._cmd_session("recover /path/to/backup.db")
            out = capsys.readouterr().out
            mock_svc.recover_session.assert_called_once_with(
                "/path/to/backup.db", stop=ANY
            )
            job = _reported_job(out, cmd._ctx.services.job_registry)
            assert job.operation == "recover"
            assert job.state is JobState.COMPLETED
            assert "recovered" in out

    @pytest.mark.asyncio
    async def test_recover_failure(self, capsys: pytest.CaptureFixture) -> None:
        from unittest.mock import patch

        cmd = _make_cmd()
        with patch("agent.commands.db_session_ops.DbMaintenanceService") as MockSvc:
            mock_svc = MagicMock()
            mock_svc.recover_session.return_value = self._make_recovery_result(
                False, "no_backup"
            )
            MockSvc.return_value = mock_svc
            await cmd._cmd_session("recover")
            out = capsys.readouterr().out
            assert (
                "no_backup" in out.lower()
                or "failed" in out.lower()
                or "usage" in out.lower()
            )

    @pytest.mark.asyncio
    async def test_recover_error_raises(self, capsys: pytest.CaptureFixture) -> None:
        from unittest.mock import patch

        cmd = _make_cmd()
        with patch("agent.commands.db_session_ops.DbMaintenanceService") as MockSvc:
            mock_svc = MagicMock()
            mock_svc.recover_session.side_effect = Exception("fail")
            MockSvc.return_value = mock_svc
            try:
                await cmd._cmd_session("recover")
                out = capsys.readouterr().out
                assert "fail" in out.lower() or "error" in out.lower()
            except Exception as e:  # noqa: BLE001 — asserting on error message; the exact exception type raised by the command handler is not under test
                assert "fail" in str(e)


class TestCmdSessionRagRecover:
    @pytest.mark.asyncio
    async def test_confirmed_run_passes_the_backup_path(
        self, capsys: pytest.CaptureFixture
    ) -> None:
        from unittest.mock import patch

        cmd = _make_cmd()
        with patch("agent.commands.cmd_session.RagMaintenanceService") as MockSvc:
            MockSvc.return_value.recover.return_value = DbRecoverResult(
                integrity_ok=True, recovered=True, detail="restored", verified=True
            )
            await cmd._cmd_session("rag-recover /path/to/backup.db")
            args, kwargs = MockSvc.return_value.recover.call_args
        assert args == ("/path/to/backup.db",)
        assert isinstance(kwargs["stop"], threading.Event)
        job = _reported_job(capsys.readouterr().out, cmd._ctx.services.job_registry)
        assert (job.operation, job.state) == ("recover", JobState.COMPLETED)

    @pytest.mark.asyncio
    async def test_unconfirmed_run_does_not_recover(self) -> None:
        from unittest.mock import patch

        cmd = _make_cmd(confirmed=False)
        with patch("agent.commands.cmd_session.RagMaintenanceService") as MockSvc:
            await cmd._cmd_session("rag-recover /path/to/backup.db")
            MockSvc.return_value.recover.assert_not_called()


# ── /session stats ──────────────────────────────────────────────────────────────


class TestCmdSessionStats:
    @pytest.mark.asyncio
    async def test_stats_prints_counts(self, capsys: pytest.CaptureFixture) -> None:
        from unittest.mock import patch

        from agent.services.models import DbStats

        cmd = _make_cmd()
        with patch("agent.commands.db_session_ops.DbMaintenanceService") as MockSvc:
            mock_svc = MagicMock()
            mock_svc.stats.return_value = DbStats(sessions=5, messages=100)
            MockSvc.return_value = mock_svc
            await cmd._cmd_session("stats")
            out = capsys.readouterr().out
            assert "sessions" in out
            assert "messages" in out

    @pytest.mark.asyncio
    async def test_stats_ignores_extra_args(
        self, capsys: pytest.CaptureFixture
    ) -> None:
        from unittest.mock import patch

        from agent.services.models import DbStats

        cmd = _make_cmd()
        with patch("agent.commands.db_session_ops.DbMaintenanceService") as MockSvc:
            mock_svc = MagicMock()
            mock_svc.stats.return_value = DbStats(sessions=5, messages=100)
            MockSvc.return_value = mock_svc
            await cmd._cmd_session("stats extra_arg")
            out = capsys.readouterr().out
            assert "sessions" in out
            assert "messages" in out

    @pytest.mark.asyncio
    async def test_stats_reuses_the_cached_service(
        self, capsys: pytest.CaptureFixture
    ) -> None:
        """Two /session stats calls build one DbMaintenanceService (REQ-004)."""
        from unittest.mock import patch

        from agent.services.models import DbStats

        cmd = _make_cmd()
        with patch("agent.commands.db_session_ops.DbMaintenanceService") as MockSvc:
            mock_svc = MagicMock()
            mock_svc.stats.return_value = DbStats(sessions=5, messages=100)
            MockSvc.return_value = mock_svc
            await cmd._cmd_session("stats")
            await cmd._cmd_session("stats")
            MockSvc.assert_called_once()
            assert mock_svc.stats.call_count == 2
            out = capsys.readouterr().out
            assert "sessions" in out

    @pytest.mark.asyncio
    async def test_stats_no_subcmd_shows_usage(
        self, capsys: pytest.CaptureFixture
    ) -> None:
        cmd = _make_cmd()
        await cmd._cmd_session("stats")
        out = capsys.readouterr().out
        assert "sessions" in out or "messages" in out


# ── /session rag-consistency ────────────────────────────────────────────────────


class TestCmdSessionRagConsistency:
    @pytest.mark.asyncio
    async def test_rag_consistency_prints_ok_when_consistent(
        self, capsys: pytest.CaptureFixture
    ) -> None:
        from unittest.mock import patch

        from agent.services.models import RagConsistencyResult

        cmd = _make_cmd()
        with patch("agent.commands.cmd_session.RagMaintenanceService") as MockSvc:
            mock_svc = MagicMock()
            mock_svc.consistency.return_value = RagConsistencyResult(
                is_consistent=True, issues=[], report=MagicMock()
            )
            MockSvc.return_value = mock_svc
            await cmd._cmd_session("rag-consistency")
            out = capsys.readouterr().out
            assert "is_consistent" in out
            assert "True" in out

    @pytest.mark.asyncio
    async def test_rag_consistency_prints_issues_when_inconsistent(
        self, capsys: pytest.CaptureFixture
    ) -> None:
        from unittest.mock import patch

        from agent.services.models import RagConsistencyResult

        cmd = _make_cmd()
        with patch("agent.commands.cmd_session.RagMaintenanceService") as MockSvc:
            mock_svc = MagicMock()
            mock_svc.consistency.return_value = RagConsistencyResult(
                is_consistent=False,
                issues=["[WARNING] FTS gap detected (chunks=10, fts=8, gap=2)."],
                report=MagicMock(),
            )
            MockSvc.return_value = mock_svc
            await cmd._cmd_session("rag-consistency")
            out = capsys.readouterr().out
            assert "False" in out
            assert "FTS gap detected" in out

    @pytest.mark.asyncio
    async def test_rag_consistency_ignores_extra_args(
        self, capsys: pytest.CaptureFixture
    ) -> None:
        from unittest.mock import patch

        from agent.services.models import RagConsistencyResult

        cmd = _make_cmd()
        with patch("agent.commands.cmd_session.RagMaintenanceService") as MockSvc:
            mock_svc = MagicMock()
            mock_svc.consistency.return_value = RagConsistencyResult(
                is_consistent=True, issues=[], report=MagicMock()
            )
            MockSvc.return_value = mock_svc
            await cmd._cmd_session("rag-consistency extra_arg")
            out = capsys.readouterr().out
            assert "is_consistent" in out


# ── /session rag-rebuild-fts ────────────────────────────────────────────────────


class TestCmdSessionRagRebuildFts:
    @pytest.mark.asyncio
    async def test_rag_rebuild_fts_records_a_job_and_reports_the_postcondition(
        self, capsys: pytest.CaptureFixture
    ) -> None:
        """Row 42: the message is the job record, so the run is reported as measured.

        The handler no longer prints its own success line: a fixed string would read as
        success for a run that did not measure its postcondition (REQ-004).
        """
        from unittest.mock import patch

        from agent.services.models import RagFtsRebuildResult

        cmd = _make_cmd()
        registry = cmd._ctx.services.job_registry
        with patch("agent.commands.cmd_session.RagMaintenanceService") as MockSvc:
            mock_svc = MagicMock()
            mock_svc.rebuild_fts.return_value = RagFtsRebuildResult(
                rows_inserted=2, chunks=2, fts_rows=2, verified=True
            )
            MockSvc.return_value = mock_svc
            await cmd._cmd_session("rag-rebuild-fts")
            out = capsys.readouterr().out

        job = _reported_job(out, registry)
        assert job.operation == "rebuild"
        assert job.store is StoreTarget.RAG
        assert job.state is JobState.COMPLETED
        assert job.verified is True
        mock_svc.rebuild_fts.assert_called_once_with(stop=job.stop_event)
        assert "2" in out
        assert "rebuilt" not in out.lower()

    @pytest.mark.asyncio
    async def test_run_that_did_not_measure_its_postcondition_is_not_reported_success(
        self, capsys: pytest.CaptureFixture
    ) -> None:
        """A run stopped at a progress callback reports `cancelled`, not success (AC-4)."""
        from unittest.mock import patch

        from agent.services.models import RagFtsRebuildResult

        cmd = _make_cmd()
        registry = cmd._ctx.services.job_registry
        with patch("agent.commands.cmd_session.RagMaintenanceService") as MockSvc:
            mock_svc = MagicMock()
            mock_svc.rebuild_fts.return_value = RagFtsRebuildResult(interrupted=True)
            MockSvc.return_value = mock_svc
            await cmd._cmd_session("rag-rebuild-fts")
            out = capsys.readouterr().out

        job = _reported_job(out, registry)
        assert job.state is JobState.CANCELLED
        assert job.verified is False
        assert "success" not in out.lower()

    @pytest.mark.asyncio
    async def test_rag_rebuild_fts_ignores_extra_args(
        self, capsys: pytest.CaptureFixture
    ) -> None:
        from unittest.mock import patch

        from agent.services.models import RagFtsRebuildResult

        cmd = _make_cmd()
        with patch("agent.commands.cmd_session.RagMaintenanceService") as MockSvc:
            mock_svc = MagicMock()
            mock_svc.rebuild_fts.return_value = RagFtsRebuildResult(verified=True)
            MockSvc.return_value = mock_svc
            await cmd._cmd_session("rag-rebuild-fts extra_arg")
            out = capsys.readouterr().out

        mock_svc.rebuild_fts.assert_called_once()
        assert "job" in out


# ── /session rag-prune-vec ──────────────────────────────────────────────────────


class TestCmdSessionRagPruneVec:
    """Row 42, step 2: the renamed subcommand is the only name the dispatch accepts."""

    @pytest.mark.asyncio
    async def test_rag_prune_vec_records_a_job_and_reports_the_measured_counts(
        self, capsys: pytest.CaptureFixture
    ) -> None:
        from unittest.mock import patch

        from agent.services.models import RagVecPruneResult

        cmd = _make_cmd()
        registry = cmd._ctx.services.job_registry
        with patch("agent.commands.cmd_session.RagMaintenanceService") as MockSvc:
            mock_svc = MagicMock()
            mock_svc.prune_orphan_vectors.return_value = RagVecPruneResult(
                pruned=1, remaining=42, verified=True
            )
            MockSvc.return_value = mock_svc
            await cmd._cmd_session("rag-prune-vec")
            out = capsys.readouterr().out

        job = _reported_job(out, registry)
        assert job.operation == "prune"
        assert job.store is StoreTarget.RAG
        assert job.state is JobState.COMPLETED
        assert job.verified is True
        mock_svc.prune_orphan_vectors.assert_called_once_with(stop=job.stop_event)
        assert "42" in out
        assert "1" in out
        assert "rebuilt" not in out.lower()

    @pytest.mark.asyncio
    async def test_stopped_prune_reports_cancelled_not_success(
        self, capsys: pytest.CaptureFixture
    ) -> None:
        from unittest.mock import patch

        from agent.services.models import RagVecPruneResult

        cmd = _make_cmd()
        registry = cmd._ctx.services.job_registry
        with patch("agent.commands.cmd_session.RagMaintenanceService") as MockSvc:
            mock_svc = MagicMock()
            mock_svc.prune_orphan_vectors.return_value = RagVecPruneResult(
                interrupted=True
            )
            MockSvc.return_value = mock_svc
            await cmd._cmd_session("rag-prune-vec")
            out = capsys.readouterr().out

        job = _reported_job(out, registry)
        assert job.state is JobState.CANCELLED
        assert job.verified is False
        assert "success" not in out.lower()

    @pytest.mark.asyncio
    async def test_retired_name_is_not_accepted(
        self, capsys: pytest.CaptureFixture
    ) -> None:
        """The retired name is not an alias, so it records no job (AC-8, row 50)."""
        from unittest.mock import patch

        cmd = _make_cmd()
        registry = cmd._ctx.services.job_registry
        with patch("agent.commands.cmd_session.RagMaintenanceService") as MockSvc:
            mock_svc = MagicMock()
            MockSvc.return_value = mock_svc
            with pytest.raises(UnknownSubcommandError):
                await cmd._cmd_session("rag-rebuild-vec")
            out = capsys.readouterr().out

        assert not any(line.startswith("  job ") for line in out.splitlines())
        assert registry.running_jobs() == []
        mock_svc.prune_orphan_vectors.assert_not_called()

    @pytest.mark.asyncio
    async def test_rag_prune_vec_ignores_extra_args(
        self, capsys: pytest.CaptureFixture
    ) -> None:
        from unittest.mock import patch

        from agent.services.models import RagVecPruneResult

        cmd = _make_cmd()
        with patch("agent.commands.cmd_session.RagMaintenanceService") as MockSvc:
            mock_svc = MagicMock()
            mock_svc.prune_orphan_vectors.return_value = RagVecPruneResult(
                pruned=10, verified=True
            )
            MockSvc.return_value = mock_svc
            await cmd._cmd_session("rag-prune-vec extra_arg")
            out = capsys.readouterr().out

        mock_svc.prune_orphan_vectors.assert_called_once()
        assert "10" in out


# ── /session export ─────────────────────────────────────────────────────────────


class TestCmdSessionExport:
    @pytest.mark.asyncio
    async def test_export_default_md(self, capsys: pytest.CaptureFixture) -> None:
        from unittest.mock import patch

        cmd = _make_cmd()
        with patch("agent.commands.cmd_session.render_export") as mock_render:
            mock_render.return_value = "# Hello\n"
            with patch("agent.commands.cmd_session.write_export") as mock_write:
                await cmd._cmd_session("export")
                mock_render.assert_called_once()
                fmt_arg = mock_render.call_args[0][1]
                assert fmt_arg == "md"
                mock_write.assert_called_once()

    @pytest.mark.asyncio
    async def test_export_json(self, capsys: pytest.CaptureFixture) -> None:
        from unittest.mock import patch

        cmd = _make_cmd()
        with patch("agent.commands.cmd_session.render_export") as mock_render:
            mock_render.return_value = "{}\n"
            with patch("agent.commands.cmd_session.write_export") as mock_write:
                await cmd._cmd_session("export json")
                fmt_arg = mock_render.call_args[0][1]
                assert fmt_arg == "json"
                mock_write.assert_called_once()

    @pytest.mark.asyncio
    async def test_export_markdown(self, capsys: pytest.CaptureFixture) -> None:
        from unittest.mock import patch

        cmd = _make_cmd()
        with patch("agent.commands.cmd_session.render_export") as mock_render:
            mock_render.return_value = "# Hello\n"
            with patch("agent.commands.cmd_session.write_export") as mock_write:
                await cmd._cmd_session("export markdown")
                fmt_arg = mock_render.call_args[0][1]
                assert fmt_arg == "md"
                mock_write.assert_called_once()

    @pytest.mark.asyncio
    async def test_export_md_alias(self, capsys: pytest.CaptureFixture) -> None:
        from unittest.mock import patch

        cmd = _make_cmd()
        with patch("agent.commands.cmd_session.render_export") as mock_render:
            mock_render.return_value = "# Hello\n"
            with patch("agent.commands.cmd_session.write_export") as mock_write:
                await cmd._cmd_session("export md")
                fmt_arg = mock_render.call_args[0][1]
                assert fmt_arg == "md"
                mock_write.assert_called_once()

    @pytest.mark.asyncio
    async def test_export_to_file(self, capsys: pytest.CaptureFixture) -> None:
        from pathlib import Path
        from unittest.mock import patch

        tmpfile = Path("/tmp/test_export.md")
        try:
            cmd = _make_cmd()
            with patch("agent.commands.cmd_session.render_export") as mock_render:
                mock_render.return_value = "# Hello\n"
                with patch("agent.commands.cmd_session.write_export") as mock_write:
                    await cmd._cmd_session("export md --output /tmp/test_export.md")
                    mock_render.assert_called_once()
                    mock_write.assert_called_once()
                    call_args = mock_write.call_args
                    assert call_args[0][1] == "/tmp/test_export.md"
                    assert call_args.kwargs["out"] is cmd._out
        finally:
            if tmpfile.exists():
                tmpfile.unlink()


class TestSetTitleContract:
    def test_set_title_returns_false_without_session_id(self) -> None:
        # AgentSession takes the typed configuration from the process that owns the file.
        session = AgentSession(db_config=MIN_DB_CONFIG)
        session.session_id = None
        with patch("agent.session_store_repo.SQLiteHelper") as helper:
            assert session.set_title("Title") is False
        helper.assert_not_called()

    def test_set_title_returns_true_after_update(self) -> None:
        # AgentSession takes the typed configuration from the process that owns the file.
        session = AgentSession(db_config=MIN_DB_CONFIG)
        session.session_id = 7
        with patch("agent.session_store_repo.SQLiteHelper") as helper:
            assert session.set_title("Title") is True
        db = helper.return_value.open.return_value.__enter__.return_value
        db.execute.assert_called_once()
        db.commit.assert_called_once_with()


# ── /session memory-rebuild-fts ─────────────────────────────────────────────────


class TestCmdSessionMemoryRebuildFts:
    @pytest.mark.asyncio
    async def test_records_a_session_rebuild_job(
        self, capsys: pytest.CaptureFixture
    ) -> None:
        from unittest.mock import patch

        from agent.memory.write_ops import EpisodicFtsRebuildResult

        cmd = _make_cmd()
        registry = cmd._ctx.services.job_registry
        with patch("agent.commands.cmd_session.rebuild_fts_index") as rebuild:
            rebuild.return_value = EpisodicFtsRebuildResult(
                rows_inserted=2, events=2, fts_rows=2, verified=True
            )
            await cmd._cmd_session("memory-rebuild-fts")
            out = capsys.readouterr().out

        job = _reported_job(out, registry)
        assert (job.operation, job.store) == ("rebuild", StoreTarget.SESSION)
        assert job.state is JobState.COMPLETED
        assert job.verified is True

    @pytest.mark.asyncio
    async def test_refuses_an_extra_argument(self) -> None:
        from unittest.mock import patch

        cmd = _make_cmd()
        with patch("agent.commands.cmd_session.rebuild_fts_index") as rebuild:
            with pytest.raises(CommandValidationError):
                await cmd._cmd_session("memory-rebuild-fts now")

        rebuild.assert_not_called()


class TestLockedSessionMessages:
    def test_delete_of_a_session_in_use_is_reported(
        self, capsys: pytest.CaptureFixture
    ) -> None:
        cmd = _make_cmd()
        cmd._ctx.session.delete_session = MagicMock(side_effect=SessionLockedError(5))

        cmd._session_delete("5")

        assert "Session 5 is in use by another process." in capsys.readouterr().out

    @pytest.mark.asyncio
    async def test_load_of_a_session_in_use_is_reported(
        self, capsys: pytest.CaptureFixture
    ) -> None:
        cmd = _make_cmd()
        service = MagicMock()
        service.load = AsyncMock(side_effect=SessionLockedError(9))
        with patch(
            "agent.services.session_transition.SessionTransitionService.for_context",
            return_value=service,
        ):
            await cmd._load_session(9)

        assert "Session 9 is in use by another process." in capsys.readouterr().out


class TestRecoverSwitchesSession:
    @pytest.mark.parametrize(
        ("action", "interrupted", "switched"),
        [("restored", False, True), ("restored", True, True), ("none", False, False)],
        ids=["restored", "interrupted-after-restore", "not-restored"],
    )
    async def test_session_switches_only_after_a_restore(
        self,
        action: str,
        interrupted: bool,
        switched: bool,
        capsys: pytest.CaptureFixture,
    ) -> None:
        cmd = _make_cmd()
        service = MagicMock()
        service.restart_after_restore = AsyncMock(return_value=7)
        result = DbRecoverResult(
            integrity_ok=True,
            recovered=action == "restored",
            detail="",
            interrupted=interrupted,
        )
        with (
            patch("agent.commands.db_session_ops.DbMaintenanceService") as svc,
            patch(
                "agent.services.session_transition.SessionTransitionService.for_context",
                return_value=service,
            ),
        ):
            svc.return_value.recover_session.return_value = result
            await cmd._cmd_session("recover")

        assert service.restart_after_restore.await_count == int(switched)
        assert ("started session 7" in capsys.readouterr().out) is switched

    async def test_failed_recovery_leaves_the_session(self) -> None:
        cmd = _make_cmd()
        with (
            patch("agent.commands.db_session_ops.DbMaintenanceService") as svc,
            patch(
                "agent.services.session_transition.SessionTransitionService.for_context"
            ) as for_context,
        ):
            svc.return_value.recover_session.side_effect = RuntimeError("broken")
            with pytest.raises(RuntimeError, match="broken"):
                await cmd._cmd_session("recover")

        for_context.assert_not_called()


class TestLoadReportsExcludedRows:
    @pytest.mark.parametrize("excluded", [0, 2])
    async def test_excluded_count_is_shown(
        self, excluded: int, capsys: pytest.CaptureFixture
    ) -> None:
        cmd = _make_cmd()
        service = MagicMock()
        service.load = AsyncMock(
            return_value=SessionRestoreResult(session_id=1, excluded=excluded)
        )
        with patch(
            "agent.services.session_transition.SessionTransitionService.for_context",
            return_value=service,
        ):
            await cmd._cmd_session("load 1")

        out = capsys.readouterr()
        assert ("left out" in out.out + out.err) is bool(excluded)


# ── /session memory-list, /session memory-delete ────────────────────────────────


def _memory_cmd(tmp_path: Path) -> Any:
    """Build a command instance over a temporary session database with two events."""
    config = DbConfig(
        rag_db_path=str(tmp_path / "rag.sqlite"),
        session_db_path=str(tmp_path / "session.sqlite"),
        workflow_db_path=str(tmp_path / "workflow.sqlite"),
        session_vector_enabled=False,
    )
    create_session_schema(config)
    for event_id, content in (("m-1", "build failed here"), ("m-2", "tests passed")):
        save_event(
            EpisodicEvent(
                event_id=event_id,
                event_type=EventType.WORK_RESULT,
                content=content,
                event_time="2026-01-02T00:00:00Z",
            ),
            db_config=config,
        )
    cmd = _make_cmd()
    cmd._ctx.cfg.db = config
    return cmd


class TestCmdSessionMemoryOperator:
    @pytest.mark.asyncio
    async def test_list_with_a_query_shows_only_matching_events(
        self, tmp_path: Path, capsys: pytest.CaptureFixture
    ) -> None:
        cmd = _memory_cmd(tmp_path)

        await cmd._cmd_session("memory-list build failed")
        out = capsys.readouterr().out

        assert "m-1" in out and "2026-01-02" in out and "work_result" in out
        assert "unknown" in out
        assert "m-2" not in out

    @pytest.mark.asyncio
    async def test_list_reports_no_match(
        self, tmp_path: Path, capsys: pytest.CaptureFixture
    ) -> None:
        await _memory_cmd(tmp_path)._cmd_session("memory-list zzz")

        assert "No memory events found" in capsys.readouterr().out

    @pytest.mark.asyncio
    async def test_list_states_when_older_events_are_not_shown(
        self,
        tmp_path: Path,
        capsys: pytest.CaptureFixture,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        monkeypatch.setattr("agent.memory.operator_ops.LIST_LIMIT", 1)

        await _memory_cmd(tmp_path)._cmd_session("memory-list")

        assert "of 2 events" in capsys.readouterr().out

    @pytest.mark.asyncio
    async def test_delete_removes_the_event_and_states_what_is_kept(
        self, tmp_path: Path, capsys: pytest.CaptureFixture
    ) -> None:
        cmd = _memory_cmd(tmp_path)

        await cmd._cmd_session("memory-delete m-1")
        out = capsys.readouterr().out

        assert "Deleted 1 memory event(s)" in out and "m-1" in out
        assert "backups still keep" in out
        assert [e.event_id for e in list_events(cmd._ctx.cfg.db).events] == ["m-2"]

    @pytest.mark.asyncio
    async def test_delete_of_an_unknown_id_removes_nothing(
        self, tmp_path: Path, capsys: pytest.CaptureFixture
    ) -> None:
        cmd = _memory_cmd(tmp_path)

        await cmd._cmd_session("memory-delete nope")

        assert "not found" in capsys.readouterr().out
        assert list_events(cmd._ctx.cfg.db).total == 2

    @pytest.mark.parametrize("args", ["memory-delete", "memory-delete m-1 m-2"])
    @pytest.mark.asyncio
    async def test_delete_needs_exactly_one_id(self, tmp_path: Path, args: str) -> None:
        cmd = _memory_cmd(tmp_path)

        with pytest.raises(CommandValidationError):
            await cmd._cmd_session(args)

        assert list_events(cmd._ctx.cfg.db).total == 2

    @pytest.mark.parametrize(
        ("args", "target"),
        [
            ("memory-list", "agent.commands.cmd_session.list_events"),
            ("memory-delete m-1", "agent.commands.cmd_session.delete_event_chain"),
        ],
    )
    @pytest.mark.asyncio
    async def test_a_storage_error_is_reported(
        self, args: str, target: str, capsys: pytest.CaptureFixture
    ) -> None:
        from unittest.mock import patch

        with patch(target, side_effect=MemoryStorageError("store unreadable")):
            await _make_cmd()._cmd_session(args)

        assert "store unreadable" in capsys.readouterr().out
