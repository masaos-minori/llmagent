"""tests/agent/test_history_compression_consistency.py

`/compact` moves earlier turns into the summary without touching stored messages, and
a failure leaves the record and the reduction state as they were.
"""

from __future__ import annotations

import sqlite3
from collections.abc import Generator
from types import SimpleNamespace
from typing import cast
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from agent.commands.cmd_context import _ContextMixin
from agent.context import AgentContext, ConversationState, TurnState
from agent.context_assembly import TokenCounter
from agent.reduction_state import ReductionState, decode_state, summary_content
from agent.session import AgentSession
from agent.session_message_repo import SessionMessageRepository
from shared.types import LLMMessage

from tests.agent._config_test_defaults import MIN_DB_CONFIG
from tests.agent._session_test_store import (
    FaultInjectingFakeSQLiteHelper as _FakeSQLiteHelper,
)
from tests.agent._session_test_store import session_ddl

_SUMMARY = summary_content("Goal: g")


async def _size(messages: list[LLMMessage], _tools: object = None) -> int:
    return sum(len(str(m.get("content") or "")) for m in messages)


@pytest.fixture(autouse=True)
def length_counter() -> Generator[None]:
    with patch(
        "agent.context_payload.token_counter",
        return_value=TokenCounter(request=_size, messages=_size),
    ):
        yield


@pytest.fixture
def stored() -> Generator[tuple[AgentSession, sqlite3.Connection]]:
    conn = sqlite3.connect(":memory:", check_same_thread=False)
    conn.executescript(session_ddl())
    conn.execute("INSERT INTO sessions (session_id) VALUES (1)")
    conn.commit()
    _FakeSQLiteHelper._initialized_conns.clear()

    def _make(target: str = "session", **_kwargs: object) -> _FakeSQLiteHelper:  # noqa: ARG001 — signature of SQLiteHelper
        return _FakeSQLiteHelper(conn)

    with (
        patch("agent.session_store_repo.SQLiteHelper", side_effect=_make),
        patch("agent.session_message_repo.SQLiteHelper", side_effect=_make),
    ):
        session = AgentSession(db_config=MIN_DB_CONFIG)
        session.session_id = 1
        yield session, conn


def _mixin(
    session: AgentSession, summary: str | None
) -> tuple[_ContextMixin, AgentContext, MagicMock, AsyncMock]:
    """A /compact command over two stored turns with the given summary outcome."""
    conv = ConversationState()
    for role, content in [("user", "q1"), ("assistant", "a1"), ("user", "q2")]:
        session.save(role, content)
        conv.history.append({"role": role, "content": content})  # type: ignore[typeddict-item] — literal roles
    summarize = AsyncMock(return_value=summary)
    ctx = cast(
        AgentContext,
        SimpleNamespace(
            conv=conv,
            turn=TurnState(),
            session=session,
            services=None,
            diagnostics=MagicMock(),
            capacity_monitor=MagicMock(),
            cfg=SimpleNamespace(llm=SimpleNamespace(context_protected_tokens=0)),
            services_required=SimpleNamespace(
                hist_mgr=SimpleNamespace(summarize=summarize)
            ),
        ),
    )
    mixin = _ContextMixin()
    mixin._ctx = ctx
    out = MagicMock()
    mixin._out = out
    return mixin, ctx, out, summarize


def _rows(conn: sqlite3.Connection) -> list[tuple]:
    return conn.execute("SELECT * FROM messages ORDER BY message_id").fetchall()


async def test_compact_appends_the_summary_and_keeps_every_row(stored) -> None:
    session, conn = stored
    mixin, ctx, _out, _ = _mixin(session, _SUMMARY)
    before = _rows(conn)

    await mixin._cmd_compact()

    assert _rows(conn)[: len(before)] == before
    assert ctx.conv.reduction == ReductionState(covered_rows=3, summary=_SUMMARY)
    loaded, _found = session.fetch_messages(1)
    assert decode_state(loaded) == ctx.conv.reduction
    assert [m["content"] for m in ctx.conv.history] == ["q1", "a1", "q2"]


async def test_compact_without_a_summary_changes_nothing(stored) -> None:
    session, conn = stored
    mixin, ctx, out, _ = _mixin(session, None)
    before = _rows(conn)

    await mixin._cmd_compact()

    assert "Compression failed" in out.write_error.call_args.args[0]
    assert _rows(conn) == before
    assert ctx.conv.reduction == ReductionState()


async def test_compact_write_failure_restores_the_state(stored) -> None:
    session, conn = stored
    mixin, ctx, out, _ = _mixin(session, _SUMMARY)
    before = _rows(conn)

    with patch.object(
        SessionMessageRepository,
        "save_phase_grouped",
        side_effect=sqlite3.OperationalError("injected disk failure"),
    ):
        await mixin._cmd_compact()

    assert "Compression failed" in out.write_error.call_args.args[0]
    assert _rows(conn) == before
    assert ctx.conv.reduction == ReductionState()
    assert not session.is_degraded


async def test_compact_refuses_a_degraded_session(stored) -> None:
    session, _conn = stored
    mixin, _ctx, out, summarize = _mixin(session, _SUMMARY)
    session.mark_degraded()

    await mixin._cmd_compact()

    summarize.assert_not_awaited()
    assert "degraded" in out.write_error.call_args.args[0]


async def test_compact_with_nothing_earlier_reports_it(stored) -> None:
    session, _conn = stored
    mixin, ctx, out, summarize = _mixin(session, _SUMMARY)
    ctx.cfg.llm.context_protected_tokens = 10_000

    await mixin._cmd_compact()

    summarize.assert_not_awaited()
    assert "Nothing to compact" in out.write.call_args.args[0]
