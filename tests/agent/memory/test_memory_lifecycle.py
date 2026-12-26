"""Memory lifecycle on a temporary session database: resolve, supersede, reopen.

Requirement source:
`issues/done/20261224-211818_ltm006_memory-update-and-forgetting.md`.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from agent.memory.embedding_client import (
    EmbeddingClient,
    EmbeddingErrorKind,
    EmbeddingResult,
)
from agent.memory.enums import DedupPolicy, EventType
from agent.memory.ingestion import MemoryIngestionService
from agent.memory.models import EpisodicEvent
from agent.memory.retriever import HybridRetriever
from agent.memory.store import MemoryStore
from db.config import DbConfig
from db.create_schema import create_session_schema
from db.helper import SQLiteHelper
from shared.vector_validation import get_embedding_dims

_VEC_SO = "/opt/llm/sqlite-vec/vec0.so"
_DIMS = get_embedding_dims()

pytestmark = pytest.mark.contract


def _service(tmp_path: Path, embedding: list[float] | None) -> MemoryIngestionService:
    vector = embedding is not None
    cfg = DbConfig(
        rag_db_path=str(tmp_path / "rag.sqlite"),
        session_db_path=str(tmp_path / "session.sqlite"),
        workflow_db_path=str(tmp_path / "workflow.sqlite"),
        sqlite_vec_so=_VEC_SO if vector else "",
        session_vector_enabled=vector,
    )
    create_session_schema(cfg)
    client = MagicMock(spec=EmbeddingClient)
    client.fetch = AsyncMock(
        return_value=EmbeddingResult(success=True, embedding=embedding)
        if vector
        else EmbeddingResult(success=False, error_kind=EmbeddingErrorKind.DISABLED)
    )
    return MemoryIngestionService(
        MemoryStore(embed_dim=_DIMS, db_config=cfg),
        HybridRetriever(db_config=cfg),
        client,
        dedup_policy=DedupPolicy(threshold=0.3),
        db_config=cfg,
    )


def _event(
    event_id: str, event_type: EventType, content: str, session_id: int | None = 1
) -> EpisodicEvent:
    return EpisodicEvent(
        event_id=event_id,
        event_type=event_type,
        content=content,
        session_id=session_id,
        event_time="2026-01-01T00:00:00Z",
    )


def _failure(event_id: str, content: str, **kwargs: int | None) -> EpisodicEvent:
    return _event(event_id, EventType.FAILURE, content, **kwargs)


def _resolution(event_id: str, content: str, **kwargs: int | None) -> EpisodicEvent:
    return _event(event_id, EventType.RESOLUTION, content, **kwargs)


async def _persist(svc: MemoryIngestionService, *events: EpisodicEvent) -> None:
    with patch("agent.memory.ingestion.extract_memories", return_value=list(events)):
        await svc.on_session_stop(session_id=1, history=[])


def _states(svc: MemoryIngestionService) -> dict[str, str]:
    with SQLiteHelper("session", db_config=svc._db_config).open() as db:
        return dict(
            db.fetchall("SELECT event_id, resolution_state FROM episodic_events")
        )


async def test_the_fix_resolves_the_only_open_failure(tmp_path: Path) -> None:
    svc = _service(tmp_path, None)
    await _persist(svc, _failure("f1", "the pool timed out"))
    await _persist(svc, _resolution("r1", "closing the cursor fixed it"))

    assert _states(svc)["f1"] == "resolved"


async def test_two_open_failures_need_identical_content(tmp_path: Path) -> None:
    svc = _service(tmp_path, None)
    await _persist(
        svc,
        _failure("f1", "the pool timed out"),
        _failure("f2", "the build broke"),
        _resolution("r1", "something else was fixed"),
    )
    assert _states(svc)["f1"] == _states(svc)["f2"] == "unresolved"

    await _persist(svc, _resolution("r2", "The build broke."))

    assert (_states(svc)["f1"], _states(svc)["f2"]) == ("unresolved", "resolved")


@pytest.mark.parametrize("session_id", [2, None])
async def test_another_or_no_session_resolves_nothing(
    tmp_path: Path, session_id: int | None
) -> None:
    svc = _service(tmp_path, None)
    await _persist(svc, _failure("f1", "the pool timed out"))
    await _persist(svc, _resolution("r1", "fixed it", session_id=session_id))

    assert _states(svc)["f1"] == "unresolved"


async def test_a_repeated_failure_is_reopened(tmp_path: Path) -> None:
    svc = _service(tmp_path, None)
    await _persist(svc, _failure("f1", "the pool timed out"))
    await _persist(svc, _resolution("r1", "fixed it"))
    await _persist(svc, _failure("f2", "the pool timed out"))

    assert _states(svc) == {"f1": "unresolved", "r1": "unresolved"}


@pytest.mark.skipif(not Path(_VEC_SO).exists(), reason="sqlite-vec not installed")
async def test_a_near_duplicate_of_the_same_type_hides_the_older_one(
    tmp_path: Path,
) -> None:
    vector = [0.1] * _DIMS
    svc = _service(tmp_path, vector)
    decision = EventType.DECISION_HISTORY
    await _persist(
        svc,
        _event("d1", decision, "use pool size 5"),
        _event("w1", EventType.WORK_RESULT, "use pool size 5"),
    )
    await _persist(svc, _event("d2", decision, "use pool size 10"))
    retriever = svc._retriever

    def found(**kwargs: Any) -> set[str]:
        hits = retriever.search("pool size", limit=10, **kwargs)
        return {h.event.event_id for h in hits}

    assert found() <= {"d2", "w1"}
    assert "d1" not in found(embedding=vector)
    assert {h.event.event_id for h in retriever.knn_search(vector, 10)} == {"d2", "w1"}

    # Restating the superseded statement creates the newest row instead of counting on it.
    await _persist(svc, _event("d3", decision, "use pool size 5"))

    assert "d3" in _states(svc)
    assert "d2" not in found(embedding=vector)
