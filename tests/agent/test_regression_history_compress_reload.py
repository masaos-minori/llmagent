"""tests/agent/test_regression_history_compress_reload.py

Regression tests: compression never removes a stored message, and a session loaded
again produces the same payload (ADR-021 INV-01, INV-05).
"""

from __future__ import annotations

import sqlite3
from collections.abc import Generator
from typing import cast
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import orjson
import pytest
from agent.context import ConversationState
from agent.context_assembly import (
    AssemblyInputs,
    AssemblyLimits,
    SummaryStep,
    TokenCounter,
    assemble_context,
)
from agent.history import SUMMARY_HEADINGS, HistoryManager
from agent.reduction_state import ReductionState, decode_state
from agent.session import AgentSession
from shared.types import LLMMessage

from tests.agent._config_test_defaults import MIN_DB_CONFIG
from tests.agent._session_test_store import (
    FaultInjectingFakeSQLiteHelper as _FakeSQLiteHelper,
)
from tests.agent._session_test_store import session_ddl


@pytest.fixture
def db() -> Generator[sqlite3.Connection]:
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
        yield conn


def _manager(reply: str | None) -> tuple[HistoryManager, AsyncMock]:
    http = AsyncMock(spec=httpx.AsyncClient)
    if reply is None:
        http.post.side_effect = httpx.RequestError("connection refused")
    else:
        response = MagicMock()
        response.content = orjson.dumps({"choices": [{"message": {"content": reply}}]})
        response.raise_for_status = MagicMock()
        http.post.return_value = response
    return HistoryManager(http, "http://llm", 0.1, 200), http


async def _size_request(messages: list[LLMMessage], _tools: list[dict]) -> int:
    return sum(len(str(m.get("content") or "")) for m in messages)


async def _size_messages(messages: list[LLMMessage]) -> int:
    return await _size_request(messages, [])


async def _payload(
    history: list[LLMMessage], state: ReductionState
) -> list[LLMMessage]:
    result = await assemble_context(
        AssemblyInputs(history=history, state=state),
        AssemblyLimits(100_000, 0.8, 0.6, 0, 10),
        TokenCounter(request=_size_request, messages=_size_messages),
        SummaryStep.DONE,
    )
    return result.messages


async def test_compression_keeps_every_row_and_reload_gives_the_same_payload(
    db: sqlite3.Connection,
) -> None:
    session = AgentSession(db_config=MIN_DB_CONFIG)
    session.session_id = 1
    conv = ConversationState()
    for role, content in [("user", "q1"), ("assistant", "a1"), ("user", "q2")]:
        session.save(role, content)
        await conv.append_message(
            cast("LLMMessage", {"role": role, "content": content})
        )
    before_rows = db.execute("SELECT * FROM messages ORDER BY message_id").fetchall()

    manager, _ = _manager("Goal: g")
    summary = await manager.summarize("", conv.history[:2])
    assert summary is not None
    state = ReductionState(covered_rows=2, summary=summary)
    boundary = await session.turn_boundary(conv)
    await boundary.save_reduction(ReductionState(), state)

    rows = db.execute("SELECT * FROM messages ORDER BY message_id").fetchall()
    assert rows[: len(before_rows)] == before_rows

    loaded, found = session.fetch_messages(1)
    assert found
    history = [m for m in loaded if m["role"] != "system"]
    assert await _payload(history, decode_state(loaded)) == await _payload(
        conv.history, state
    )


async def test_summary_request_carries_previous_summary_headings_and_tool_calls() -> (
    None
):
    manager, http = _manager("Goal: g")

    await manager.summarize(
        "[Conversation summary]\nearlier",
        [
            {
                "role": "assistant",
                "content": "",
                "tool_calls": [
                    {
                        "id": "c",
                        "type": "function",
                        "function": {"name": "write_file", "arguments": '{"p":"x"}'},
                    }
                ],
            }
        ],
    )

    prompt = http.post.call_args.kwargs["json"]["messages"][0]["content"]
    assert ", ".join(SUMMARY_HEADINGS) in prompt
    assert "earlier" in prompt
    assert 'TOOL CALL: write_file({"p":"x"})' in prompt


async def test_failed_summary_returns_none() -> None:
    manager, _ = _manager(None)

    assert await manager.summarize("", [{"role": "user", "content": "q"}]) is None
    assert manager.stat_compress_count == 0
