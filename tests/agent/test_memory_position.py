"""The memory extraction position survives a process restart.

Requirement source:
`issues/done/20261224-211822_ltm010_memory-extraction-position-persistence.md`.
"""

from __future__ import annotations

import dataclasses
import logging
from pathlib import Path
from typing import Any, cast
from unittest.mock import AsyncMock, MagicMock

import pytest
from agent.memory.embedding_client import EmbeddingClient, EmbeddingResult
from agent.memory.ingestion import MemoryIngestionService
from agent.memory.retriever import HybridRetriever
from agent.memory.store import MemoryStore
from agent.session import AgentSession
from agent.session_persister import SessionPersister
from db.config import DbConfig
from db.create_schema import create_session_schema
from db.helper import SQLiteHelper

from tests.agent._config_test_defaults import MIN_DB_CONFIG

pytestmark = pytest.mark.contract

_USER = "the worker failed with a timeout error while retrying the nightly job run"
_ASSISTANT = (
    "I investigated the failure and confirmed the timeout error in the worker "
    "retry loop, so the nightly job run could not finish."
)


@pytest.fixture
def db_config(tmp_path: Path) -> DbConfig:
    cfg: DbConfig = dataclasses.replace(
        MIN_DB_CONFIG,
        session_db_path=str(tmp_path / "session.sqlite"),
        session_vector_enabled=False,
    )
    create_session_schema(cfg)
    return cfg


def _persister(db_config: DbConfig, session: AgentSession) -> SessionPersister:
    """One process: its own session object and ingestion service."""
    embed = MagicMock(spec=EmbeddingClient)
    embed.fetch = AsyncMock(
        return_value=EmbeddingResult(success=False, error_kind=cast("Any", "disabled"))
    )
    retriever = MagicMock(spec=HybridRetriever)
    retriever.knn_search.return_value = []
    memory = MemoryIngestionService(
        store=MemoryStore(db_config=db_config),
        retriever=retriever,
        embed_client=embed,
        db_config=db_config,
    )
    ctx = MagicMock()
    ctx.session = session
    ctx.services.memory = memory
    ctx.conv.history = []
    ctx.turn.current_turn_id = None
    return SessionPersister(ctx, MagicMock(), MagicMock())


def _new_process(db_config: DbConfig, session_id: int) -> AgentSession:
    session = AgentSession(db_config=db_config)
    session.switch_session(session_id)
    return session


def _events(db_config: DbConfig) -> list[tuple[str, str, int]]:
    with SQLiteHelper("session", db_config=db_config).open() as db:
        return [
            tuple(r)
            for r in db.execute(
                "SELECT event_type, content, recurrence FROM episodic_events"
                " ORDER BY event_type, content"
            ).fetchall()
        ]


def _start_with_turn(db_config: DbConfig) -> AgentSession:
    session = AgentSession(db_config=db_config)
    session.start()
    session.save("user", _USER)
    session.save("assistant", _ASSISTANT)
    # The first process has exited before any restart, so it holds no lock.
    session.release_claims()
    return session


async def test_restart_without_new_messages_extracts_nothing(
    db_config: DbConfig,
) -> None:
    session = _start_with_turn(db_config)
    assert session.session_id is not None
    await _persister(db_config, session).persist_session_memories()
    first = _events(db_config)
    assert first

    for _ in range(2):
        restarted = _new_process(db_config, session.session_id)
        assert restarted.memory_finalized_marker(session.session_id) > 0
        await _persister(db_config, restarted).persist_session_memories()
        restarted.release_claims()

    assert _events(db_config) == first


async def test_restart_with_new_messages_extracts_only_those(
    db_config: DbConfig,
) -> None:
    session = _start_with_turn(db_config)
    assert session.session_id is not None
    await _persister(db_config, session).persist_session_memories()
    first = _events(db_config)

    restarted = _new_process(db_config, session.session_id)
    restarted.save(
        "user", "please record that the deployment review found a typo in the runbook"
    )
    restarted.save("assistant", _ASSISTANT.replace("timeout", "deadlock"))
    await _persister(db_config, restarted).persist_session_memories()

    after = _events(db_config)
    assert len(after) > len(first)
    assert all(row in after for row in first)


async def test_position_rows_are_not_conversation(db_config: DbConfig) -> None:
    session = _start_with_turn(db_config)
    sid = session.session_id
    assert sid is not None
    marker = session.memory_finalized_marker(sid)
    await _persister(db_config, session).persist_session_memories()

    messages, found = session.fetch_messages(sid)
    assert found
    assert [m["role"] for m in messages] == ["user", "assistant"]
    assert marker == 0

    # Compensation of a later turn keeps the position.
    stored = session.memory_finalized_marker(sid)
    session.delete_messages_from(sid, stored)
    session.release_claims()
    assert _new_process(db_config, sid).memory_finalized_marker(sid) == stored


def test_unreadable_position_yields_zero_with_a_warning(
    db_config: DbConfig, caplog: pytest.LogCaptureFixture
) -> None:
    session = AgentSession(db_config=db_config)
    session.start()
    sid = session.session_id
    assert sid is not None
    session.save("system", "[Memory position]\nnot-a-number")

    with caplog.at_level(logging.WARNING):
        assert session.memory_finalized_marker(sid) == 0

    assert "Unreadable memory position" in caplog.text


def test_failed_position_write_keeps_the_in_process_marker(
    db_config: DbConfig, caplog: pytest.LogCaptureFixture
) -> None:
    session = AgentSession(db_config=db_config)

    session.record_memory_finalized_marker(999, 7)  # no such session row

    assert session.memory_finalized_marker(999) == 7
    assert "not stored" in caplog.text
