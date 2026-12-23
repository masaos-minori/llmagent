"""
tests/agent/test_turn_persistence.py

End-to-end tests for the turn-persistence boundary
(``scripts/agent/turn_persistence.py``): per-phase commit on the happy path,
the single ``ConversationPersistenceError`` type on failure, compensation that
deletes exactly the failed turn's rows, and memory restore to the turn-start
snapshot (REQ-001..REQ-004).

Also pins the REQ-004 public seam: the boundary reaches the message repository
only through ``AgentSession`` methods, and those wrappers return the written row
count.

Also covers the REQ-005 offload (REQ-001 off-loop-thread proof: boundary
writes run on a worker thread) and the REQ-006 contention acceptance (a held
write lock must not stall the event loop; the write completes within
``busy_timeout``) — both file-backed via ``TestOffloadedWrites``.

Uses the same in-memory SQLite pattern as test_agent_session.py: a real
in-memory connection wrapped by a fake ``SQLiteHelper`` so no real DB file or
sqlite-vec extension is required. The contention tests need a real DB file
because cross-connection ``busy_timeout`` waiting cannot be expressed on one
shared in-memory connection.
"""

from __future__ import annotations

import ast
import asyncio
import sqlite3
import threading
from collections.abc import Generator
from pathlib import Path
from unittest.mock import patch

import pytest
from agent.context import ConversationState
from agent.session import AgentSession
from agent.session_message_repo import SessionMessageRepository
from agent.turn_persistence import (
    CompensationStatus,
    ConversationPersistenceError,
    TurnPersistence,
    commit_compressed_history,
)
from db.helper import SQLiteHelper
from shared.types import LLMMessage

from tests.agent._config_test_defaults import MIN_DB_CONFIG
from tests.agent._session_test_store import (
    FaultInjectingFakeSQLiteHelper as _FakeSQLiteHelper,
)
from tests.agent._session_test_store import session_ddl

_SCHEMA_SQL = session_ddl()


@pytest.fixture(autouse=True)
def reset_fake_helper() -> Generator[None]:
    _FakeSQLiteHelper._initialized_conns.clear()
    yield


@pytest.fixture
def wired() -> Generator[tuple[sqlite3.Connection, dict[str, int]]]:
    """AgentSession + repo + in-memory DB; yields (connection, injector state)."""
    # check_same_thread=False: boundary writes now run on worker threads (REQ-005).
    conn = sqlite3.connect(":memory:", check_same_thread=False)
    conn.execute("PRAGMA foreign_keys=ON")
    conn.executescript(_SCHEMA_SQL)
    conn.execute("INSERT INTO sessions (session_id) VALUES (1)")
    conn.commit()

    # The fake helper ignores the typed config, so the shared fixture config is
    # only the constructor contract here (Plan row 15).
    state: dict[str, int] = {"fail_next": 0}

    def _make(target: str = "rag", **_kwargs: object) -> _FakeSQLiteHelper:  # noqa: ARG001 — target selects the fake's backing store but is unused in the body
        fake = _FakeSQLiteHelper(conn)
        fake._state = state
        return fake

    with (
        patch("agent.session_store_repo.SQLiteHelper", side_effect=_make),
        patch("agent.session_message_repo.SQLiteHelper", side_effect=_make),
    ):
        yield conn, state


def _message_rows(conn: sqlite3.Connection) -> list[tuple[int, str, str]]:
    return [
        (mid, role, content)
        for mid, role, content in conn.execute(
            "SELECT message_id, role, content FROM messages ORDER BY message_id"
        ).fetchall()
    ]


async def _boundary(
    session: AgentSession, conv: ConversationState, marker: int
) -> TurnPersistence:
    snapshot = await conv.snapshot_messages()
    repo = SessionMessageRepository(db_config=MIN_DB_CONFIG)
    session._message_repo = repo
    return TurnPersistence(session, conv, marker, snapshot)


# ── Happy path ────────────────────────────────────────────────────────────────


class TestHappyPath:
    async def test_save_phase_grouped_commits_rows(self, wired) -> None:
        conn, _state = wired
        session = AgentSession(db_config=MIN_DB_CONFIG)
        session.session_id = 1
        conv = ConversationState()
        boundary = await _boundary(session, conv, marker=0)

        await boundary.save_phase_grouped(
            [
                ("assistant", "answer", None, None),
                ("tool", "result", None, "call-1"),
            ]
        )

        rows = _message_rows(conn)
        assert [role for _, role, _ in rows] == ["assistant", "tool"]
        assert rows[0][2] == "answer"
        assert rows[1][2] == "result"

    async def test_save_and_replace_messages_route_through_boundary(
        self, wired
    ) -> None:
        conn, _state = wired
        session = AgentSession(db_config=MIN_DB_CONFIG)
        session.session_id = 1
        conv = ConversationState()
        boundary = await _boundary(session, conv, marker=0)

        await boundary.save("user", "hello")
        await boundary.replace_messages([{"role": "system", "content": "sys"}])

        roles = [role for _, role, _ in _message_rows(conn)]
        assert roles == ["system"]  # replace cleared the user row, inserted system


class TestCommitCompressedHistory:
    async def test_commit_compressed_history_sets_undo_floor_after_write(
        self, wired
    ) -> None:
        conn, _state = wired
        session = AgentSession(db_config=MIN_DB_CONFIG)
        session.session_id = 1
        conv = ConversationState()
        conv.undo_floor = 0
        boundary = await _boundary(session, conv, marker=0)
        history: list[LLMMessage] = [
            {"role": "user", "content": "a"},
            {"role": "assistant", "content": "b"},
        ]

        await commit_compressed_history(boundary, conv, history)

        assert conv.undo_floor == len(history)
        stored = conn.execute(
            "SELECT undo_floor_message_id FROM sessions WHERE session_id = 1"
        ).fetchone()[0]
        assert stored == len(history)

    async def test_commit_compressed_history_keeps_the_floor_when_the_write_fails(
        self, wired
    ) -> None:
        _conn, _state = wired
        session = AgentSession(db_config=MIN_DB_CONFIG)
        session.session_id = 1
        conv = ConversationState()
        conv.history = [{"role": "user", "content": "before"}]
        conv.undo_floor = 1
        boundary = await _boundary(session, conv, marker=0)

        with (
            patch.object(
                SessionMessageRepository,
                "replace_messages",
                side_effect=sqlite3.OperationalError("injected rewrite failure"),
            ),
            pytest.raises(ConversationPersistenceError),
        ):
            await commit_compressed_history(
                boundary, conv, [{"role": "user", "content": "after"}]
            )

        assert conv.undo_floor == 1
        assert [m["content"] for m in conv.history] == ["before"]


# ── Exception type ─────────────────────────────────────────────────────────────


class TestExceptionType:
    async def test_db_failure_surfaces_as_persistence_error(self, wired) -> None:
        _conn, state = wired
        session = AgentSession(db_config=MIN_DB_CONFIG)
        session.session_id = 1
        conv = ConversationState()
        boundary = await _boundary(session, conv, marker=0)

        state["fail_next"] = 1
        with pytest.raises(ConversationPersistenceError) as exc_info:
            await boundary.save_phase_grouped([("assistant", "x", None, None)])

        # REQ-003: original sqlite3.Error chained on __cause__
        assert isinstance(exc_info.value.__cause__, sqlite3.Error)
        assert isinstance(exc_info.value.cause, sqlite3.Error)


# ── Compensation ───────────────────────────────────────────────────────────────


class TestCompensation:
    async def test_deletes_only_turn_rows_not_prior_turns(self, wired) -> None:
        conn, state = wired
        # Prior turns occupy message_id 1 and 2; this turn's marker is 2.
        conn.executemany(
            "INSERT INTO messages (session_id, role, content) VALUES (1, ?, ?)",
            [("user", "prior-1"), ("assistant", "prior-2")],
        )
        conn.commit()

        session = AgentSession(db_config=MIN_DB_CONFIG)
        session.session_id = 1
        conv = ConversationState()
        conv.history = [
            {"role": "user", "content": "prior-1"},
            {"role": "assistant", "content": "prior-2"},
        ]
        boundary = await _boundary(session, conv, marker=2)

        # Phase 1 of the turn commits (single save autocommits): message_id 3.
        await boundary.save("user", "turn-3")
        assert [role for _, role, _ in _message_rows(conn)] == [
            "user",
            "assistant",
            "user",
        ]

        # Phase 2 fails; compensation must delete only the turn's row (id 3).
        state["fail_next"] = 1
        with pytest.raises(ConversationPersistenceError):
            await boundary.save_phase_grouped([("assistant", "p", None, None)])

        # AC-002: prior-turn rows (1,2) survive; zero of this turn's rows remain.
        rows = _message_rows(conn)
        assert [role for _, role, _ in rows] == ["user", "assistant"]
        assert rows[0][2] == "prior-1"
        assert rows[1][2] == "prior-2"

    async def test_compensation_leaves_zero_rows_for_fresh_turn(self, wired) -> None:
        conn, state = wired
        session = AgentSession(db_config=MIN_DB_CONFIG)
        session.session_id = 1
        conv = ConversationState()
        boundary = await _boundary(session, conv, marker=0)

        # Two phases: first commits, second fails.
        await boundary.save("user", "q")
        state["fail_next"] = 1
        with pytest.raises(ConversationPersistenceError):
            await boundary.save_phase_grouped(
                [
                    ("assistant", "a", None, None),
                    ("tool", "t", None, "c"),
                ]
            )

        assert _message_rows(conn) == []


# ── rollback_partial_turn (non-persistence escaping exception) ─────────────────


class TestRollbackPartialTurn:
    async def test_rollback_after_commit_compensates_and_returns_true(
        self, wired
    ) -> None:
        conn, _state = wired
        conn.executemany(
            "INSERT INTO messages (session_id, role, content) VALUES (1, ?, ?)",
            [("user", "prior-1"), ("assistant", "prior-2")],
        )
        conn.commit()

        session = AgentSession(db_config=MIN_DB_CONFIG)
        session.session_id = 1
        conv = ConversationState()
        conv.history = [
            {"role": "user", "content": "prior-1"},
            {"role": "assistant", "content": "prior-2"},
        ]
        boundary = await _boundary(session, conv, marker=2)

        # A committed write flips the flag; a later non-sqlite3.Error escapes.
        await boundary.save("user", "turn-3")
        assert await boundary.rollback_partial_turn() is True

        # REQ-001/REQ-004: partial turn rows gone, prior-turn rows survive.
        rows = _message_rows(conn)
        assert [role for _, role, _ in rows] == ["user", "assistant"]

        # Memory restored to the turn-start snapshot element-wise.
        assert conv.history == [
            {"role": "user", "content": "prior-1"},
            {"role": "assistant", "content": "prior-2"},
        ]

    async def test_rollback_before_commit_is_noop_and_returns_false(
        self, wired
    ) -> None:
        conn, _state = wired
        session = AgentSession(db_config=MIN_DB_CONFIG)
        session.session_id = 1
        conv = ConversationState()
        conv.history = [{"role": "user", "content": "start"}]
        boundary = await _boundary(session, conv, marker=0)

        # No write committed; compensation must not run.
        assert await boundary.rollback_partial_turn() is False
        assert _message_rows(conn) == []

    async def test_compensation_failure_marks_degraded(self, wired) -> None:
        conn, state = wired
        conn.executemany(
            "INSERT INTO messages (session_id, role, content) VALUES (1, ?, ?)",
            [("user", "prior-1"), ("assistant", "prior-2")],
        )
        conn.commit()

        session = AgentSession(db_config=MIN_DB_CONFIG)
        session.session_id = 1
        conv = ConversationState()
        conv.history = [
            {"role": "user", "content": "prior-1"},
            {"role": "assistant", "content": "prior-2"},
        ]
        conv.undo_floor = 2  # turn-start value
        boundary = await _boundary(session, conv, marker=2)

        await boundary.save("user", "turn-3")
        conv.undo_floor = 5  # the manager's in-memory update during the turn

        # The committed write flips the flag; the compensation delete fails.
        state["fail_next"] = 1
        assert await boundary.rollback_partial_turn() is True

        # REQ-001 (sessrev002): the failed attempt marks the session degraded.
        assert session.is_degraded

        # REQ-003: the finally restore is unchanged — memory back to the
        # turn-start snapshot and the undo floor to its turn-start value.
        assert conv.history == [
            {"role": "user", "content": "prior-1"},
            {"role": "assistant", "content": "prior-2"},
        ]
        assert conv.undo_floor == 2


# ── Snapshot restore ───────────────────────────────────────────────────────────


class TestDegradedTurnEntry:
    async def test_turn_boundary_refuses_while_degraded_and_accepts_after_a_transition(
        self, wired
    ) -> None:
        session = AgentSession(db_config=MIN_DB_CONFIG)
        session.session_id = 1
        conv = ConversationState()
        session.mark_degraded()

        with pytest.raises(RuntimeError, match="degraded"):
            await session.turn_boundary(conv)

        session.switch_session(1)

        assert await session.turn_boundary(conv) is not None


class TestSnapshotRestore:
    async def test_memory_restored_to_turn_start_snapshot(self, wired) -> None:
        conn, state = wired
        session = AgentSession(db_config=MIN_DB_CONFIG)
        session.session_id = 1
        conv = ConversationState()
        conv.history = [{"role": "user", "content": "start"}]
        boundary = await _boundary(session, conv, marker=0)

        # History mutates during the (failed) turn.
        conv.history.append({"role": "assistant", "content": "partial"})

        state["fail_next"] = 1
        with pytest.raises(ConversationPersistenceError):
            await boundary.save_phase_grouped([("assistant", "x", None, None)])

        # AC-004: memory equals the turn-start snapshot element-wise.
        assert conv.history == [{"role": "user", "content": "start"}]


# ── Rewrite compensation (Row 02 pre-image restore) ───────────────────────────


class TestRewriteCompensation:
    """Compensation after a successful compression rewrite (REQ-002, REQ-003, REQ-004)."""

    async def test_restore_after_rewrite_returns_turn_start_rows(self, wired) -> None:
        conn, state = wired
        conn.executemany(
            "INSERT INTO messages (session_id, role, content) VALUES (1, ?, ?)",
            [("user", "prior-a"), ("assistant", "prior-b")],
        )
        conn.commit()
        prior = conn.execute(
            "SELECT message_id, created_at FROM messages WHERE session_id = 1"
            " ORDER BY message_id"
        ).fetchall()

        session = AgentSession(db_config=MIN_DB_CONFIG)
        session.session_id = 1
        conv = ConversationState()
        boundary = await _boundary(session, conv, marker=2)

        # Compression rewrite succeeds and captures the pre-rewrite image.
        await boundary.replace_messages([{"role": "assistant", "content": "summary"}])

        # A later turn write fails: compensation restores the captured image.
        state["fail_next"] = 1
        with pytest.raises(ConversationPersistenceError):
            await boundary.save_phase_grouped([("assistant", "partial", None, None)])

        rows = _message_rows(conn)
        assert rows == [(1, "user", "prior-a"), (2, "assistant", "prior-b")]
        restored = conn.execute(
            "SELECT message_id, created_at FROM messages WHERE session_id = 1"
            " ORDER BY message_id"
        ).fetchall()
        assert restored == prior  # original message_id and created_at survive (REQ-001)

    async def test_second_rewrite_does_not_move_the_captured_image(self, wired) -> None:
        conn, state = wired
        conn.executemany(
            "INSERT INTO messages (session_id, role, content) VALUES (1, ?, ?)",
            [("user", "prior-a"), ("assistant", "prior-b")],
        )
        conn.commit()

        session = AgentSession(db_config=MIN_DB_CONFIG)
        session.session_id = 1
        conv = ConversationState()
        boundary = await _boundary(session, conv, marker=2)

        # First-image-only: rewrite A captures the image; rewrite B keeps A's image.
        await boundary.replace_messages([{"role": "assistant", "content": "summaryA"}])
        await boundary.replace_messages([{"role": "assistant", "content": "summaryB"}])

        state["fail_next"] = 1
        with pytest.raises(ConversationPersistenceError):
            await boundary.save_phase_grouped([("assistant", "partial", None, None)])

        # Restored rows are the pre-rewrite-A rows, not anything rewrite B produced.
        assert _message_rows(conn) == [
            (1, "user", "prior-a"),
            (2, "assistant", "prior-b"),
        ]

    async def test_failing_restore_leaves_rows_and_raises(self, wired) -> None:
        conn, state = wired
        conn.executemany(
            "INSERT INTO messages (session_id, role, content) VALUES (1, ?, ?)",
            [("user", "prior-a"), ("assistant", "prior-b")],
        )
        conn.commit()

        session = AgentSession(db_config=MIN_DB_CONFIG)
        session.session_id = 1
        conv = ConversationState()
        boundary = await _boundary(session, conv, marker=2)
        await boundary.replace_messages([{"role": "assistant", "content": "summary"}])

        state["fail_next"] = 1
        with patch.object(
            SessionMessageRepository,
            "restore_session_image",
            side_effect=sqlite3.OperationalError("injected restore failure"),
        ):
            with pytest.raises(ConversationPersistenceError):
                await boundary.save_phase_grouped(
                    [("assistant", "partial", None, None)]
                )

        # AC-2: the failed restore rolled back atomically and the boundary did
        # NOT fall back to delete-above-marker (which would leave zero rows);
        # the post-rewrite rows are untouched.
        assert _message_rows(conn) == [(3, "assistant", "summary")]

    async def test_append_only_turn_captures_no_image(self, wired) -> None:
        conn, state = wired
        conn.executemany(
            "INSERT INTO messages (session_id, role, content) VALUES (1, ?, ?)",
            [("user", "prior-a"), ("assistant", "prior-b")],
        )
        conn.commit()

        session = AgentSession(db_config=MIN_DB_CONFIG)
        session.session_id = 1
        conv = ConversationState()
        boundary = await _boundary(session, conv, marker=2)

        await boundary.save("user", "turn-c")  # no rewrite: append-only turn
        state["fail_next"] = 1
        with pytest.raises(ConversationPersistenceError):
            await boundary.save_phase_grouped([("assistant", "partial", None, None)])

        assert boundary._pre_rewrite_image is None
        # REQ-004: unchanged delete-above-marker compensation; prior rows survive.
        assert _message_rows(conn) == [
            (1, "user", "prior-a"),
            (2, "assistant", "prior-b"),
        ]

    async def test_conv_undo_floor_restored_after_rewrite_compensation(
        self, wired
    ) -> None:
        _conn, state = wired
        session = AgentSession(db_config=MIN_DB_CONFIG)
        session.session_id = 1
        conv = ConversationState()
        conv.undo_floor = 0  # turn-start value
        boundary = await _boundary(session, conv, marker=0)

        await boundary.replace_messages([{"role": "assistant", "content": "summary"}])
        conv.undo_floor = 3  # the manager's post-rewrite in-memory update

        state["fail_next"] = 1
        with pytest.raises(ConversationPersistenceError):
            await boundary.save_phase_grouped([("assistant", "partial", None, None)])

        # REQ-003/AC-3: the in-memory /undo floor matches its turn-start value.
        assert conv.undo_floor == 0


# ── Offloaded writes (REQ-005 off-thread proof, REQ-006 contention) ───────────


@pytest.fixture
def file_wired(tmp_path: Path) -> Generator[str]:
    """File-backed DB with the real ``SQLiteHelper`` (2000 ms busy_timeout).

    Yields the DB path. Cross-connection ``busy_timeout`` waiting needs a real
    DB file, so these tests bypass the shared in-memory fake helper. The
    explicit-path branch of ``SQLiteHelper`` bypasses ``build_db_config()``.
    """
    db_path = str(tmp_path / "turn.db")
    seed = sqlite3.connect(db_path)
    # WAL must be pre-enabled in the file: a journal_mode change under another
    # connection's held lock returns SQLITE_BUSY without invoking busy_timeout.
    seed.execute("PRAGMA journal_mode=WAL")
    seed.executescript(_SCHEMA_SQL)
    seed.execute("INSERT INTO sessions (session_id) VALUES (1)")
    seed.commit()
    seed.close()

    def _make(target: str = "session", **_kwargs: object) -> SQLiteHelper:  # noqa: ARG001 — repo passes target positionally
        return SQLiteHelper(db_path=db_path, sqlite_busy_timeout_ms=2000)

    with patch("agent.session_message_repo.SQLiteHelper", side_effect=_make):
        yield db_path


class TestOffloadedWrites:
    """Boundary writes run off the event loop and survive a held write lock."""

    async def test_phase_write_runs_off_loop_thread(self, file_wired: str) -> None:
        """REQ-001/REQ-005: the repository write runs on a worker thread.

        The spy wraps (not replaces) the real ``save_phase_grouped`` so the
        per-call connection pattern inside ``asyncio.to_thread`` is what gets
        proven: the recorded thread identity differs from the loop thread's.
        """
        loop_thread = threading.get_ident()
        real = SessionMessageRepository.save_phase_grouped
        seen: list[int] = []

        def _spy(
            self: SessionMessageRepository, session_id: int, messages: list
        ) -> int:
            seen.append(threading.get_ident())
            return real(self, session_id, messages)

        session = AgentSession(db_config=MIN_DB_CONFIG)
        session.session_id = 1
        conv = ConversationState()
        boundary = await _boundary(session, conv, marker=0)

        with patch.object(SessionMessageRepository, "save_phase_grouped", _spy):
            await boundary.save_phase_grouped([("assistant", "off-thread", None, None)])

        assert seen and seen[0] != loop_thread
        conn = sqlite3.connect(file_wired)
        try:
            rows = conn.execute("SELECT role, content FROM messages").fetchall()
        finally:
            conn.close()
        assert rows == [("assistant", "off-thread")]

    async def test_locked_write_does_not_stall_event_loop(
        self, file_wired: str
    ) -> None:
        """REQ-006: a held write lock must not block the loop; write lands within busy_timeout.

        A dedicated locker thread holds the write lock with ``BEGIN IMMEDIATE``
        until released. While the boundary write waits on ``busy_timeout``
        (2000 ms), a 50 ms heartbeat keeps ticking on the loop; the write then
        completes after the locker commits. Tick counts are asserted with lower
        bounds, not exact timing.
        """
        release = threading.Event()
        locked = threading.Event()

        def _locker() -> None:
            conn = sqlite3.connect(file_wired, isolation_level=None)
            try:
                conn.execute("BEGIN IMMEDIATE")
                conn.execute(
                    "INSERT INTO messages (session_id, role, content) VALUES (1, 'locker', 'held')"
                )
                locked.set()
                release.wait(timeout=5)
                conn.execute("COMMIT")
            finally:
                conn.close()

        locker = threading.Thread(target=_locker, daemon=True)
        locker.start()
        assert locked.wait(timeout=2)  # lock held before the boundary write starts

        session = AgentSession(db_config=MIN_DB_CONFIG)
        session.session_id = 1
        conv = ConversationState()
        boundary = await _boundary(session, conv, marker=0)

        ticks = 0

        async def _heartbeat() -> None:
            nonlocal ticks
            while True:
                ticks += 1
                await asyncio.sleep(0.05)

        heartbeat = asyncio.ensure_future(_heartbeat())
        try:
            task = asyncio.ensure_future(
                boundary.save_phase_grouped([("assistant", "waiting", None, None)])
            )
            await asyncio.sleep(0.15)
            assert not task.done()  # write still waiting on the held lock
            ticks_at_pause = ticks
            await asyncio.sleep(0.15)
            assert not task.done()
            assert ticks > ticks_at_pause  # loop kept ticking while the write waited
        finally:
            heartbeat.cancel()
            release.set()
            locker.join(timeout=5)

        await task  # completes well within the 2000 ms busy_timeout
        assert ticks >= 2
        conn = sqlite3.connect(file_wired)
        try:
            rows = conn.execute(
                "SELECT role, content FROM messages ORDER BY message_id"
            ).fetchall()
        finally:
            conn.close()
        assert ("assistant", "waiting") in rows


# ── Pre-write phase-group validation (REQ-001, AC-1) ──────────────────────────


class TestPreWriteValidation:
    """The boundary validates the whole phase group before dispatching the write."""

    async def test_invalid_role_mixed_with_valid_rejects_whole_group(
        self, wired
    ) -> None:
        conn, _state = wired
        session = AgentSession(db_config=MIN_DB_CONFIG)
        session.session_id = 1
        conv = ConversationState()
        boundary = await _boundary(session, conv, marker=0)

        with pytest.raises(ConversationPersistenceError, match="invalid role"):
            await boundary.save_phase_grouped(
                [("assistant", "a", None, None), ("bogus", "b", None, None)]
            )

        # AC-1: rejected before any write, so nothing needed compensating.
        assert _message_rows(conn) == []

    async def test_rejection_reports_not_needed_status(self, wired) -> None:
        _conn, _state = wired
        session = AgentSession(db_config=MIN_DB_CONFIG)
        session.session_id = 1
        conv = ConversationState()
        boundary = await _boundary(session, conv, marker=0)

        with pytest.raises(ConversationPersistenceError) as exc_info:
            await boundary.save("bogus", "x")
        assert exc_info.value.compensation is CompensationStatus.NOT_NEEDED

    async def test_missing_session_id_rejects_the_group(self, wired) -> None:
        conn, _state = wired
        session = AgentSession(db_config=MIN_DB_CONFIG)
        conv = ConversationState()
        boundary = await _boundary(session, conv, marker=0)

        with pytest.raises(ConversationPersistenceError, match="no session_id"):
            await boundary.save_phase_grouped([("assistant", "a", None, None)])
        assert _message_rows(conn) == []

    async def test_replace_messages_rejects_missing_session_id(self, wired) -> None:
        conn, _state = wired
        session = AgentSession(db_config=MIN_DB_CONFIG)
        conv = ConversationState()
        boundary = await _boundary(session, conv, marker=0)

        with pytest.raises(ConversationPersistenceError, match="no session_id"):
            await boundary.replace_messages([{"role": "system", "content": "sys"}])
        assert _message_rows(conn) == []


# ── Inserted-count comparison (REQ-002, AC-1) ────────────────────────────────


class TestInsertedCountComparison:
    """A write is marked committed only when the inserted count matches the
    expected count (decision D3)."""

    async def test_count_mismatch_fails_and_is_not_committed(self, wired) -> None:
        conn, _state = wired
        session = AgentSession(db_config=MIN_DB_CONFIG)
        session.session_id = 1
        conv = ConversationState()
        boundary = await _boundary(session, conv, marker=0)

        with patch.object(session._message_repo, "save_phase_grouped", return_value=1):
            with pytest.raises(ConversationPersistenceError) as exc_info:
                await boundary.save_phase_grouped(
                    [
                        ("assistant", "a", None, None),
                        ("tool", "t", None, "x"),
                    ]
                )

        # The public string is masked (AC-4); the count failure is on the cause.
        assert isinstance(exc_info.value.cause, RuntimeError)
        assert "inserted count" in str(exc_info.value.cause)
        # A mismatch is not a committed write: rollback_partial_turn stays False.
        assert await boundary.rollback_partial_turn() is False
        assert _message_rows(conn) == []

    async def test_zero_row_write_from_non_empty_group_is_not_committed(
        self, wired
    ) -> None:
        conn, _state = wired
        session = AgentSession(db_config=MIN_DB_CONFIG)
        session.session_id = 1
        conv = ConversationState()
        boundary = await _boundary(session, conv, marker=0)

        with patch.object(session._message_repo, "save_phase_grouped", return_value=0):
            with pytest.raises(ConversationPersistenceError) as exc_info:
                await boundary.save_phase_grouped([("assistant", "a", None, None)])

        assert isinstance(exc_info.value.cause, RuntimeError)
        assert "inserted count" in str(exc_info.value.cause)
        assert await boundary.rollback_partial_turn() is False
        assert _message_rows(conn) == []

    async def test_matching_count_marks_the_write_committed(self, wired) -> None:
        conn, _state = wired
        session = AgentSession(db_config=MIN_DB_CONFIG)
        session.session_id = 1
        conv = ConversationState()
        boundary = await _boundary(session, conv, marker=0)

        await boundary.save_phase_grouped([("assistant", "a", None, None)])
        assert [role for _, role, _ in _message_rows(conn)] == ["assistant"]
        # A committed write is what makes a later rollback run (REQ-004).
        assert await boundary.rollback_partial_turn() is True
        assert _message_rows(conn) == []  # compensation removed the turn's row


# ── Compensation status (REQ-003, AC-2) ──────────────────────────────────────


class TestCompensationStatus:
    async def test_clean_rollback_reports_completed(self, wired) -> None:
        conn, state = wired
        session = AgentSession(db_config=MIN_DB_CONFIG)
        session.session_id = 1
        conv = ConversationState()
        boundary = await _boundary(session, conv, marker=0)

        await boundary.save("user", "committed")
        state["fail_next"] = 1
        with pytest.raises(ConversationPersistenceError) as exc_info:
            await boundary.save_phase_grouped([("assistant", "a", None, None)])

        assert exc_info.value.compensation is CompensationStatus.COMPLETED
        assert session.is_degraded is False
        assert _message_rows(conn) == []

    async def test_no_committed_write_reports_not_needed(self, wired) -> None:
        _conn, state = wired
        session = AgentSession(db_config=MIN_DB_CONFIG)
        session.session_id = 1
        conv = ConversationState()
        boundary = await _boundary(session, conv, marker=0)

        state["fail_next"] = 1
        with pytest.raises(ConversationPersistenceError) as exc_info:
            await boundary.save("user", "x")
        assert exc_info.value.compensation is CompensationStatus.NOT_NEEDED

    async def test_failed_compensation_reports_failed_and_marks_degraded(
        self, wired
    ) -> None:
        _conn, state = wired
        session = AgentSession(db_config=MIN_DB_CONFIG)
        session.session_id = 1
        conv = ConversationState()
        boundary = await _boundary(session, conv, marker=0)

        await boundary.save("user", "committed")
        # The write fails, then the compensation delete fails too.
        state["fail_next"] = 2
        with pytest.raises(ConversationPersistenceError) as exc_info:
            await boundary.save_phase_grouped([("assistant", "a", None, None)])

        # AC-3: the failure is distinguishable from a clean rollback and the
        # session is marked degraded through the session object.
        assert exc_info.value.compensation is CompensationStatus.FAILED
        assert session.is_degraded is True


# ── Safe public error string (REQ-005, AC-4) ─────────────────────────────────


class TestSafePublicErrorString:
    async def test_public_string_carries_no_raw_sqlite_detail(self, wired) -> None:
        _conn, state = wired
        session = AgentSession(db_config=MIN_DB_CONFIG)
        session.session_id = 1
        conv = ConversationState()
        boundary = await _boundary(session, conv, marker=0)

        state["fail_next"] = 1
        with pytest.raises(ConversationPersistenceError) as exc_info:
            await boundary.save("user", "x")

        text = str(exc_info.value)
        assert "injected turn-persistence failure" not in text
        assert "DatabaseError" in text
        # The raw cause stays available for internal logs only.
        assert isinstance(exc_info.value.cause, sqlite3.Error)

    def test_public_string_carries_only_the_masked_type_name(self) -> None:
        cause = sqlite3.OperationalError('database is locked api_key="sk-secret-value"')
        err = ConversationPersistenceError("turn not persisted", cause=cause)

        # AC-4: the public string is the message plus the masked exception type
        # name; the cause detail, including any secret, stays internal.
        assert str(err) == "turn not persisted: OperationalError"
        assert "sk-secret-value" not in str(err)
        assert err.cause is cause
        assert err.compensation is CompensationStatus.NOT_NEEDED


# ── Public seam (REQ-004) ─────────────────────────────────────────────────────

_TURN_PERSISTENCE_SOURCE = (
    Path(__file__).resolve().parents[2] / "scripts" / "agent" / "turn_persistence.py"
)


class TestPublicSeam:
    def test_turn_persistence_has_no_private_repo_reach(self) -> None:
        """The boundary may only write through public AgentSession methods.

        The scan is AST-based: the module docstring's ``session_message_repo``
        mention is a string constant, not an attribute access.
        """
        tree = ast.parse(_TURN_PERSISTENCE_SOURCE.read_text(encoding="utf-8"))
        reaches = [
            node.attr
            for node in ast.walk(tree)
            if isinstance(node, ast.Attribute) and node.attr == "_message_repo"
        ]
        assert reaches == []

    async def test_session_wrappers_return_written_counts(self, wired) -> None:
        """The public wrappers return the repository's written-row count."""
        conn, _state = wired
        session = AgentSession(db_config=MIN_DB_CONFIG)
        session.session_id = 1

        assert session.save("user", "one") == 1
        assert (
            session.save_phase_grouped(
                [("user", "two", None, None), ("assistant", "three", None, None)]
            )
            == 2
        )
        assert session.save_phase_grouped([("user", "four", None, None)]) == 1
        assert [role for _, role, _ in _message_rows(conn)] == [
            "user",
            "user",
            "assistant",
            "user",
        ]

    async def test_replace_session_messages_returns_boundary(self, wired) -> None:
        """The by-session-id wrapper returns the persisted /undo boundary."""
        conn, _state = wired
        session = AgentSession(db_config=MIN_DB_CONFIG)
        session.session_id = 1
        messages: list[LLMMessage] = [{"role": "user", "content": "kept"}]

        boundary = session.replace_session_messages(1, messages)

        assert isinstance(boundary, int)
        assert (
            conn.execute(
                "SELECT undo_floor_message_id FROM sessions WHERE session_id = 1"
            ).fetchone()[0]
            == boundary
        )
