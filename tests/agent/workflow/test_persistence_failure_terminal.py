"""tests/agent/workflow/test_persistence_failure_terminal.py

A failed conversation write ends the turn after one attempt: the persistence
error leaves ``execute_turn`` unchanged instead of being retried or wrapped.

The engine, the adapter, the turn boundary and the session repository are real;
the session database is in memory with fault injection, the workflow database is
a temporary file, and only the LLM executor and the conversation manager are
stubbed.

Requirement source: issues/done/20261224-211806_sess001_persistence-failure-stage-retry.md
"""

from __future__ import annotations

import sqlite3
from collections.abc import Generator
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from agent.context import ConversationState
from agent.session import AgentSession
from agent.turn_persistence import ConversationPersistenceError, TurnPersistence
from agent.turn_result import TurnResult
from agent.workflow.models import RetryPolicy, StageDefinition, WorkflowDef
from agent.workflow.state_store import StateStore
from agent.workflow.workflow_engine import WorkflowEngine
from agent.workflow_engine_adapter import WorkflowEngineAdapter
from db.config import DbConfig
from db.create_schema import create_workflow_schema

from tests.agent._config_test_defaults import MIN_DB_CONFIG
from tests.agent._session_test_store import (
    FaultInjectingFakeSQLiteHelper,
    session_ddl,
)
from tests.agent.test_orchestrator import _make_ctx
from tests.conftest import attach_audit

pytestmark = pytest.mark.contract


@pytest.fixture
def session_db() -> Generator[tuple[sqlite3.Connection, dict[str, int]]]:
    """In-memory session database; set ``state["fail_next"]`` to fail a write."""
    FaultInjectingFakeSQLiteHelper._initialized_conns.clear()
    conn = sqlite3.connect(":memory:", check_same_thread=False)
    conn.executescript(session_ddl())
    conn.execute("INSERT INTO sessions (session_id) VALUES (1)")
    conn.commit()
    state = {"fail_next": 0}

    def _make(*_args: object, **_kwargs: object) -> FaultInjectingFakeSQLiteHelper:
        helper = FaultInjectingFakeSQLiteHelper(conn)
        helper._state = state
        return helper

    with (
        patch("agent.session_store_repo.SQLiteHelper", side_effect=_make),
        patch("agent.session_message_repo.SQLiteHelper", side_effect=_make),
    ):
        yield conn, state
    conn.close()


@pytest.fixture
def state_store(tmp_path: Path) -> Generator[StateStore]:
    config = DbConfig(
        rag_db_path=str(tmp_path / "rag.sqlite"),
        session_db_path=str(tmp_path / "session.sqlite"),
        workflow_db_path=str(tmp_path / "workflow.sqlite"),
    )
    create_workflow_schema(db_config=config)
    store = StateStore(db_config=config)
    yield store
    store.close()


class _Turn:
    """One adapter turn; ``fail_at`` names the write that fails."""

    def __init__(
        self,
        session_db: tuple[sqlite3.Connection, dict[str, int]],
        state_store: StateStore,
        *,
        fail_at: str | None = None,
        side_effect: bool = False,
        llm_error: Exception | None = None,
    ) -> None:
        self.conn, self._state = session_db
        self._fail_at = fail_at
        self._side_effect = side_effect
        self._llm_error = llm_error
        self.llm_calls = 0
        self.on_error = MagicMock()
        self.ctx = _make_ctx()
        attach_audit(self.ctx)
        self.ctx.conv = ConversationState(llm_url="http://llm-test")

        definition = WorkflowDef(
            name="default",
            version="1.0.0",
            stages=[
                StageDefinition(id="plan", timeout_sec=5, retryable=False),
                StageDefinition(id="execute", timeout_sec=5, retryable=True),
                StageDefinition(id="verify", timeout_sec=5, retryable=False),
            ],
            retry_policy=RetryPolicy(
                max_attempts=3, retry_wait_sec=0, retry_on=("exception",)
            ),
        )
        manager = MagicMock()
        manager.handle_memory_injection = AsyncMock()
        manager.append_user_message = self._append_user_message
        llm = MagicMock()
        llm.handle_llm_turn = self._llm_turn
        self.adapter = WorkflowEngineAdapter(
            self.ctx,
            state_store=state_store,
            workflow_engine=WorkflowEngine(
                definition, state_store, pending_timeout_minutes=10
            ),
            conversation_manager=manager,
            llm_executor=llm,
            on_error=self.on_error,
        )

    def _inject(self, point: str) -> None:
        if self._fail_at == point:
            self._state["fail_next"] = 1

    async def _append_user_message(
        self, line: str, *, boundary: TurnPersistence
    ) -> None:
        self._inject("user")
        await self.ctx.conv.append_message({"role": "user", "content": line})
        await boundary.save("user", line)

    async def _llm_turn(self, *_args: object, **_kwargs: object) -> TurnResult:
        self.llm_calls += 1
        if self._llm_error is not None:
            raise self._llm_error
        if self._side_effect:
            self.ctx.turn.attempt_side_effect = True
        self._inject("answer")
        return TurnResult(action="continue", answer="answer")

    async def run(self) -> None:
        session = AgentSession(db_config=MIN_DB_CONFIG)
        session.session_id = 1
        boundary = await session.turn_boundary(self.ctx.conv)
        await self.adapter.execute_turn("question", 0.0, "1", boundary=boundary)

    def rows(self) -> list[tuple[str, str]]:
        return self.conn.execute("SELECT role, content FROM messages").fetchall()


@pytest.mark.parametrize(
    ("fail_at", "side_effect", "expected_llm_calls"),
    [
        pytest.param("user", False, 0, id="turn-entry"),
        pytest.param("answer", False, 1, id="final-answer"),
        pytest.param("answer", True, 1, id="final-answer-after-side-effect"),
    ],
)
async def test_persistence_failure_is_terminal(
    session_db: tuple[sqlite3.Connection, dict[str, int]],
    state_store: StateStore,
    fail_at: str,
    side_effect: bool,
    expected_llm_calls: int,
) -> None:
    turn = _Turn(session_db, state_store, fail_at=fail_at, side_effect=side_effect)

    with pytest.raises(ConversationPersistenceError):
        await turn.run()

    assert turn.llm_calls == expected_llm_calls
    assert turn.rows() == []
    turn.on_error.assert_not_called()


async def test_other_failures_are_still_retried(
    session_db: tuple[sqlite3.Connection, dict[str, int]],
    state_store: StateStore,
) -> None:
    turn = _Turn(session_db, state_store, llm_error=RuntimeError("boom"))

    await turn.run()

    assert turn.llm_calls == 3
    turn.on_error.assert_called_once()
