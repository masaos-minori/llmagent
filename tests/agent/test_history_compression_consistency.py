"""tests/test_history_compression_consistency.py
History compression/undo consistency tests.

Locks down: replace_messages() atomicity after compression, undo_last_turn()
behavior on compressed history, and fallback truncation in-memory contract.
"""

from __future__ import annotations

import asyncio
import sqlite3
from collections.abc import Generator
from types import SimpleNamespace
from typing import cast
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import orjson
import pytest
from agent.commands.cmd_context import _ContextMixin
from agent.context import AgentContext, ConversationState
from agent.conversation_state_manager import ConversationStateManager
from agent.history import HistoryManager, is_conversation_summary
from agent.services.session_restore import restore_session
from agent.services.undo_service import undo_last_turn
from agent.session import AgentSession
from agent.session_message_repo import SessionMessageRepository
from agent.turn_persistence import ConversationPersistenceError
from shared.types import LLMMessage

from tests.agent._config_test_defaults import MIN_DB_CONFIG
from tests.agent._session_test_store import FakeSQLiteHelper as _FakeSQLiteHelper
from tests.agent._session_test_store import session_ddl


def _msgs(result):
    """Unwrap (messages, session_found) tuple returned by fetch_messages."""
    if isinstance(result, tuple):
        return result[0]
    return result


_SCHEMA_SQL = session_ddl()


@pytest.fixture
def repo() -> Generator[SessionMessageRepository]:
    conn = sqlite3.connect(":memory:")
    conn.executescript(_SCHEMA_SQL)
    conn.execute("INSERT INTO sessions (session_id) VALUES (1)")
    conn.commit()
    fake = _FakeSQLiteHelper(conn)

    with patch("agent.session_message_repo.SQLiteHelper", return_value=fake):
        yield SessionMessageRepository(session_id=1, db_config=MIN_DB_CONFIG)


@pytest.fixture
def session_and_conn() -> Generator[tuple[AgentSession, sqlite3.Connection]]:
    # check_same_thread=False: boundary writes run on worker threads (REQ-005).
    conn = sqlite3.connect(":memory:", check_same_thread=False)
    conn.executescript(_SCHEMA_SQL)
    conn.execute("INSERT INTO sessions (session_id) VALUES (1)")
    conn.commit()
    fake = _FakeSQLiteHelper(conn)

    with (
        patch("agent.session_store_repo.SQLiteHelper", return_value=fake),
        patch("agent.session_message_repo.SQLiteHelper", return_value=fake),
    ):
        s = AgentSession(db_config=MIN_DB_CONFIG)
        s.session_id = 1
        s._message_repo = SessionMessageRepository(
            session_id=1, db_config=MIN_DB_CONFIG
        )
        yield s, conn


def _make_history(n_turns: int) -> list[LLMMessage]:
    messages: list[LLMMessage] = []
    for i in range(n_turns):
        messages.append({"role": "user", "content": f"User message {i}"})
        messages.append({"role": "assistant", "content": f"Assistant reply {i}"})
    return messages


def _make_manager(char_limit: int = 1) -> HistoryManager:
    return HistoryManager(
        http=AsyncMock(spec=httpx.AsyncClient),
        llm_url="http://localhost:8002/v1/chat/completions",
        char_limit=char_limit,
        compress_turns=2,
        compress_temperature=0.1,
        compress_max_tokens=200,
        protect_turns=0,
    )


# --- Compression -> reload ---


def test_reload_after_compression_restores_compressed_history(
    repo: SessionMessageRepository,
) -> None:
    """After replace_messages(), fetch_messages() must return only the summary."""
    for msg in _make_history(5):
        repo.save(msg["role"], msg["content"])

    summary_msg: LLMMessage = {"role": "assistant", "content": "[SUMMARY] compressed"}
    repo.replace_messages(1, [summary_msg])

    loaded = _msgs(repo.fetch_messages(1))
    assert len(loaded) == 1
    assert loaded[0]["content"] == "[SUMMARY] compressed"


def test_reload_after_compression_no_original_rows_remain(
    repo: SessionMessageRepository,
) -> None:
    """replace_messages() must remove ALL prior rows for the session."""
    for msg in _make_history(3):
        repo.save(msg["role"], msg["content"])

    repo.replace_messages(1, [{"role": "assistant", "content": "[SUMMARY]"}])

    loaded = _msgs(repo.fetch_messages(1))
    assert all("[SUMMARY]" in m["content"] for m in loaded)


def test_replace_messages_preserves_role_sequence(
    repo: SessionMessageRepository,
) -> None:
    for msg in _make_history(2):
        repo.save(msg["role"], msg["content"])
    compressed: list[LLMMessage] = [
        {"role": "user", "content": "summarized user context"},
        {"role": "assistant", "content": "[SUMMARY]"},
    ]
    repo.replace_messages(1, compressed)
    loaded = _msgs(repo.fetch_messages(1))
    assert [m["role"] for m in loaded] == ["user", "assistant"]


# --- /undo after compression ---


def test_undo_after_compression_removes_summary_message(
    session_and_conn: tuple[AgentSession, sqlite3.Connection],
) -> None:
    """/undo after compression removes the user+summary turn from DB."""
    session, conn = session_and_conn
    conn.execute(
        "INSERT INTO messages (session_id, role, content) VALUES (1, 'user', 'user')"
    )
    conn.execute(
        "INSERT INTO messages (session_id, role, content) VALUES (1, 'assistant', '[SUMMARY]')"
    )
    conn.commit()

    session.undo_last_turn()

    loaded = _msgs(session.fetch_messages(1))
    assert not any("[SUMMARY]" in m.get("content", "") for m in loaded)


def test_undo_on_single_compressed_message_is_safe(
    session_and_conn: tuple[AgentSession, sqlite3.Connection],
) -> None:
    """Undo when only the assistant summary remains (no user row) is a no-op."""
    session, conn = session_and_conn
    conn.execute(
        "INSERT INTO messages (session_id, role, content) VALUES (1, 'assistant', '[SUMMARY]')"
    )
    conn.commit()

    deleted = session.undo_last_turn()

    assert len(deleted) == 0
    loaded = _msgs(session.fetch_messages(1))
    assert len(loaded) == 1


# --- Undo invariants ---


def test_undo_last_turn_returns_deleted_count(
    session_and_conn: tuple[AgentSession, sqlite3.Connection],
) -> None:
    """undo_last_turn() returns the number of rows deleted."""
    session, conn = session_and_conn
    conn.execute(
        "INSERT INTO messages (session_id, role, content) VALUES (1, 'user', 'q')"
    )
    conn.execute(
        "INSERT INTO messages (session_id, role, content) VALUES (1, 'assistant', 'a')"
    )
    conn.commit()

    deleted = session.undo_last_turn()
    assert len(deleted) == 2


def test_undo_empty_session_returns_zero(
    session_and_conn: tuple[AgentSession, sqlite3.Connection],
) -> None:
    """undo_last_turn() on an empty session returns 0 without raising."""
    session, _ = session_and_conn
    deleted = session.undo_last_turn()
    assert len(deleted) == 0


# --- Fallback truncation (in-memory only) ---


async def test_fallback_truncation_reduces_history_size() -> None:
    """_fallback_truncate() returns a shorter history; operates in-memory only."""
    mgr = _make_manager(char_limit=100)
    history = _make_history(10)  # 20 messages, well over 100 chars
    new_history, result = await mgr._fallback_truncate(history)
    assert len(new_history) < len(history)
    assert result.is_fallback is True


async def test_fallback_truncation_result_flags() -> None:
    """_fallback_truncate() returns is_fallback=True and summary_added=False."""
    mgr = _make_manager(char_limit=100)
    history = _make_history(5)
    _, result = await mgr._fallback_truncate(history)
    assert result.is_fallback is True
    assert result.summary_added is False


# --- Message count invariants ---


def test_compress_result_count_matches_replace(repo: SessionMessageRepository) -> None:
    """Number of messages passed to replace_messages() must match fetch_messages() output."""
    for msg in _make_history(4):
        repo.save(msg["role"], msg["content"])

    compressed_messages: list[LLMMessage] = [
        {"role": "assistant", "content": "[SUMMARY of 8 messages]"}
    ]
    repo.replace_messages(1, compressed_messages)
    loaded = _msgs(repo.fetch_messages(1))
    assert len(loaded) == len(compressed_messages)


# --- Compression entry points establish the /undo boundary (rows 08/09) ---


class _TurnBoundaryStub:
    """Minimal persistence-boundary stand-in delegating to the real session.

    Lets ``ConversationStateManager`` route its compression write through
    ``ctx.turn.persistence_boundary`` (SEQ-06) against the real patched DB used by
    these consistency tests, without constructing a full ``TurnPersistence``.
    """

    def __init__(self, session: AgentSession) -> None:
        self._session = session

    async def replace_messages(self, messages: list[LLMMessage]) -> int | None:
        return self._session.replace_messages(messages)


def _compression_ctx(
    session: AgentSession,
    history: list[LLMMessage],
    *,
    force: bool,
) -> object:
    """Build a minimal ctx driving a compression entry point.

    ``session`` is backed by a real (patched) in-memory DB so that
    ``replace_messages()`` persists the boundary; ``hist_mgr`` is stubbed to
    return a compressed result with ``compressed_count > 0``.
    """
    conv = ConversationState()
    conv.history = list(history)
    conv.undo_floor = 0
    conv.system_prompt_content = ""
    result = SimpleNamespace(compressed_count=1, summary_added=True, is_fallback=False)
    if force:
        hist_mgr = SimpleNamespace(
            compress_turns=2,
            force_compress=AsyncMock(return_value=(list(history), result)),
        )
    else:
        hist_mgr = SimpleNamespace(
            compress=AsyncMock(return_value=(list(history), result)),
        )
    return SimpleNamespace(
        conv=conv,
        session=session,
        turn=SimpleNamespace(persistence_boundary=_TurnBoundaryStub(session)),
        services_required=SimpleNamespace(hist_mgr=hist_mgr),
    )


async def test_manager_path_sets_undo_floor_to_snapshot_length(
    session_and_conn: tuple[AgentSession, sqlite3.Connection],
) -> None:
    session, conn = session_and_conn
    history = _make_history(4)  # 8 messages
    ctx = cast(AgentContext, _compression_ctx(session, history, force=False))
    mgr = ConversationStateManager(ctx, tasks=set(), on_discard=lambda t: None)
    await mgr.handle_history_compression()
    assert ctx.conv.undo_floor == len(history)
    boundary = conn.execute(
        "SELECT undo_floor_message_id FROM sessions WHERE session_id = 1"
    ).fetchone()[0]
    assert boundary == len(history)


async def test_compact_path_sets_undo_floor_to_snapshot_length(
    session_and_conn: tuple[AgentSession, sqlite3.Connection],
) -> None:
    session, conn = session_and_conn
    history = _make_history(4)  # 8 messages
    ctx = cast(AgentContext, _compression_ctx(session, history, force=True))
    mixin = _ContextMixin()
    mixin._ctx = ctx
    mixin._out = MagicMock()
    await mixin._cmd_compact()
    assert ctx.conv.undo_floor == len(history)
    boundary = conn.execute(
        "SELECT undo_floor_message_id FROM sessions WHERE session_id = 1"
    ).fetchone()[0]
    assert boundary == len(history)


def _seed_rows(
    session: AgentSession, conn: sqlite3.Connection, history: list[LLMMessage]
) -> None:
    """Persist `history` as the session's rows with the undo floor at its end."""
    for m in history:
        session.save(m["role"], m["content"])  # type: ignore[arg-type]  — test messages always carry string content
    conn.execute(
        "UPDATE sessions SET undo_floor_message_id = ? WHERE session_id = 1",
        (len(history),),
    )
    conn.commit()


def _compact_mixin(ctx: object) -> tuple[_ContextMixin, MagicMock]:
    mixin = _ContextMixin()
    mixin._ctx = cast(AgentContext, ctx)
    out = MagicMock()
    mixin._out = out
    return mixin, out


def _compact_state(conn: sqlite3.Connection) -> tuple[int, int]:
    rows = conn.execute(
        "SELECT COUNT(*) FROM messages WHERE session_id = 1"
    ).fetchone()[0]
    floor = conn.execute(
        "SELECT undo_floor_message_id FROM sessions WHERE session_id = 1"
    ).fetchone()[0]
    return rows, floor


async def test_compact_failure_restores_rows_floor_and_memory(
    session_and_conn: tuple[AgentSession, sqlite3.Connection],
) -> None:
    session, conn = session_and_conn
    history = _make_history(4)
    _seed_rows(session, conn, history)
    ctx = cast(AgentContext, _compression_ctx(session, history, force=True))
    ctx.conv.undo_floor = len(history)
    before = _compact_state(conn)
    mixin, out = _compact_mixin(ctx)

    with patch.object(
        SessionMessageRepository,
        "replace_messages",
        side_effect=sqlite3.OperationalError("injected disk failure"),
    ):
        await mixin._cmd_compact()

    assert "Compression failed" in out.write_error.call_args.args[0]
    assert _compact_state(conn) == before
    assert [m["content"] for m in ctx.conv.history] == [m["content"] for m in history]
    assert ctx.conv.undo_floor == len(history)
    assert not session.is_degraded


async def test_compact_failed_compensation_degrades_the_session(
    session_and_conn: tuple[AgentSession, sqlite3.Connection],
) -> None:
    session, conn = session_and_conn
    history = _make_history(4)
    _seed_rows(session, conn, history)
    ctx = cast(AgentContext, _compression_ctx(session, history, force=True))
    mixin, out = _compact_mixin(ctx)

    with (
        patch.object(
            SessionMessageRepository,
            "replace_messages",
            side_effect=sqlite3.OperationalError("injected disk failure"),
        ),
        patch.object(
            SessionMessageRepository,
            "delete_messages_from",
            side_effect=sqlite3.OperationalError("injected compensation failure"),
        ),
    ):
        await mixin._cmd_compact()

    assert session.is_degraded
    out.write_error.assert_called_once()


async def test_compact_refuses_a_degraded_session(
    session_and_conn: tuple[AgentSession, sqlite3.Connection],
) -> None:
    session, conn = session_and_conn
    history = _make_history(4)
    _seed_rows(session, conn, history)
    ctx = cast(AgentContext, _compression_ctx(session, history, force=True))
    session.mark_degraded()
    before = _compact_state(conn)
    mixin, out = _compact_mixin(ctx)

    await mixin._cmd_compact()

    ctx.services_required.hist_mgr.force_compress.assert_not_awaited()
    assert "degraded" in out.write_error.call_args.args[0]
    assert _compact_state(conn) == before


async def test_compact_keeps_rows_appended_during_force_compress(
    session_and_conn: tuple[AgentSession, sqlite3.Connection],
) -> None:
    session, conn = session_and_conn
    history = _make_history(4)
    _seed_rows(session, conn, history)
    ctx = cast(AgentContext, _compression_ctx(session, history, force=True))
    late: LLMMessage = {"role": "user", "content": "appended during compress"}
    compressed: list[LLMMessage] = [{"role": "assistant", "content": "[SUMMARY]"}]
    result = SimpleNamespace(compressed_count=1, summary_added=True, is_fallback=False)

    async def _force(base: list[LLMMessage]) -> tuple[list[LLMMessage], object]:
        ctx.conv.history.append(late)
        return compressed, result

    ctx.services_required.hist_mgr.force_compress = _force
    mixin, _out = _compact_mixin(ctx)

    await mixin._cmd_compact()

    assert late in ctx.conv.history
    assert ctx.conv.history[0] is compressed[0]


# --- Mid-turn compression failure compensates (rows 06/07) ---


async def test_compression_failure_restores_pre_turn_state(
    session_and_conn: tuple[AgentSession, sqlite3.Connection],
) -> None:
    """A failure during the boundary-routed compression persist compensates:
    DB rows, ``undo_floor_message_id``, and conversation memory all return to
    their pre-turn values (SEQ-06, AC-006, REQ-004)."""
    session, conn = session_and_conn

    # Pre-turn turn: two rows (ids 1..2), undo floor at id 2.
    pre_history = _make_history(1)
    for m in pre_history:
        session.save(m["role"], m["content"])  # type: ignore[arg-type]  — test messages always carry string content
    conn.execute("UPDATE sessions SET undo_floor_message_id = 2 WHERE session_id = 1")
    conn.commit()

    # Materialize the real boundary at turn start (marker = 2, snapshot = pre-turn).
    conv = ConversationState()
    conv.history = list(pre_history)
    conv.undo_floor = 1
    conv.system_prompt_content = ""
    boundary = await session.turn_boundary(conv)

    # This turn's own rows (ids 3..4) persisted before compression ran.
    turn_history = _make_history(1)
    for m in turn_history:
        conn.execute(
            "INSERT INTO messages (session_id, role, content) VALUES (1, ?, ?)",
            (m["role"], m["content"]),
        )
    conn.commit()

    hist_mgr = SimpleNamespace(
        compress=AsyncMock(
            return_value=(
                list(turn_history),
                SimpleNamespace(
                    compressed_count=1, summary_added=True, is_fallback=False
                ),
            )
        )
    )
    ctx = cast(
        AgentContext,
        SimpleNamespace(
            conv=conv,
            session=session,
            turn=SimpleNamespace(persistence_boundary=boundary),
            services_required=SimpleNamespace(hist_mgr=hist_mgr),
        ),
    )
    mgr = ConversationStateManager(ctx, tasks=set(), on_discard=lambda t: None)

    with patch.object(
        SessionMessageRepository,
        "replace_messages",
        side_effect=sqlite3.OperationalError("injected disk failure"),
    ):
        with pytest.raises(ConversationPersistenceError):
            await mgr.handle_history_compression()

    # Rows restored to pre-turn (ids 1..2); this turn's rows were compensated.
    remaining = conn.execute(
        "SELECT COUNT(*) FROM messages WHERE session_id = 1"
    ).fetchone()[0]
    assert remaining == 2

    # undo_floor_message_id untouched by the failed atomic replace.
    floor = conn.execute(
        "SELECT undo_floor_message_id FROM sessions WHERE session_id = 1"
    ).fetchone()[0]
    assert floor == 2

    # Memory restored element-wise to the pre-turn snapshot.
    assert [m["content"] for m in conv.history] == [
        "User message 0",
        "Assistant reply 0",
    ]


async def test_compress_then_later_write_failure_restores_turn_start_rows(
    session_and_conn: tuple[AgentSession, sqlite3.Connection],
) -> None:
    """Compress-then-fail: a successful rewrite then a failing later write restores.

    The turn compresses (the boundary rewrite succeeds and captures a pre-image)
    and a later boundary write fails: compensation must restore the turn-start
    rows (ids 1..6 with original ``created_at``), the persisted ``/undo``
    boundary, and ``conv.history``/``conv.undo_floor`` — not wipe the session
    (REQ-001, REQ-002, REQ-003, REQ-005; AC-5, AC-6).
    """
    session, conn = session_and_conn

    turn_history = _make_history(3)  # 6 messages -> ids 1..6
    for m in turn_history:
        conn.execute(
            "INSERT INTO messages (session_id, role, content) VALUES (1, ?, ?)",
            (m["role"], m["content"]),
        )
    conn.execute("UPDATE sessions SET undo_floor_message_id = 6 WHERE session_id = 1")
    conn.commit()
    pre_turn_rows = conn.execute(
        "SELECT message_id, created_at FROM messages WHERE session_id = 1"
        " ORDER BY message_id"
    ).fetchall()

    conv = ConversationState()
    conv.history = list(turn_history)
    conv.undo_floor = 3
    conv.system_prompt_content = ""
    boundary = await session.turn_boundary(conv)  # marker = 6, snapshot = pre-turn

    await boundary.save("user", "this turn's question")  # id 7

    hist_mgr = SimpleNamespace(
        compress=AsyncMock(
            return_value=(
                list(conv.history),
                SimpleNamespace(
                    compressed_count=1, summary_added=True, is_fallback=False
                ),
            )
        )
    )
    ctx = cast(
        AgentContext,
        SimpleNamespace(
            conv=conv,
            session=session,
            turn=SimpleNamespace(persistence_boundary=boundary),
            services_required=SimpleNamespace(hist_mgr=hist_mgr),
        ),
    )
    mgr = ConversationStateManager(ctx, tasks=set(), on_discard=lambda t: None)
    # Real manager path: rewrite succeeds, the pre-image is captured, and
    # handle_history_compression sets conv.undo_floor to the snapshot length.
    await mgr.handle_history_compression()

    with patch.object(
        SessionMessageRepository,
        "save_phase_grouped",
        side_effect=sqlite3.OperationalError("injected later-write failure"),
    ):
        with pytest.raises(ConversationPersistenceError):
            await boundary.save_phase_grouped([("assistant", "partial", None, None)])

    # Turn-start rows are back with their original ids and created_at (AC-5, AC-6).
    rows = conn.execute(
        "SELECT message_id, created_at FROM messages WHERE session_id = 1"
        " ORDER BY message_id"
    ).fetchall()
    assert rows == pre_turn_rows

    # Persisted /undo boundary reset to its turn-start value.
    floor = conn.execute(
        "SELECT undo_floor_message_id FROM sessions WHERE session_id = 1"
    ).fetchone()[0]
    assert floor == 6

    # Memory and the in-memory /undo floor match their turn-start values (AC-3).
    assert conv.undo_floor == 3
    assert [m["content"] for m in conv.history] == [m["content"] for m in turn_history]


def _gate_ctx(
    session: AgentSession,
    history: list[LLMMessage],
    *,
    undo_floor: int,
    db_floor: int,
) -> object:
    conv = ConversationState()
    conv.history = list(history)
    conv.undo_floor = undo_floor
    conv.system_prompt_content = ""
    return SimpleNamespace(
        conv=conv,
        session=session,
        stats=SimpleNamespace(stat_turns=0),
        services_required=SimpleNamespace(),
    )


async def test_undo_blocked_when_last_user_at_boundary(
    session_and_conn: tuple[AgentSession, sqlite3.Connection],
) -> None:
    session, conn = session_and_conn
    history = _make_history(2)  # [q0,a0,q1,a1], ids 1..4
    for m in history:
        session.save(m["role"], m["content"])  # type: ignore[arg-type]  — test messages always carry string content
    # In-memory floor lets the search reach q1 (idx 2); DB floor at id 3 blocks it.
    ctx = cast(AgentContext, _gate_ctx(session, history, undo_floor=2, db_floor=3))
    conn.execute("UPDATE sessions SET undo_floor_message_id = 3 WHERE session_id = 1")
    result = await undo_last_turn(ctx)
    assert result.block_reason is not None
    assert result.n_removed == 0
    assert len(ctx.conv.history) == 4  # history untouched
    remaining = conn.execute(
        "SELECT COUNT(*) FROM messages WHERE session_id = 1"
    ).fetchone()[0]
    assert remaining == 4


async def test_undo_after_boundary_removes_turn_from_history_and_db(
    session_and_conn: tuple[AgentSession, sqlite3.Connection],
) -> None:
    session, conn = session_and_conn
    history = _make_history(2)  # [q0,a0,q1,a1], ids 1..4
    for m in history:
        session.save(m["role"], m["content"])  # type: ignore[arg-type]  — test messages always carry string content
    ctx = cast(AgentContext, _gate_ctx(session, history, undo_floor=2, db_floor=2))
    conn.execute("UPDATE sessions SET undo_floor_message_id = 2 WHERE session_id = 1")
    result = await undo_last_turn(ctx)
    assert result.block_reason is None
    assert result.n_removed == 2
    assert [m["content"] for m in ctx.conv.history] == [
        "User message 0",
        "Assistant reply 0",
    ]
    remaining = conn.execute(
        "SELECT COUNT(*) FROM messages WHERE session_id = 1"
    ).fetchone()[0]
    assert remaining == 2


# --- Interleaving: a concurrent append survives the compression swap (REQ-002, AC-2) ---


async def test_append_during_compression_survives_swap(
    session_and_conn: tuple[AgentSession, sqlite3.Connection],
) -> None:
    """A message appended while `compress` awaits survives the swap exactly once,
    after the compressed messages (AC-2). UNK-02 rule, stated as an assertion: the
    preserved tail sits below the new `undo_floor` (`undo_floor == len(history)`
    after the swap), so nothing in the compressed snapshot is undoable."""
    session, conn = session_and_conn
    history = _make_history(4)  # 8 messages
    ctx = cast(AgentContext, _compression_ctx(session, history, force=False))
    mgr = ConversationStateManager(ctx, tasks=set(), on_discard=lambda t: None)

    gate = asyncio.Event()
    release = asyncio.Event()
    compressed = _make_history(1)  # summary-shaped: 2 messages
    result = SimpleNamespace(compressed_count=1, summary_added=True, is_fallback=False)

    async def fake_compress(base: list[LLMMessage]) -> tuple[list[LLMMessage], object]:
        gate.set()
        await release.wait()
        return list(compressed), result

    ctx.services_required.hist_mgr.compress = fake_compress

    task = asyncio.create_task(mgr.handle_history_compression())
    await gate.wait()
    await ctx.conv.append_message(
        {"role": "user", "content": "late-during-compression"}
    )
    tail = ctx.conv.history[-1]
    release.set()
    await task

    live = ctx.conv.history
    assert sum(m is tail for m in live) == 1
    assert live[:2] == compressed
    assert live[2] is tail
    rows = conn.execute(
        "SELECT role, content FROM messages WHERE session_id = 1 ORDER BY message_id"
    ).fetchall()
    assert [(r[0], r[1]) for r in rows] == [(m["role"], m["content"]) for m in live]
    assert ctx.conv.undo_floor == len(live)


# --- Compress -> persist -> restore round trip (RESTORESUMMARY001 row 06) ---


def _make_http_with_summary(summary: str = "compressed conversation") -> AsyncMock:
    """httpx.AsyncClient stub whose post() resolves to a chat-completion body.

    ``_call_compress_llm`` parses ``orjson.loads(resp.content)`` after
    ``raise_for_status()``, so the stub only needs those two members.
    """
    response = MagicMock()
    response.content = orjson.dumps({"choices": [{"message": {"content": summary}}]})
    response.raise_for_status.return_value = None
    http = AsyncMock(spec=httpx.AsyncClient)
    http.post = AsyncMock(return_value=response)
    return http


async def test_compress_persist_restore_keeps_summary_drops_ephemeral(
    session_and_conn: tuple[AgentSession, sqlite3.Connection],
) -> None:
    """Round trip: compress -> replace_messages -> restore_session.

    Stored rows must hold no ephemeral row and exactly one canonical summary;
    the rebuilt history is [prompt, canonical summary, ...], a forged
    non-summary system row is not restored, and the /undo boundary lands on
    the same turn as the compression boundary.
    """
    session, conn = session_and_conn
    history = _make_history(4)
    history.insert(
        0, {"role": "system", "content": "mem block", "_memory_injected": True}
    )

    mgr = _make_manager(char_limit=1)
    mgr._http = _make_http_with_summary()
    compressed, result = await mgr.compress(history)
    assert result.summary_added is True
    assert result.is_fallback is False

    # Persist through the synchronous session write (scripts/agent/session.py).
    session.replace_messages(compressed)
    loaded = _msgs(session.fetch_messages(1))
    # AC-5: no ephemeral row may be stored.
    assert not any(m.get("_memory_injected") or "_ephemeral" in m for m in loaded)
    # AC-2: exactly one canonical summary row is stored.
    stored_summaries = [m for m in loaded if is_conversation_summary(m)]
    assert len(stored_summaries) == 1

    # AC-3: a forged "[summary]" row (no canonical prefix) is persisted, then
    # must not be restored.
    conn.execute(
        "INSERT INTO messages (session_id, role, content) VALUES (1, 'system', '[summary]')"
    )
    conn.commit()

    # /undo boundary: up to and including the first remaining user row.
    conn.execute(
        "UPDATE sessions SET undo_floor_message_id = "
        "(SELECT message_id FROM messages WHERE session_id = 1 AND role = 'user' "
        "ORDER BY message_id LIMIT 1)"
    )
    conn.commit()

    ctx = MagicMock()
    ctx.session.fetch_messages = session.fetch_messages
    ctx.session.count_messages_up_to = session.count_messages_up_to
    ctx.conv = ConversationState()
    ctx.conv.system_prompt_content = "Canonical prompt."
    state = await restore_session(ctx, session_id=1)

    rebuilt = state.history
    sys_idx = [i for i, m in enumerate(rebuilt) if m["role"] == "system"]
    assert sys_idx == [0, 1]
    assert rebuilt[0]["content"] == "Canonical prompt."
    assert is_conversation_summary(rebuilt[1])
    assert sum(1 for m in rebuilt if is_conversation_summary(m)) == 1
    assert not any(m["content"] == "[summary]" for m in rebuilt)
    assert not any(m["content"] == "mem block" for m in rebuilt)
    # prompt(0) + summary(1) protected, last snapshot user(2) blocked,
    # first post-compression assistant row(3) is the undoable index.
    assert state.undo_floor == 3
