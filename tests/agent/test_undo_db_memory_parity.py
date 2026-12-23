"""tests/agent/test_undo_db_memory_parity.py

Regression module for the `/undo` memory/DB parity contract (REQ-007).

Proves that undo trims memory history to exactly the rows the DB deletes, that
the row-list return type and boundary gate behave (REQ-001), that an ambiguous
match (orphan DB tail absent from memory) triggers a reload-from-DB fallback
with a logged decision (REQ-003), and that a memory-only injected block is
trimmed along with its turn on the primary path (REQ-002).

The ambiguous reload goes through the validated `replace_history` seam and every
successful undo outcome decrements `stat_turns` exactly once, while blocked and
reload-failure outcomes leave it unchanged (REQ-001, REQ-002, sessrev003).
"""

from __future__ import annotations

import logging
import sqlite3
from collections.abc import Generator
from dataclasses import dataclass
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest
from agent.context import ConversationState, RuntimeStats
from agent.services import undo_service
from agent.services.conversation_service import clear_conversation
from agent.services.models import DeletedRow, UndoResult
from agent.session import AgentSession

from tests.agent._config_test_defaults import MIN_DB_CONFIG
from tests.agent._session_test_store import (
    ResettableFakeSQLiteHelper as _FakeSQLiteHelper,
)
from tests.agent._session_test_store import session_ddl

_SCHEMA_SQL = session_ddl()


@dataclass
class _Env:
    conn: sqlite3.Connection
    session: AgentSession
    sid: int


@pytest.fixture(autouse=True)
def reset_fake_helper() -> Generator[None]:
    _FakeSQLiteHelper.reset()
    yield


@pytest.fixture
def env() -> Generator[_Env]:
    conn = sqlite3.connect(":memory:")
    conn.execute("PRAGMA foreign_keys=ON")
    conn.executescript(_SCHEMA_SQL)
    conn.execute("INSERT INTO sessions (session_id) VALUES (1)")
    conn.commit()

    def _make(target: str = "session", db_config=None) -> _FakeSQLiteHelper:
        return _FakeSQLiteHelper(conn)

    with (
        patch("agent.session_store_repo.SQLiteHelper", side_effect=_make),
        patch("agent.session_message_repo.SQLiteHelper", side_effect=_make),
        patch("agent.diagnostic_store.SQLiteHelper", side_effect=_make),
    ):
        s = AgentSession(db_config=MIN_DB_CONFIG)
        s.start()
        yield _Env(conn, s, s.session_id)


def _ctx(
    sess: AgentSession, history: list[dict], undo_floor: int = 0
) -> SimpleNamespace:
    """Build a minimal AgentContext-like object for undo_service.undo_last_turn.

    `conv` is a real `ConversationState` so the ambiguous branch can call the
    validated `replace_history` seam (REQ-001).
    """
    return SimpleNamespace(
        conv=ConversationState(history=history, undo_floor=undo_floor),
        session=sess,
        stats=SimpleNamespace(stat_turns=len(history)),
    )


def _contents(sess: AgentSession, sid: int) -> list[str]:
    messages, _found, _floor = sess.fetch_messages(sid)
    return [m["content"] for m in messages]


class TestUndoParity:
    async def test_parity_restored_after_orphan_divergence(self, env: _Env) -> None:
        """T-001 (REQ-007): an orphan DB tail row absent from memory makes undo
        reload memory from the DB, so history equals the remaining DB rows."""
        sid = env.sid
        env.session.save_phase_grouped(
            [
                ("user", "q1", None, None),
                ("assistant", "a1", None, None),
                ("user", "q2", None, None),
                ("assistant", "a2", None, None),
            ]
        )
        # Orphan tool row in the DB tail only (absent from memory).
        env.conn.execute(
            "INSERT INTO messages (session_id, role, content, tool_call_id)"
            " VALUES (?, 'tool', 'orphan-result', 'tcX')",
            (sid,),
        )
        env.conn.commit()

        history = [
            {"role": "user", "content": "q1"},
            {"role": "assistant", "content": "a1"},
            {"role": "user", "content": "q2"},
            {"role": "assistant", "content": "a2"},
        ]
        ctx = _ctx(env.session, history)

        result = await undo_service.undo_last_turn(ctx)

        assert isinstance(result, UndoResult)
        assert not result.block_reason
        assert len(result.deleted_rows) == 3  # q2, a2, orphan
        remaining = _contents(env.session, sid)
        # Memory reloaded from the validated seam: both sides now hold q1, a1.
        assert [m["content"] for m in ctx.conv.history] == remaining
        assert remaining == ["q1", "a1"]

    async def test_row_list_return_and_boundary_gate(self, env: _Env) -> None:
        """T-002 (REQ-001): healthy undo returns an ascending row list; a turn at
        or before the boundary returns an empty list."""
        sid = env.sid
        env.session.save_phase_grouped(
            [
                ("user", "q1", None, None),
                ("assistant", "a1", None, None),
                ("user", "q2", None, None),
                ("assistant", "a2", None, None),
            ]
        )
        history = [
            {"role": "user", "content": "q1"},
            {"role": "assistant", "content": "a1"},
            {"role": "user", "content": "q2"},
            {"role": "assistant", "content": "a2"},
        ]

        ctx = _ctx(env.session, history)
        healthy = await undo_service.undo_last_turn(ctx)
        deleted: list[DeletedRow] = healthy.deleted_rows
        assert len(deleted) == 2
        ids = [r.message_id for r in deleted]
        assert ids == sorted(ids)  # ascending message_id
        # Parity holds: memory trimmed to the same two pre-turn rows as the DB.
        assert len(_contents(env.session, sid)) == 2
        # REQ-002: the clean-cut success tail decrements exactly once.
        assert ctx.stats.stat_turns == len(history) - 1

        # Boundary gate: floor at id 3 (q2) blocks the last user turn.
        env.conn.execute(
            "UPDATE sessions SET undo_floor_message_id = ? WHERE session_id = ?",
            (3, sid),
        )
        env.conn.commit()
        blocked_ctx = _ctx(env.session, history, undo_floor=0)
        blocked = await undo_service.undo_last_turn(blocked_ctx)
        assert blocked.deleted_rows == []
        assert blocked.block_reason
        # AC-2 (REQ-002): a blocked undo does not decrement stat_turns.
        assert blocked_ctx.stats.stat_turns == len(history)


class TestUndoAfterClear:
    async def test_a_turn_added_after_clear_can_be_undone(self, env: _Env) -> None:
        """REQ-002, REQ-003: `/clear` resets the in-memory floor, so the new turn is
        undoable, while the persisted boundary and older rows stay as they were."""
        sid = env.sid
        for role, text in (("user", "q1"), ("assistant", "a1")):
            env.session.save(role, text)
        env.conn.execute(
            "UPDATE sessions SET undo_floor_message_id = ? WHERE session_id = ?",
            (1, sid),
        )
        env.conn.commit()
        ctx = SimpleNamespace(
            conv=ConversationState(
                history=[
                    {"role": "system", "content": "sys"},
                    {"role": "user", "content": "q1"},
                    {"role": "assistant", "content": "a1"},
                ],
                undo_floor=3,
            ),
            session=env.session,
            stats=RuntimeStats(stat_turns=1),
            services_required=SimpleNamespace(llm=None),
        )

        await clear_conversation(ctx)

        assert ctx.conv.undo_floor == 0
        blocked = await undo_service.undo_last_turn(ctx)
        assert blocked.deleted_rows == []

        env.session.save("user", "q2")
        env.session.save("assistant", "a2")
        ctx.conv.history.extend(
            [
                {"role": "user", "content": "q2"},
                {"role": "assistant", "content": "a2"},
            ]
        )
        undone = await undo_service.undo_last_turn(ctx)

        assert not undone.block_reason
        assert len(undone.deleted_rows) == 2
        assert _contents(env.session, sid) == ["q1", "a1"]
        persisted = env.conn.execute(
            "SELECT undo_floor_message_id FROM sessions WHERE session_id = ?", (sid,)
        ).fetchone()[0]
        assert persisted == 1


class TestUndoReloadFallback:
    async def test_ambiguous_match_reloads_and_logs(
        self, env: _Env, caplog: pytest.LogCaptureFixture
    ) -> None:
        """T-003 (REQ-003): when the DB tail cannot match the memory tail, undo
        reloads memory from the DB and logs a warning naming the deleted ids."""
        sid = env.sid
        env.session.save_phase_grouped(
            [
                ("user", "q1", None, None),
                ("assistant", "a1", None, None),
                ("user", "q2", None, None),
                ("assistant", "a2", None, None),
            ]
        )
        env.conn.execute(
            "INSERT INTO messages (session_id, role, content, tool_call_id)"
            " VALUES (?, 'tool', 'orphan-result', 'tcX')",
            (sid,),
        )
        env.conn.commit()

        history = [
            {"role": "user", "content": "q1"},
            {"role": "assistant", "content": "a1"},
            {"role": "user", "content": "q2"},
            {"role": "assistant", "content": "a2"},
        ]
        caplog.at_level(logging.WARNING, logger="agent.services.undo_service")

        ctx = _ctx(env.session, history)
        await undo_service.undo_last_turn(ctx)

        remaining = _contents(env.session, sid)
        # Reload fallback fired through the validated seam: memory now equals the
        # remaining DB rows.
        assert [m["content"] for m in ctx.conv.history] == remaining
        assert remaining == ["q1", "a1"]
        # The decision was logged at WARNING with the deleted ids.
        assert any(
            "ambiguous" in r.message
            for r in caplog.records
            if r.levelno == logging.WARNING
        )


class TestUndoReloadFailure:
    def _ambiguous_setup(self, env: _Env) -> list[dict]:
        env.session.save_phase_grouped(
            [
                ("user", "q1", None, None),
                ("assistant", "a1", None, None),
                ("user", "q2", None, None),
                ("assistant", "a2", None, None),
            ]
        )
        env.conn.execute(
            "INSERT INTO messages (session_id, role, content, tool_call_id)"
            " VALUES (?, 'tool', 'orphan-result', 'tcX')",
            (env.sid,),
        )
        env.conn.commit()
        return [
            {"role": "user", "content": "q1"},
            {"role": "assistant", "content": "a1"},
            {"role": "user", "content": "q2"},
            {"role": "assistant", "content": "a2"},
        ]

    async def test_reload_failure_after_delete_raises_explicit_error(
        self, env: _Env, caplog: pytest.LogCaptureFixture
    ) -> None:
        """REQ-008: the reload failing after the DB delete is never silent."""
        history = self._ambiguous_setup(env)
        ctx = _ctx(env.session, history)

        with (
            caplog.at_level(logging.ERROR, logger="agent.services.undo_service"),
            patch.object(
                env.session,
                "fetch_messages",
                side_effect=sqlite3.OperationalError("disk gone: secret-detail"),
            ),
            pytest.raises(undo_service.UndoReloadError) as excinfo,
        ):
            await undo_service.undo_last_turn(ctx)

        err = excinfo.value
        # The DB delete already happened: q2, a2 and the orphan tool row.
        assert err.deleted_count == 3
        assert err.session_id == env.sid
        assert isinstance(err.__cause__, sqlite3.OperationalError)
        assert _contents(env.session, env.sid) == ["q1", "a1"]
        assert "OperationalError" in caplog.text
        assert "secret-detail" not in caplog.text
        # The in-memory history was not replaced by a partial reload.
        assert len(ctx.conv.history) == 4
        # AC-2 (REQ-002): the failed reload path returns before the success tail,
        # so stat_turns is unchanged.
        assert ctx.stats.stat_turns == len(history)

    async def test_runtime_error_from_strict_reload_is_wrapped_too(
        self, env: _Env
    ) -> None:
        history = self._ambiguous_setup(env)
        ctx = _ctx(env.session, history)
        with (
            patch.object(
                env.session, "fetch_messages", side_effect=RuntimeError("strict")
            ),
            pytest.raises(undo_service.UndoReloadError),
        ):
            await undo_service.undo_last_turn(ctx)
        # AC-2 (REQ-002): the wrapped-failure path does not decrement stat_turns.
        assert ctx.stats.stat_turns == len(history)

    async def test_successful_reload_is_unchanged(self, env: _Env) -> None:
        history = self._ambiguous_setup(env)
        ctx = _ctx(env.session, history)
        await undo_service.undo_last_turn(ctx)
        assert [m["content"] for m in ctx.conv.history] == ["q1", "a1"]


class TestUndoStatParityAndSeam:
    async def test_ambiguous_stat_parity_and_validated_seam(
        self, env: _Env, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """AC-1 (REQ-001, REQ-002): the ambiguous undo replaces memory through the
        validated seam and decrements stat_turns exactly once."""
        sid = env.sid
        env.session.save_phase_grouped(
            [
                ("user", "q1", None, None),
                ("assistant", "a1", None, None),
            ]
        )
        # Remaining row carrying a key outside the user-role whitelist: the seam's
        # untrusted-restore validation strips it, a raw assignment would not.
        env.conn.execute(
            "INSERT INTO messages (session_id, role, content, tool_call_id)"
            " VALUES (?, 'user', 'kept-row', 'tcY')",
            (sid,),
        )
        env.conn.commit()  # close the raw write: the grouped writer opens its own transaction
        env.session.save_phase_grouped(
            [
                ("user", "q2", None, None),
                ("assistant", "a2", None, None),
            ]
        )
        # Orphan DB tail row absent from memory: the match is ambiguous.
        env.conn.execute(
            "INSERT INTO messages (session_id, role, content, tool_call_id)"
            " VALUES (?, 'tool', 'orphan-result', 'tcX')",
            (sid,),
        )
        env.conn.commit()

        history = [
            {"role": "user", "content": "q1"},
            {"role": "assistant", "content": "a1"},
            {"role": "user", "content": "q2"},
            {"role": "assistant", "content": "a2"},
        ]
        ctx = _ctx(env.session, history)

        # Spy on the live conversation's seam while still running the real call, so
        # the observed call is the write the service actually performed.
        seam = AsyncMock(wraps=ctx.conv.replace_history)
        monkeypatch.setattr(ctx.conv, "replace_history", seam)

        result = await undo_service.undo_last_turn(ctx)

        # REQ-001: the reload went through the seam, not a raw history assignment.
        seam.assert_called_once()
        # REQ-002: exactly one decrement on this success outcome.
        assert ctx.stats.stat_turns == len(history) - 1
        # AC-1: memory equals the validated reload and memory/DB parity holds.
        remaining = _contents(env.session, sid)
        assert [m["content"] for m in ctx.conv.history] == remaining
        assert remaining == ["q1", "a1", "kept-row"]
        # REQ-001: the seam validated the restored row as untrusted, so the key
        # outside the user-role whitelist was stripped; a raw assignment kept it.
        kept = [m for m in ctx.conv.history if m["content"] == "kept-row"][0]
        assert "tool_call_id" not in kept
        assert not result.block_reason
        assert len(result.deleted_rows) == 3


class TestUndoArtifactTrim:
    async def test_falsy_flag_block_is_trimmed_like_a_truthy_one(
        self, env: _Env
    ) -> None:
        """A memory artifact with a falsy `_memory_injected` is still an artifact."""
        sid = env.sid
        env.session.save_phase_grouped(
            [
                ("user", "q1", None, None),
                ("assistant", "a1", None, None),
                ("user", "q2", None, None),
                ("assistant", "a2", None, None),
            ]
        )
        history = [
            {"role": "user", "content": "q1"},
            {"role": "assistant", "content": "a1"},
            {"role": "user", "content": "", "_memory_injected": False},
            {"role": "user", "content": "q2"},
            {"role": "assistant", "content": "a2"},
        ]

        ctx = _ctx(env.session, history)
        result = await undo_service.undo_last_turn(ctx)

        assert not result.block_reason
        assert [m.get("role") for m in ctx.conv.history] == ["user", "assistant"]
        assert _contents(env.session, sid) == ["q1", "a1"]

    async def test_injected_block_trimmed_on_primary_path(self, env: _Env) -> None:
        """T-004 (REQ-002): a memory-only _memory_injected block immediately before
        the last user turn is trimmed along with that turn on the matched path."""
        sid = env.sid
        env.session.save_phase_grouped(
            [
                ("user", "q1", None, None),
                ("assistant", "a1", None, None),
                ("user", "q2", None, None),
                ("assistant", "a2", None, None),
            ]
        )
        # Injected memory block exists in memory only, just before the last turn.
        history = [
            {"role": "user", "content": "q1"},
            {"role": "assistant", "content": "a1"},
            {"role": "user", "content": "", "_memory_injected": True},
            {"role": "user", "content": "q2"},
            {"role": "assistant", "content": "a2"},
        ]

        ctx = _ctx(env.session, history)
        result = await undo_service.undo_last_turn(ctx)

        assert not result.block_reason
        # Primary (matched) path trims the injected block together with the turn.
        assert [m.get("role") for m in ctx.conv.history] == ["user", "assistant"]
        assert all("_memory_injected" not in m for m in ctx.conv.history)
        # Parity: DB also holds exactly q1, a1.
        assert _contents(env.session, sid) == ["q1", "a1"]
