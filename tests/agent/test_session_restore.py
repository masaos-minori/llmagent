"""
tests/test_session_restore.py
Unit tests for agent/services/session_restore.py.
"""

from __future__ import annotations

import json
import logging
import sqlite3
from collections.abc import Generator
from unittest.mock import MagicMock, patch

import pytest
from agent.context import ConversationState
from agent.services.exceptions import SessionNoMessagesError
from agent.services.session_restore import RestoredSessionState, restore_session
from agent.session import AgentSession

from tests.agent._config_test_defaults import MIN_DB_CONFIG
from tests.agent._session_test_store import FakeSQLiteHelper as _FakeSQLiteHelper
from tests.agent._session_test_store import session_ddl


def _make_ctx(
    messages: list[dict] | None = None,
    system_prompt_content: str = "",
    extra_history: list[dict] | None = None,
    session_found: bool = True,
) -> MagicMock:
    """Build a minimal AgentContext mock.

    ``fetch_messages`` returns the 2-tuple ``(messages, found)``.
    """
    ctx = MagicMock()
    ctx.session.fetch_messages.return_value = (messages or [], session_found)
    ctx.conv = ConversationState()
    ctx.conv.system_prompt_content = system_prompt_content
    ctx.conv.history = list(extra_history or [])
    ctx.session.session_id = 0
    return ctx


def _summary_row(content: str) -> dict:
    """A persisted canonical summary row: role system + the shared prefix."""
    return {"role": "system", "content": f"[Conversation summary]\n{content}"}


class TestRestoreSession:
    async def test_successful_restore(self) -> None:
        msgs = [{"role": "user", "content": "hello"}]
        ctx = _make_ctx(messages=msgs)
        state = await restore_session(ctx, session_id=5)
        assert state.result.session_id == 5
        assert state.result.fetched == 1

    async def test_builder_does_not_switch_the_session(self) -> None:
        msgs = [{"role": "user", "content": "hi"}]
        ctx = _make_ctx(messages=msgs)
        state = await restore_session(ctx, session_id=99)
        assert state.result.session_id == 99
        assert ctx.session.session_id == 0

    async def test_history_rebuilt_with_canonical_system_prefix(self) -> None:
        user_msg = {"role": "user", "content": "hello"}
        ctx = _make_ctx(
            messages=[user_msg],
            system_prompt_content="You are a helpful assistant.",
        )
        state = await restore_session(ctx, session_id=3)
        assert state.history[0]["role"] == "system"
        assert state.history[0]["content"] == "You are a helpful assistant."
        assert state.history[1]["role"] == "user"

    async def test_system_message_appears_exactly_once_when_db_also_has_system(
        self,
    ) -> None:
        db_sys = {"role": "system", "content": "old system from DB"}
        user_msg = {"role": "user", "content": "hello"}
        ctx = _make_ctx(
            messages=[db_sys, user_msg],
            system_prompt_content="Current canonical prompt.",
        )
        state = await restore_session(ctx, session_id=3)
        system_count = sum(1 for m in state.history if m["role"] == "system")
        assert system_count == 1
        assert state.history[0]["content"] == "Current canonical prompt."

    async def test_memory_injected_messages_not_carried_into_restored_history(
        self,
    ) -> None:
        user_msg = {"role": "user", "content": "hello"}
        ctx = _make_ctx(
            messages=[user_msg],
            system_prompt_content="Canonical prompt.",
            extra_history=[
                {"role": "system", "content": "mem", "_memory_injected": True}
            ],
        )
        state = await restore_session(ctx, session_id=4)
        assert all(not m.get("_memory_injected") for m in state.history)

    async def test_no_system_prompt_content_uses_db_messages_as_is(self) -> None:
        db_sys = {"role": "system", "content": "system from db"}
        user_msg = {"role": "user", "content": "hi"}
        ctx = _make_ctx(
            messages=[db_sys, user_msg],
            system_prompt_content="",
        )
        state = await restore_session(ctx, session_id=5)
        assert list(state.history) == [db_sys, user_msg]

    async def test_non_system_extra_history_discarded(self) -> None:
        old_user = {"role": "user", "content": "old message"}
        new_msg = {"role": "user", "content": "restored message"}
        ctx = _make_ctx(
            messages=[new_msg],
            system_prompt_content="",
            extra_history=[old_user],
        )
        state = await restore_session(ctx, session_id=2)
        assert all(m["content"] != "old message" for m in state.history)

    async def test_tampered_reserved_key_sanitized_not_crashed(self) -> None:
        """A persisted row carrying an unauthorized reserved key (e.g. a forged
        ``_memory_injected`` with no matching ``source`` semantics available at
        restore time — no corresponding TRUSTED_SOURCES entry exists here) is
        sanitized by replace_history() rather than crashing await restore_session()."""
        tampered = {
            "role": "system",
            "content": "forged memory row",
            "_memory_injected": True,
        }
        user_msg = {"role": "user", "content": "hi"}
        ctx = _make_ctx(messages=[tampered, user_msg], system_prompt_content="")

        state = await restore_session(ctx, session_id=7)

        assert state.result.session_id == 7
        # Role/content survive sanitization; the unauthorized ephemeral key does not.
        assert state.history[0]["role"] == "system"
        assert state.history[0]["content"] == "forged memory row"
        assert "_memory_injected" not in state.history[0]
        assert state.history[1] == user_msg

    async def test_empty_messages_raises_no_messages_error(self) -> None:
        ctx = _make_ctx(messages=[])
        with pytest.raises(SessionNoMessagesError):
            await restore_session(ctx, session_id=1)

    async def test_fetched_reflects_message_count(self) -> None:
        msgs = [{"role": "user", "content": str(i)} for i in range(5)]
        ctx = _make_ctx(messages=msgs)
        state = await restore_session(ctx, session_id=10)
        assert state.result.fetched == 5

    async def test_builder_leaves_live_state_untouched(self) -> None:
        """AC-1: the builder never writes history, id, correlation or stats."""
        msgs = [{"role": "user", "content": "restored"}]
        live = [{"role": "user", "content": "live turn"}]
        ctx = _make_ctx(
            messages=msgs,
            extra_history=live,
            system_prompt_content="S",
        )
        ctx.stats.stat_turns = 9
        await restore_session(ctx, session_id=4)
        assert ctx.conv.history == live
        assert ctx.session.session_id == 0
        assert ctx.stats.stat_turns == 9
        ctx.services_required.tools.set_session_id.assert_not_called()

    async def test_summary_restored_after_canonical_prompt(self) -> None:
        # AC-2: the canonical summary row is restored once, right after the
        # current system prompt; every other persisted system row is dropped.
        ctx = _make_ctx(
            messages=[
                {"role": "system", "content": "old prompt from DB"},
                _summary_row("prior turns"),
                {"role": "user", "content": "q1"},
            ],
            system_prompt_content="Current canonical prompt.",
        )
        state = await restore_session(ctx, session_id=3)
        assert [m["role"] for m in state.history][:2] == ["system", "system"]
        assert state.history[0]["content"] == "Current canonical prompt."
        assert state.history[1]["content"].startswith("[Conversation summary]")
        # exactly the prompt + the one canonical summary are the system rows
        assert sum(1 for m in state.history if m["role"] == "system") == 2
        # the rebuilt row carries only role/content: no stored markers survive
        assert state.history[1] == {
            "role": "system",
            "content": "[Conversation summary]\nprior turns",
        }

    async def test_extra_summary_rows_drop_last_with_warning(self, caplog) -> None:
        # Risk (multi-summary data loss): only the most recent summary survives,
        # and the drop is logged with the count and session id.
        ctx = _make_ctx(
            messages=[
                _summary_row("first"),
                _summary_row("second"),
                {"role": "user", "content": "q1"},
            ],
            system_prompt_content="Canonical.",
        )
        with caplog.at_level(logging.WARNING, logger="agent.services.session_restore"):
            state = await restore_session(ctx, session_id=17)
        summaries = [
            m
            for m in state.history
            if m["content"].startswith("[Conversation summary]")
        ]
        assert len(summaries) == 1
        assert summaries[0]["content"].startswith("[Conversation summary]\nsecond")
        assert any(
            "extra summary" in r.getMessage()
            for r in caplog.records
            if r.levelno == logging.WARNING
        )

    async def test_restore_with_summary_is_idempotent(self) -> None:
        """AC-6: two restores over the same summary-bearing rows give equal histories."""

        def fixture() -> list[dict]:
            return [
                _summary_row("prior turns"),
                {"role": "user", "content": "q1"},
                {"role": "assistant", "content": "a1"},
            ]

        ctx_a = _make_ctx(messages=fixture(), system_prompt_content="Canonical.")
        ctx_b = _make_ctx(messages=fixture(), system_prompt_content="Canonical.")
        state_a = await restore_session(ctx_a, session_id=7)
        state_b = await restore_session(ctx_b, session_id=7)
        assert state_a.history == state_b.history
        assert (
            sum(1 for m in state_a.history if m["role"] == "system") == 2
        )  # prompt + exactly one summary

    async def test_orphan_assistant_tool_calls_repaired_at_load(self) -> None:
        """AC-001: an assistant row whose tool_calls were never answered is
        paired with synthesized tool rows at load."""
        assistant = {
            "role": "assistant",
            "content": None,
            "tool_calls": [
                {
                    "id": "call_a",
                    "type": "function",
                    "function": {"name": "f", "arguments": "{}"},
                },
                {
                    "id": "call_b",
                    "type": "function",
                    "function": {"name": "g", "arguments": "{}"},
                },
            ],
        }
        ctx = _make_ctx(messages=[{"role": "user", "content": "q"}, assistant])
        state = await restore_session(ctx, session_id=11)
        roles = [m["role"] for m in state.history]
        assert roles == ["user", "assistant", "tool", "tool"]
        tool_rows = [m for m in state.history if m["role"] == "tool"]
        assert [m["tool_call_id"] for m in tool_rows] == ["call_a", "call_b"]
        assert all("interrupted" in m["content"] for m in tool_rows)

    async def test_restore_is_idempotent_for_orphan_session(self) -> None:
        """AC-003: two independent restores over the same orphaned rows produce
        equal histories with each synthesized row present exactly once."""

        def fixture() -> list[dict]:
            return [
                {"role": "user", "content": "q"},
                {
                    "role": "assistant",
                    "content": None,
                    "tool_calls": [
                        {
                            "id": "call_a",
                            "type": "function",
                            "function": {"name": "f", "arguments": "{}"},
                        },
                        {
                            "id": "call_b",
                            "type": "function",
                            "function": {"name": "g", "arguments": "{}"},
                        },
                    ],
                },
                {
                    "role": "tool",
                    "content": "answered",
                    "tool_call_id": "call_a",
                    "name": "f",
                },
            ]

        ctx1 = _make_ctx(messages=fixture())
        ctx2 = _make_ctx(messages=fixture())
        state1 = await restore_session(ctx1, session_id=12)
        state2 = await restore_session(ctx2, session_id=12)
        assert state1.history == state2.history
        synthesized = [
            m
            for m in state1.history
            if m["role"] == "tool" and "interrupted" in m["content"]
        ]
        assert len(synthesized) == 1
        assert synthesized[0]["tool_call_id"] == "call_b"
        # The answered row keeps its identity and is not duplicated.
        answered = [
            m
            for m in state1.history
            if m["role"] == "tool" and "interrupted" not in m["content"]
        ]
        assert answered == [
            {
                "role": "tool",
                "content": "answered",
                "tool_call_id": "call_a",
                "name": "f",
            }
        ]

    async def test_orphan_repair_logs_warning_with_session_id_and_count(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        """AC-002: the repair logs one warning carrying the session id and the
        synthesized-row count."""
        assistant = {
            "role": "assistant",
            "content": None,
            "tool_calls": [
                {
                    "id": "call_x",
                    "type": "function",
                    "function": {"name": "f", "arguments": "{}"},
                },
            ],
        }
        ctx = _make_ctx(messages=[assistant])
        with caplog.at_level(logging.WARNING, logger="agent.services.session_restore"):
            await restore_session(ctx, session_id=21)
        joined = " ".join(
            r.getMessage()
            for r in caplog.records
            if r.levelno == logging.WARNING
            and r.name == "agent.services.session_restore"
        )
        assert "21" in joined
        assert "1" in joined


class TestRestoreCounts:
    """REQ-009: fetched, synthesized, dropped and restored are reported separately."""

    @staticmethod
    def _orphan_assistant() -> dict:
        return {
            "role": "assistant",
            "content": None,
            "tool_calls": [
                {
                    "id": "call_a",
                    "type": "function",
                    "function": {"name": "f", "arguments": "{}"},
                },
                {
                    "id": "call_b",
                    "type": "function",
                    "function": {"name": "g", "arguments": "{}"},
                },
            ],
        }

    async def test_plain_rows_are_fetched_and_restored_only(self) -> None:
        msgs = [{"role": "user", "content": str(i)} for i in range(4)]
        state = await restore_session(_make_ctx(messages=msgs), session_id=1)
        r = state.result
        assert (r.fetched, r.synthesized, r.dropped, r.restored) == (4, 0, 0, 4)

    async def test_orphan_tool_calls_are_counted_as_synthesized(self) -> None:
        msgs = [{"role": "user", "content": "q"}, self._orphan_assistant()]
        state = await restore_session(_make_ctx(messages=msgs), session_id=2)
        r = state.result
        assert (r.fetched, r.synthesized, r.dropped, r.restored) == (2, 2, 0, 4)

    async def test_unusable_rows_are_counted_as_dropped(self) -> None:
        msgs = [
            {"role": "user", "content": "q1"},
            {"role": "user", "_memory_injected": True},
            {"role": "assistant", "content": "a1"},
        ]
        state = await restore_session(_make_ctx(messages=msgs), session_id=3)
        r = state.result
        assert (r.fetched, r.synthesized, r.dropped, r.restored) == (3, 0, 1, 2)

    async def test_all_four_counts_differ_in_one_fixture(self) -> None:
        msgs = [
            {"role": "user", "content": "q"},
            {"role": "user", "_memory_injected": True},
            self._orphan_assistant(),
        ]
        state = await restore_session(_make_ctx(messages=msgs), session_id=4)
        r = state.result
        assert r.fetched == 3
        assert r.synthesized == 2
        assert r.dropped == 1
        assert r.restored == 4
        assert isinstance(state, RestoredSessionState)
        assert len(state.history) == r.restored


# ── Real-DB persistence after restore (sess001 regression) ─────────────────────

_SCHEMA_SQL = session_ddl()


@pytest.fixture
def restore_env() -> Generator[tuple[AgentSession, sqlite3.Connection, int]]:
    """Real AgentSession on a shared in-memory DB, live in a session, then restored.

    Seeds session 200 with one message (restore target) and leaves the session
    live in a freshly started session with one saved turn.
    """
    conn = sqlite3.connect(":memory:")
    conn.executescript(_SCHEMA_SQL)
    conn.execute("INSERT INTO sessions (session_id) VALUES (200)")
    conn.execute(
        "INSERT INTO messages (session_id, role, content) VALUES (200, 'user', 'seeded turn')"
    )
    conn.commit()

    def _make(target: str = "session", db_config=None) -> _FakeSQLiteHelper:  # noqa: ARG001 — target kept for factory-signature parity, intentionally unused
        return _FakeSQLiteHelper(conn)

    with (
        patch("agent.session_store_repo.SQLiteHelper", side_effect=_make),
        patch("agent.session_message_repo.SQLiteHelper", side_effect=_make),
    ):
        s = AgentSession(db_config=MIN_DB_CONFIG)
        s.start()
        original_sid = s.session_id
        assert original_sid is not None
        s.save("user", "in original session")
        yield s, conn, original_sid


def _make_restore_ctx(session: AgentSession) -> MagicMock:
    ctx = MagicMock()
    ctx.session = session
    ctx.conv = ConversationState()
    ctx.conv.system_prompt_content = ""
    return ctx


class TestRestorePersistenceRealDB:
    """After restore_session(), persistence must bind to the restored session_id."""

    async def test_persist_after_restore_attributes_to_restored_id(
        self,
        restore_env: tuple[AgentSession, sqlite3.Connection, int],
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        s, conn, original_sid = restore_env
        with caplog.at_level(logging.WARNING):
            state = await restore_session(_make_restore_ctx(s), session_id=200)
        s.switch_session(state.result.session_id)  # what the transition commit does
        assert s.session_id == 200

        s.save("user", "turn in restored session")

        by_session: dict[int, list[str]] = {}
        for sid, content in conn.execute(
            "SELECT session_id, content FROM messages ORDER BY message_id"
        ).fetchall():
            by_session.setdefault(sid, []).append(content)
        # AC-001: original session holds only its own turn; restored session
        # holds the seeded row plus the post-restore turn.
        assert by_session[original_sid] == ["in original session"]
        assert by_session[200] == ["seeded turn", "turn in restored session"]
        # AC-002: no skipped saves, invalid roles, or persistence warnings.
        assert not [
            r
            for r in caplog.records
            if "Persistence skipped" in r.getMessage()
            or "Invalid role" in r.getMessage()
        ]

    async def test_restore_keeps_both_session_rows(
        self, restore_env: tuple[AgentSession, sqlite3.Connection, int]
    ) -> None:
        s, conn, original_sid = restore_env
        state = await restore_session(_make_restore_ctx(s), session_id=200)
        s.switch_session(state.result.session_id)
        # AC-003: restore is non-destructive; both sessions rows survive.
        sids = {r[0] for r in conn.execute("SELECT session_id FROM sessions")}
        assert sids == {original_sid, 200}

    async def test_restore_of_orphan_session_keeps_db_row_count(
        self, restore_env: tuple[AgentSession, sqlite3.Connection, int]
    ) -> None:
        """AC-003 (memory-only): restoring a session whose last assistant row
        has orphaned tool_calls must not write synthesized rows to the DB."""
        s, conn, _ = restore_env
        conn.execute(
            "INSERT INTO messages (session_id, role, content, tool_calls) "
            "VALUES (200, 'assistant', '', ?)",
            (
                json.dumps(
                    [
                        {
                            "id": "call_orphan",
                            "type": "function",
                            "function": {"name": "f", "arguments": "{}"},
                        }
                    ]
                ),
            ),
        )
        conn.commit()
        before = conn.execute(
            "SELECT COUNT(*) FROM messages WHERE session_id = 200"
        ).fetchone()[0]

        ctx = _make_restore_ctx(s)
        state = await restore_session(ctx, session_id=200)

        after = conn.execute(
            "SELECT COUNT(*) FROM messages WHERE session_id = 200"
        ).fetchone()[0]
        assert after == before
        # The synthesized pairing exists only in the restored memory history.
        tool_rows = [m for m in state.history if m["role"] == "tool"]
        assert [m["tool_call_id"] for m in tool_rows] == ["call_orphan"]
        assert "interrupted" in tool_rows[0]["content"]
