"""tests/agent/test_session_title_preservation.py

Automatic title generation writes a title only for a session that has none.

The title generator, the title service and ``AgentSession`` are real; the session
database is in memory and only the LLM HTTP call is stubbed.

Requirement source:
`issues/done/20261224-211807_sess002_session-title-overwrite.md`.
"""

from __future__ import annotations

import sqlite3
from collections.abc import Callable, Generator
from typing import cast
from unittest.mock import AsyncMock, MagicMock, patch

import orjson
import pytest
from agent.commands.session_title import SessionTitleGen
from agent.session import AgentSession

from tests.agent._config_test_defaults import MIN_DB_CONFIG
from tests.agent._session_test_store import FakeSQLiteHelper, session_ddl
from tests.conftest import attach_audit

pytestmark = pytest.mark.contract


@pytest.fixture
def real_session() -> Generator[tuple[AgentSession, sqlite3.Connection]]:
    FakeSQLiteHelper._initialized_conns.clear()
    conn = sqlite3.connect(":memory:")
    conn.executescript(session_ddl())

    def _make(*_args: object, **_kwargs: object) -> FakeSQLiteHelper:
        return FakeSQLiteHelper(conn)

    with (
        patch("agent.session_store_repo.SQLiteHelper", side_effect=_make),
        patch("agent.session_message_repo.SQLiteHelper", side_effect=_make),
    ):
        session = AgentSession(db_config=MIN_DB_CONFIG)
        session.start()
        yield session, conn
    conn.close()


def _generator(
    session: AgentSession, during_llm_call: Callable[[], object] | None = None
) -> tuple[SessionTitleGen, AsyncMock]:
    """Return a title generator and the stubbed LLM call."""
    response = MagicMock()
    response.content = orjson.dumps(
        {"choices": [{"message": {"content": "Generated"}}]}
    )

    def _respond(*_args: object, **_kwargs: object) -> MagicMock:
        if during_llm_call is not None:
            during_llm_call()
        return response

    ctx = MagicMock()
    ctx.session = session
    ctx.cfg.llm.llm_url = "http://llm.test"
    attach_audit(ctx)
    post = AsyncMock(side_effect=_respond)
    ctx.services_required.http.post = post
    return SessionTitleGen(ctx, MagicMock()), post


def _title(conn: sqlite3.Connection, session: AgentSession) -> str | None:
    row = conn.execute(
        "SELECT title FROM sessions WHERE session_id = ?", (session.session_id,)
    ).fetchone()
    return cast("str | None", row[0])


@pytest.mark.parametrize("stored", [None, "", "(New Session)"])
async def test_untitled_session_receives_a_title(
    real_session: tuple[AgentSession, sqlite3.Connection], stored: str | None
) -> None:
    session, conn = real_session
    conn.execute("UPDATE sessions SET title = ?", (stored,))
    generator, _ = _generator(session)

    await generator.generate("first message")

    assert _title(conn, session) == "Generated"


async def test_titled_session_keeps_its_title_without_an_llm_call(
    real_session: tuple[AgentSession, sqlite3.Connection],
) -> None:
    session, conn = real_session
    session.set_title("mine")
    session.switch_session(session.session_id)  # load: the turn counter restarts
    generator, post = _generator(session)

    await generator.generate("first message")

    assert _title(conn, session) == "mine"
    post.assert_not_awaited()


async def test_rename_during_generation_survives(
    real_session: tuple[AgentSession, sqlite3.Connection],
) -> None:
    session, conn = real_session
    generator, _ = _generator(session, lambda: session.set_title("mine"))

    await generator.generate("first message")

    assert _title(conn, session) == "mine"


async def test_rename_during_a_failing_generation_survives_the_fallback(
    real_session: tuple[AgentSession, sqlite3.Connection],
) -> None:
    session, conn = real_session

    def _rename_then_fail() -> None:
        session.set_title("mine")
        raise ValueError("bad response")

    generator, _ = _generator(session, _rename_then_fail)

    await generator.generate("first message")

    assert _title(conn, session) == "mine"


async def test_failing_title_read_skips_generation(
    real_session: tuple[AgentSession, sqlite3.Connection],
    caplog: pytest.LogCaptureFixture,
) -> None:
    session, conn = real_session
    generator, post = _generator(session)

    with patch.object(
        session, "needs_title", side_effect=sqlite3.OperationalError("locked")
    ):
        await generator.generate("first message")

    assert _title(conn, session) is None
    post.assert_not_awaited()
    assert "Session title generation skipped" in caplog.text
    assert session.is_title_pending() is False
