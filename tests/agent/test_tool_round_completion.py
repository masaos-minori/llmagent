"""tests/agent/test_tool_round_completion.py

Batch-ordering pure-function tests plus round-completion persistence tests.

The persistence cases build a real ``AgentSession`` bound to an in-memory SQLite
DB (via a ``_FakeSQLiteHelper`` stand-in for ``SQLiteHelper``) and assert that
``complete_round`` routes its tool-result insert through the turn boundary's
``save_phase_grouped`` variant, and that a single injected failure leaves the
turn clean (all-or-none, AC-005).

Mutation note (T-6): restoring ``tc["id"]`` in ``complete_round()`` (or wrapping the merge
in ``try/except KeyError``) makes the id-less cases below fail, so strict indexing cannot
come back silently.
"""

from __future__ import annotations

import sqlite3
from typing import Any, cast
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from agent.context import ConversationState
from agent.session import AgentSession
from agent.session_message_repo import SessionMessageRepository
from agent.tool_enums import ToolCallStopReason
from agent.tool_loop_guard import ToolLoopGuard
from agent.tool_models import ToolExecutionResult
from agent.tool_round_completion import (
    RoundState,
    _merge_in_declared_order,
    complete_round,
)
from agent.tool_runner import execute_all_tool_calls
from agent.turn_persistence import ConversationPersistenceError
from shared.types import LLMMessage

from tests.agent._config_test_defaults import MIN_DB_CONFIG
from tests.agent._session_test_store import FakeSQLiteHelper as _FakeSQLiteHelper
from tests.agent._session_test_store import session_ddl


def _row(call_id: str, tag: str = "") -> ToolExecutionResult:
    return ToolExecutionResult(
        tc_id=call_id,
        name="tool",
        args={},
        full_text=tag or call_id,
        is_error=False,
        llm_text="",
    )


class TestMergeInDeclaredOrder:
    def test_entry_without_id_key_takes_the_empty_id_result(self) -> None:
        failure = _row("", "failure")

        merged = _merge_in_declared_order([{"function": {"name": "t"}}], [failure])

        assert merged == [failure]

    def test_id_less_entries_keep_distinct_batch_positions(self) -> None:
        tool_calls = [{}, {"id": "call_b"}, {"id": ""}]
        first, second = _row("", "first"), _row("", "second")
        b = _row("call_b")

        merged = _merge_in_declared_order(tool_calls, [b, first, second])

        assert merged == [first, b, second]

    def test_repeated_real_id_has_one_result_row(self) -> None:
        # Upstream collapses a repeated real id to one collected row (D-3), so only one
        # "x" result can exist for the three declared entries.
        x, y = _row("x"), _row("y")

        merged = _merge_in_declared_order(
            [{"id": "x"}, {"id": "y"}, {"id": "x"}], [x, y]
        )

        assert merged == [x, y]

    def test_unmatched_results_are_appended_last_and_kept(self) -> None:
        zz, a = _row("zz"), _row("a")

        merged = _merge_in_declared_order([{"id": "a"}], [zz, a])

        assert merged == [a, zz]

    def test_valid_unique_id_batches_follow_declared_order(self) -> None:
        a, b, c = _row("a"), _row("b"), _row("c")
        declared = [{"id": "a"}, {"id": "b"}, {"id": "c"}]

        assert _merge_in_declared_order(declared, [a, b, c]) == [a, b, c]
        assert _merge_in_declared_order(declared, [c, a, b]) == [a, b, c]


class TestCompleteRoundPersistence:
    """complete_round routes the round's tool-result persist through the turn
    boundary's grouped variant instead of a standalone session write (SEQ-08)."""

    @staticmethod
    def _make_ctx() -> MagicMock:
        ctx = MagicMock()
        # Memory advance stays a real append; the DB persist now flows through
        # the turn boundary's begin_immediate transaction (SEQ-08).
        ctx.conv.extend_messages = AsyncMock(return_value=None)
        return ctx

    @staticmethod
    def _state() -> RoundState:
        # One executed call with a real result; declared order is preserved.
        return RoundState(
            declared_ids=["c1"],
            collected={
                "c1": ToolExecutionResult(
                    tc_id="c1",
                    name="t",
                    args=cast("dict[str, Any]", "{}"),
                    full_text="r",
                    is_error=False,
                    llm_text="r",
                )
            },
        )

    async def test_persists_tool_results_through_boundary(self) -> None:
        ctx = self._make_ctx()
        boundary = AsyncMock()

        await complete_round(
            ctx,
            self._state(),
            [{"id": "c1"}],
            0,
            None,
            ToolCallStopReason.GUARD_STOP,
            AsyncMock(return_value=[("tool", "r", None, "c1")]),
            boundary=boundary,
        )

        # Memory append is preserved; the DB persist goes through the boundary.
        ctx.conv.extend_messages.assert_awaited_once()
        boundary.save_phase_grouped.assert_awaited_once_with(
            [("tool", "r", None, "c1")]
        )

    async def test_no_standalone_session_write(self) -> None:
        ctx = self._make_ctx()
        boundary = AsyncMock()

        await complete_round(
            ctx,
            self._state(),
            [{"id": "c1"}],
            0,
            None,
            ToolCallStopReason.GUARD_STOP,
            AsyncMock(return_value=[("tool", "r", None, "c1")]),
            boundary=boundary,
        )

        # AC-001: no direct session writes remain in the round path.
        boundary.save_phase_grouped.assert_awaited_once_with(
            [("tool", "r", None, "c1")]
        )
        ctx.session.save_phase_grouped.assert_not_called()
        ctx.session.save.assert_not_called()


class TestCompletionFailureWhileRoundRaises:
    """A persistence error from completion replaces the round's own exception."""

    async def test_persistence_error_propagates_with_round_error_as_context(
        self,
    ) -> None:
        round_error = RuntimeError("approval gate failed")
        with (
            patch("agent.tool_runner.prepare_tool_calls", return_value=([], [])),
            patch(
                "agent.tool_runner._run_approval_gate",
                AsyncMock(side_effect=round_error),
            ),
            patch(
                "agent.tool_runner.complete_round",
                AsyncMock(side_effect=ConversationPersistenceError("write failed")),
            ),
        ):
            with pytest.raises(ConversationPersistenceError) as raised:
                await execute_all_tool_calls(
                    MagicMock(),
                    [{"id": "c1"}],
                    0,
                    guard=MagicMock(),
                    boundary=AsyncMock(),
                )

        assert raised.value.__context__ is round_error


class TestCompleteRoundDispatchPartition:
    """A cancelled (``ROUND_NOT_COMPLETED``) round answers an in-flight declared
    id (present in ``dispatched_ids``) with the outcome-unknown text and a
    never-dispatched id with the not-executed text (REQ-002; AC-001..AC-003)."""

    _NOT_EXECUTED = "Tool call not executed: the tool round did not complete."

    @staticmethod
    def _make_ctx() -> MagicMock:
        ctx = MagicMock()
        ctx.conv.extend_messages = AsyncMock(return_value=None)
        return ctx

    async def test_inflight_and_never_dispatched_get_their_own_texts(self) -> None:
        ctx = self._make_ctx()
        boundary = AsyncMock()
        state = RoundState(
            declared_ids=["a", "b", "c"],
            collected={
                "a": ToolExecutionResult(
                    tc_id="a",
                    name="t",
                    args=cast("dict[str, Any]", "{}"),
                    full_text="real",
                    is_error=False,
                    llm_text="llm",
                )
            },
            dispatched_ids={"b"},
        )

        await complete_round(
            ctx,
            state,
            [{"id": "a"}, {"id": "b"}, {"id": "c"}],
            0,
            None,
            ToolCallStopReason.ROUND_NOT_COMPLETED,
            AsyncMock(return_value=[("tool", "llm", None, "a")]),
            boundary=boundary,
        )

        synthesized = ctx.conv.extend_messages.await_args.args[0]
        assert [m["tool_call_id"] for m in synthesized] == ["b", "c"]
        assert "outcome unknown" in synthesized[0]["content"]
        assert "verify before repeating" in synthesized[0]["content"]
        assert synthesized[1]["content"] == self._NOT_EXECUTED

        rows = boundary.save_phase_grouped.await_args.args[0]
        assert [r[3] for r in rows] == ["a", "b", "c"]  # AC-003, declared order
        assert rows[0][1] == "llm"  # a keeps its real result (AC-004)
        assert "outcome unknown" in rows[1][1]
        assert rows[2][1] == self._NOT_EXECUTED

    async def test_guard_stop_path_unchanged(self) -> None:
        ctx = self._make_ctx()
        boundary = AsyncMock()
        state = RoundState(
            declared_ids=["a", "b", "c"],
            collected={
                "a": ToolExecutionResult(
                    tc_id="a",
                    name="t",
                    args=cast("dict[str, Any]", "{}"),
                    full_text="real",
                    is_error=False,
                    llm_text="llm",
                )
            },
            dispatched_ids={"b"},
        )

        await complete_round(
            ctx,
            state,
            [{"id": "a"}, {"id": "b"}, {"id": "c"}],
            0,
            None,
            ToolCallStopReason.GUARD_STOP,
            AsyncMock(return_value=[("tool", "llm", None, "a")]),
            boundary=boundary,
        )

        synthesized = ctx.conv.extend_messages.await_args.args[0]
        assert [m["tool_call_id"] for m in synthesized] == ["b", "c"]
        for msg in synthesized:  # REQ-003; AC-004
            assert msg["content"] == (
                "Tool call not executed: the round was stopped by a loop guard."
            )

    async def test_prep_failure_and_denied_ids_are_not_resynthesized(self) -> None:
        ctx = self._make_ctx()
        boundary = AsyncMock()
        state = RoundState(
            declared_ids=["a", "b", "c"],
            collected={
                "a": ToolExecutionResult(
                    tc_id="a",
                    name="t",
                    args=cast("dict[str, Any]", "{}"),
                    full_text="real",
                    is_error=False,
                    llm_text="llm",
                )
            },
            prep_failures=[
                ToolExecutionResult(
                    tc_id="b",
                    name="t",
                    args={},
                    full_text="rejected",
                    is_error=True,
                    llm_text="",
                )
            ],
            denied_ids=["c"],
            dispatched_ids={"b", "c"},
        )

        await complete_round(
            ctx,
            state,
            [{"id": "a"}, {"id": "b"}, {"id": "c"}],
            0,
            None,
            ToolCallStopReason.ROUND_NOT_COMPLETED,
            AsyncMock(return_value=[("tool", "llm", None, "a")]),
            boundary=boundary,
        )

        appended = ctx.conv.extend_messages.await_args.args[0]
        assert [m["tool_call_id"] for m in appended] == ["c"]  # denied only
        assert appended[0]["content"] == "Tool execution denied by user."
        # b and c are answered (prep row, denied row): neither is resynthesized,
        # even though both are in dispatched_ids.
        assert "b" not in [m["tool_call_id"] for m in appended]

    async def test_duplicate_declared_id_synthesizes_one_row(self) -> None:
        ctx = self._make_ctx()
        boundary = AsyncMock()
        state = RoundState(declared_ids=["x", "x"])

        await complete_round(
            ctx,
            state,
            [{"id": "x"}, {"id": "x"}],
            0,
            None,
            ToolCallStopReason.ROUND_NOT_COMPLETED,
            AsyncMock(return_value=[]),
            boundary=boundary,
        )

        synthesized = ctx.conv.extend_messages.await_args.args[0]
        assert [m["tool_call_id"] for m in synthesized] == ["x"]  # seen-set behavior


# ── Round atomicity (AC-005) ────────────────────────────────────────────────

_SCHEMA_SQL = session_ddl()


class TestCompleteRoundRoundAtomicity:
    """A persistence failure in a later round rolls back every earlier round's
    committed rows through the turn boundary, leaving the turn clean (AC-005)."""

    @staticmethod
    def _guarded_ctx() -> MagicMock:
        ctx = MagicMock()
        ctx.conv.extend_messages = AsyncMock(return_value=None)
        return ctx

    @pytest.mark.asyncio
    async def test_later_failure_leaves_no_partial_rows(self) -> None:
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
            session = AgentSession(db_config=MIN_DB_CONFIG)
            session.session_id = 1
            session._message_repo = SessionMessageRepository(db_config=MIN_DB_CONFIG)

            # Pre-turn user row (id 1); the boundary marker is captured after it.
            user_msg: LLMMessage = {"role": "user", "content": "q"}
            session.save(user_msg["role"], user_msg["content"])
            conv = ConversationState()
            conv.history = [user_msg]
            boundary = await session.turn_boundary(conv)

            ctx = self._guarded_ctx()

            real_spg = session._message_repo.save_phase_grouped  # bound method
            calls = {"n": 0}

            def _counting_spg(session_id, messages) -> Any:
                # Round 1 (call 1) persists; round 2 (call 2) fails and the
                # boundary compensates every row after the turn-start marker.
                calls["n"] += 1
                if calls["n"] >= 2:
                    raise sqlite3.OperationalError("injected disk failure")
                return real_spg(session_id, messages)

            # Both rounds run under the injected-failure wrapper: round 1 commits
            # its tool row (id 2); round 2 fails inside save_phase_grouped and the
            # boundary compensates every row after the turn-start marker.
            with patch.object(
                SessionMessageRepository,
                "save_phase_grouped",
                side_effect=_counting_spg,
            ):
                await complete_round(
                    ctx,
                    RoundState(
                        declared_ids=["c1"],
                        collected={
                            "c1": ToolExecutionResult(
                                tc_id="c1",
                                name="t",
                                args=cast("dict[str, Any]", "{}"),
                                full_text="r",
                                is_error=False,
                                llm_text="r",
                            )
                        },
                    ),
                    [{"id": "c1"}],
                    0,
                    None,
                    ToolCallStopReason.GUARD_STOP,
                    AsyncMock(return_value=[("tool", "r1", None, "c1")]),
                    boundary=boundary,
                )

                with pytest.raises(ConversationPersistenceError):
                    await complete_round(
                        ctx,
                        RoundState(
                            declared_ids=["c2"],
                            collected={
                                "c2": ToolExecutionResult(
                                    tc_id="c2",
                                    name="t",
                                    args=cast("dict[str, Any]", "{}"),
                                    full_text="r",
                                    is_error=False,
                                    llm_text="r",
                                )
                            },
                        ),
                        [{"id": "c2"}],
                        1,
                        None,
                        ToolCallStopReason.GUARD_STOP,
                        AsyncMock(return_value=[("tool", "r2", None, "c2")]),
                        boundary=boundary,
                    )

            # Round 2's failure compensated round 1's committed row; only the
            # pre-turn user row remains. No partial round rows survive (AC-005).
            rows = conn.execute(
                "SELECT role FROM messages WHERE session_id = 1 ORDER BY message_id"
            ).fetchall()
            assert [r[0] for r in rows] == ["user"]

    @pytest.mark.asyncio
    async def test_inflight_round_exception_propagates_persistence_error(
        self,
    ) -> None:
        # AC-5: when round completion raises a persistence error while a round
        # exception is in flight, execute_all_tool_calls propagates the
        # persistence error and carries the in-flight exception as
        # __context__ instead of dropping it (Decision D-3).
        conn = sqlite3.connect(":memory:", check_same_thread=False)
        conn.executescript(_SCHEMA_SQL)
        conn.execute("INSERT INTO sessions (session_id) VALUES (1)")
        conn.commit()
        fake = _FakeSQLiteHelper(conn)
        with (
            patch("agent.session_store_repo.SQLiteHelper", return_value=fake),
            patch("agent.session_message_repo.SQLiteHelper", return_value=fake),
        ):
            session = AgentSession(db_config=MIN_DB_CONFIG)
            session.session_id = 1
            session._message_repo = SessionMessageRepository(db_config=MIN_DB_CONFIG)

            user_msg: LLMMessage = {"role": "user", "content": "q"}
            session.save(user_msg["role"], user_msg["content"])
            conv = ConversationState()
            conv.history = [user_msg]
            boundary = await session.turn_boundary(conv)

            ctx = self._guarded_ctx()

            def _failing_spg(session_id, messages) -> None:
                # The boundary wraps only sqlite3.Error, so a persistence error
                # raised by the write propagates unwrapped (AC-5 chaining).
                raise ConversationPersistenceError("injected persistence failure")

            round_exc = KeyboardInterrupt("injected round failure")
            with (
                patch.object(
                    SessionMessageRepository,
                    "save_phase_grouped",
                    side_effect=_failing_spg,
                ),
                patch(
                    "agent.tool_runner.prepare_tool_calls",
                    return_value=([{"id": "c1"}], {}),
                ),
                patch(
                    "agent.tool_runner._run_approval_gate",
                    new=AsyncMock(return_value=([{"id": "c1"}], set())),
                ),
                patch("agent.tool_runner._execute_with_dag", side_effect=round_exc),
            ):
                with pytest.raises(ConversationPersistenceError) as excinfo:
                    await execute_all_tool_calls(
                        ctx,
                        [{"id": "c1", "function": {"name": "t", "arguments": "{}"}}],
                        0,
                        None,
                        guard=ToolLoopGuard(ctx),
                        boundary=boundary,
                    )

        # The persistence error wins over the in-flight round exception and
        # chains it (AC-5); the swallow path would have dropped it instead.
        assert excinfo.value.__context__ is round_exc
