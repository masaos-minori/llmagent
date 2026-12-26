"""tests/agent/workflow/test_persistence_failure_terminal.py

End-to-end regression tests for sess001 (REQ-001, REQ-002, REQ-004): a
``ConversationPersistenceError`` raised at the turn boundary is terminal for the
real ``WorkflowEngine`` / ``WorkflowEngineAdapter`` / ``TurnPersistence`` stack
(AC-1 to AC-3): the stage is never retried, the error propagates unwrapped
instead of becoming a ``WorkflowHaltError``, and the turn leaves no message
rows behind. A non-persistence failure keeps its retry behavior unchanged
(REQ-004).

Every database lives under ``tmp_path`` (never /opt/llm). The fault is injected
at ``SessionMessageRepository.save`` as a ``sqlite3.OperationalError``, so the
boundary runs its real compensation path
(``turn_persistence._fail_from_error``) before raising
``ConversationPersistenceError``.
"""

from __future__ import annotations

import sqlite3
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from agent.conversation_state_manager import ConversationStateManager
from agent.session import AgentSession
from agent.session_message_repo import SessionMessageRepository
from agent.turn_persistence import ConversationPersistenceError
from agent.turn_result import TurnResult
from agent.workflow import StateStore
from agent.workflow.workflow_engine import WorkflowEngine
from agent.workflow.workflow_loader import WorkflowLoader
from agent.workflow_engine_adapter import WorkflowEngineAdapter
from db.config import DbConfig
from db.create_schema import create_session_schema, create_workflow_schema

from tests.agent.test_orchestrator import _make_ctx

pytestmark = pytest.mark.contract

_PENDING_TIMEOUT_MINUTES = 10


@pytest.fixture
def cfg(tmp_path: Path) -> DbConfig:
    """Temp session/workflow stores; the vector-disabled mode skips sqlite-vec."""
    return DbConfig(
        rag_db_path=str(tmp_path / "rag.sqlite"),
        session_db_path=str(tmp_path / "session.sqlite"),
        workflow_db_path=str(tmp_path / "workflow.sqlite"),
        session_vector_enabled=False,
    )


@dataclass
class _Harness:
    """One real adapter/engine/store/session stack per test."""

    cfg: DbConfig
    ctx: MagicMock
    store: StateStore
    session: AgentSession
    adapter: WorkflowEngineAdapter
    llm: MagicMock
    halt_handler: MagicMock
    max_attempts: int


def _harness(cfg: DbConfig) -> _Harness:
    """Build the real stack: session DB, workflow DB, StateStore, engine, adapter."""
    create_session_schema(db_config=cfg)
    create_workflow_schema(db_config=cfg)
    store = StateStore(db_config=cfg)
    session = AgentSession(db_config=cfg)
    session.start()
    wdef = WorkflowLoader().load("default")
    engine = WorkflowEngine(
        wdef, store, pending_timeout_minutes=_PENDING_TIMEOUT_MINUTES
    )
    ctx = _make_ctx()
    conversation_manager = ConversationStateManager(
        ctx, tasks=set(), on_discard=lambda task: None
    )
    # The mock ctx carries no real memory services; memory injection is not what
    # these tests exercise (the turn-entry write is).
    setattr(conversation_manager, "handle_memory_injection", AsyncMock())
    llm = MagicMock()
    llm.handle_llm_turn = AsyncMock(
        return_value=TurnResult(action="continue", answer="answer")
    )
    adapter = WorkflowEngineAdapter(
        ctx,
        state_store=store,
        workflow_engine=engine,
        conversation_manager=conversation_manager,
        llm_executor=llm,
    )
    halt_handler = MagicMock()
    setattr(adapter, "_handle_workflow_halt", halt_handler)
    return _Harness(
        cfg=cfg,
        ctx=ctx,
        store=store,
        session=session,
        adapter=adapter,
        llm=llm,
        halt_handler=halt_handler,
        max_attempts=wdef.retry_policy.max_attempts,
    )


def _fail_role_save(role: str) -> Any:
    """Fail only the message-repo writes of *role* with a locked-database error."""
    original = SessionMessageRepository.save

    def _injected(
        self: SessionMessageRepository,
        session_id: int | None,
        msg_role: str,
        content: str | None,
        tool_calls: list[dict] | None = None,
        tool_call_id: str | None = None,
    ) -> int:
        if msg_role == role:
            raise sqlite3.OperationalError("database is locked")
        return original(self, session_id, msg_role, content, tool_calls, tool_call_id)

    # Patch with a plain function (descriptor, so self binds on attribute access);
    # a MagicMock side_effect would not bind self and would shift the arguments.
    return patch.object(SessionMessageRepository, "save", new=_injected)


def _task_status(h: _Harness) -> str:
    conn = sqlite3.connect(h.cfg.workflow_db_path)
    try:
        rows = conn.execute(
            "SELECT status FROM tasks WHERE task_id = ?",
            (h.ctx.workflow.current_task_id,),
        ).fetchall()
    finally:
        conn.close()
    assert len(rows) == 1
    status: str = rows[0][0]
    return status


def _execute_attempts(h: _Harness) -> list[tuple[str, str]]:
    conn = sqlite3.connect(h.cfg.workflow_db_path)
    try:
        rows = conn.execute(
            "SELECT status, error_kind FROM attempts"
            " WHERE task_id = ? AND stage_id = 'execute' ORDER BY started_at ASC",
            (h.ctx.workflow.current_task_id,),
        ).fetchall()
    finally:
        conn.close()
    return [tuple(row) for row in rows]


def _message_roles(h: _Harness) -> list[str]:
    conn = sqlite3.connect(h.cfg.session_db_path)
    try:
        rows = conn.execute(
            "SELECT role FROM messages WHERE session_id = ? ORDER BY message_id ASC",
            (h.session.session_id,),
        ).fetchall()
    finally:
        conn.close()
    return [row[0] for row in rows]


class TestPersistenceFailureTerminal:
    """A boundary persistence failure ends the turn after one attempt (REQ-001,
    REQ-002) with no turn row surviving, while other failures keep retrying
    (REQ-004)."""

    @pytest.mark.asyncio
    async def test_turn_entry_user_write_failure_is_terminal(
        self, cfg: DbConfig
    ) -> None:
        # AC-2/AC-3, Decision D-1: the user-row write failure propagates as
        # ConversationPersistenceError (not WorkflowHaltError), the task ends
        # "halted" through the adapter's best-effort write, and the halt handler
        # never sees the error.
        h = _harness(cfg)
        boundary = await h.session.turn_boundary(h.ctx.conv)
        with (
            _fail_role_save("user"),
            patch(
                "agent.workflow_engine_adapter.classify_and_inject_mode",
                new=AsyncMock(),
            ),
        ):
            with pytest.raises(ConversationPersistenceError):
                await h.adapter.execute_turn(
                    "hello", time.perf_counter(), "s-entry", boundary=boundary
                )
        h.llm.handle_llm_turn.assert_not_awaited()
        h.halt_handler.assert_not_called()
        assert _task_status(h) == "halted"
        assert _message_roles(h) == []

    @pytest.mark.asyncio
    async def test_execute_answer_write_failure_never_retries(
        self, cfg: DbConfig
    ) -> None:
        # AC-1/AC-2/AC-3: the final-answer write failure ends the stage after one
        # attempt (one LLM call, one failed execute attempt of kind exception),
        # propagates unchanged, and the compensated turn leaves no row.
        h = _harness(cfg)
        boundary = await h.session.turn_boundary(h.ctx.conv)
        with (
            _fail_role_save("assistant"),
            patch(
                "agent.workflow_engine_adapter.classify_and_inject_mode",
                new=AsyncMock(),
            ),
            patch(
                "agent.workflow_engine_adapter.audit_stage_completed", new=AsyncMock()
            ),
        ):
            with pytest.raises(ConversationPersistenceError):
                await h.adapter.execute_turn(
                    "hello", time.perf_counter(), "s-execute", boundary=boundary
                )
        assert h.llm.handle_llm_turn.await_count == 1
        assert _execute_attempts(h) == [("failed", "exception")]
        assert _task_status(h) == "failed"
        assert _message_roles(h) == []
        h.halt_handler.assert_not_called()

    @pytest.mark.asyncio
    async def test_answer_write_failure_with_side_effect_flag_propagates(
        self, cfg: DbConfig
    ) -> None:
        # AC-2, Decision D-2: with attempt_side_effect set, the persistence error
        # still propagates instead of the side-effect WorkflowHaltError wrap.
        h = _harness(cfg)
        boundary = await h.session.turn_boundary(h.ctx.conv)

        async def _side_effecting_turn(*args: object, **kwargs: object) -> TurnResult:
            h.ctx.turn.attempt_side_effect = True
            return TurnResult(action="continue", answer="answer")

        h.llm.handle_llm_turn = AsyncMock(side_effect=_side_effecting_turn)
        with (
            _fail_role_save("assistant"),
            patch(
                "agent.workflow_engine_adapter.classify_and_inject_mode",
                new=AsyncMock(),
            ),
            patch(
                "agent.workflow_engine_adapter.audit_stage_completed", new=AsyncMock()
            ),
        ):
            with pytest.raises(ConversationPersistenceError):
                await h.adapter.execute_turn(
                    "hello", time.perf_counter(), "s-side-effect", boundary=boundary
                )
        assert h.llm.handle_llm_turn.await_count == 1
        assert _task_status(h) == "failed"
        h.halt_handler.assert_not_called()

    @pytest.mark.asyncio
    async def test_non_persistence_execute_failure_still_retries(
        self, cfg: DbConfig
    ) -> None:
        # REQ-004 pin: a plain RuntimeError in the execute stage keeps the current
        # retry behavior: max_attempts attempts, each recorded failed/exception,
        # task halted, and the committed turn-entry user row survives.
        h = _harness(cfg)
        boundary = await h.session.turn_boundary(h.ctx.conv)
        h.llm.handle_llm_turn = AsyncMock(
            side_effect=RuntimeError("stage execute boom")
        )
        with (
            patch(
                "agent.workflow_engine_adapter.classify_and_inject_mode",
                new=AsyncMock(),
            ),
            patch(
                "agent.workflow_engine_adapter.audit_stage_completed", new=AsyncMock()
            ),
        ):
            _answer, error_kind, _is_partial = await h.adapter.execute_turn(
                "hello", time.perf_counter(), "s-retry", boundary=boundary
            )
        assert error_kind == "workflow_halted"
        assert h.llm.handle_llm_turn.await_count == h.max_attempts
        assert _execute_attempts(h) == [("failed", "exception")] * h.max_attempts
        assert _task_status(h) == "halted"
        assert _message_roles(h) == ["user"]

    @pytest.mark.asyncio
    async def test_halted_write_failure_does_not_replace_persistence_error(
        self, cfg: DbConfig
    ) -> None:
        # The turn-entry clause's halted status write is best-effort (Decision
        # D-1): when the status write itself fails, the ConversationPersistenceError
        # still propagates unchanged and the row keeps its pre-write status.
        h = _harness(cfg)
        boundary = await h.session.turn_boundary(h.ctx.conv)
        setattr(
            h.store,
            "update_task_status",
            MagicMock(side_effect=RuntimeError("status write failed")),
        )
        with (
            _fail_role_save("user"),
            patch(
                "agent.workflow_engine_adapter.classify_and_inject_mode",
                new=AsyncMock(),
            ),
        ):
            with pytest.raises(ConversationPersistenceError):
                await h.adapter.execute_turn(
                    "hello", time.perf_counter(), "s-write-fail", boundary=boundary
                )
        assert _task_status(h) == "pending"
