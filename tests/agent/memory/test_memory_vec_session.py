"""Real-database tests for Memory vector storage on the session connection.

The schema is created through a default-opened ``SQLiteHelper("session")`` so these
tests fail when the session default stops loading sqlite-vec. Unit tests elsewhere
model the Vector table as a plain table, which hides vec0 behavior. The cases here read
the canonical ``episodic_events`` and ``episodic_events_vec`` tables, the only tables the
DDL declares.
"""

from __future__ import annotations

import sqlite3
from dataclasses import replace
from pathlib import Path
from typing import Any, cast

import pytest
from agent.memory import write_ops
from agent.memory.embedding_client import EmbeddingResult
from agent.memory.enums import EventType
from agent.memory.extract import extract_memories
from agent.memory.ingestion import MemoryIngestionService
from agent.memory.models import EpisodicEvent, HistoryMessage
from agent.memory.retriever import HybridRetriever, VectorRetriever
from agent.memory.store import MemoryStore
from db.config import DbConfig
from db.helper import SQLiteHelper
from db.schema_sql import build_session_schema_sql
from shared.vector_validation import get_embedding_dims

_VEC_SO = "/opt/llm/sqlite-vec/vec0.so"
_DIMS = get_embedding_dims()

pytestmark = pytest.mark.skipif(
    not Path(_VEC_SO).exists(),
    reason="sqlite-vec extension not installed at /opt/llm/sqlite-vec/vec0.so",
)


def _vec(seed: float) -> list[float]:
    """One uniform vector of the configured dimension, the length the KNN blob must carry."""
    return [seed] * _DIMS


def _config(tmp_path: Path, vec_so: str) -> DbConfig:
    return DbConfig(
        rag_db_path=str(tmp_path / "rag.sqlite"),
        session_db_path=str(tmp_path / "session.sqlite"),
        workflow_db_path=str(tmp_path / "workflow.sqlite"),
        sqlite_vec_so=vec_so,
    )


def _event(event_id: str, branch: str, repository: str = "") -> EpisodicEvent:
    """Build one canonical event for the Vector cases."""
    return EpisodicEvent(
        event_id=event_id,
        event_type=EventType.FAILURE,
        content=f"alpha beta {event_id}",
        summary=f"summary {event_id}",
        branch=branch,
        repository=repository,
    )


def _seed_canonical(cfg: DbConfig) -> None:
    """Seed the canonical event table and its Vector entry."""
    write_ops.save_event(_event("m1", "main"), _vec(0.1), _DIMS, db_config=cfg)
    write_ops.save_event(_event("m2", "dev"), _vec(0.9), _DIMS, db_config=cfg)
    write_ops.save_event(_event("m3", "main"), _vec(0.2), _DIMS, db_config=cfg)


def _count_canonical_vec(cfg: DbConfig) -> int:
    """Count rows in the canonical Vector table, the table the retriever searches."""
    with SQLiteHelper("session", db_config=cfg).open() as db:
        rows = db.fetchall("SELECT COUNT(*) FROM episodic_events_vec")
    return int(rows[0][0])


@pytest.fixture
def vec_session_db(tmp_path: Path) -> DbConfig:
    """Session DB created through a default-opened helper (no explicit load_vec)."""
    cfg = _config(tmp_path, _VEC_SO)
    with SQLiteHelper("session", db_config=cfg).open(write_mode=True) as db:
        db.executescript(build_session_schema_sql(_DIMS))
    return cfg


def test_session_default_connection_loads_vec(vec_session_db: DbConfig) -> None:
    with SQLiteHelper("session", db_config=vec_session_db).open() as db:
        rows = db.fetchall("SELECT COUNT(*) FROM episodic_events_vec")
    assert rows[0][0] == 0


def test_save_event_and_count_vec(vec_session_db: DbConfig) -> None:
    write_ops.save_event(
        _event("m1", "main"), _vec(0.1), _DIMS, db_config=vec_session_db
    )
    assert _count_canonical_vec(vec_session_db) == 1


def test_upsert_replaces_vec_row(vec_session_db: DbConfig) -> None:
    event = _event("m1", "main")
    write_ops.save_event(event, _vec(0.1), _DIMS, db_config=vec_session_db)
    write_ops.save_event(event, _vec(0.9), _DIMS, db_config=vec_session_db)
    assert _count_canonical_vec(vec_session_db) == 1
    hits = VectorRetriever(db_config=vec_session_db).knn_search(_vec(0.9), 5)
    assert [h.event.event_id for h in hits] == ["m1"]
    assert hits[0].score == pytest.approx(0.0, abs=1e-5)


def test_knn_search_returns_nearest_with_filters(vec_session_db: DbConfig) -> None:
    _seed_canonical(vec_session_db)
    retriever = VectorRetriever(db_config=vec_session_db)
    query = _vec(0.1)
    # The branch never filters: rows of both branches are neighbours.
    nearest = retriever.knn_search(query, 5)
    assert [h.event.event_id for h in nearest] == ["m1", "m3", "m2"]
    assert retriever.knn_search(query, 5, repo="other") == []


def test_hybrid_search_reports_hybrid_mode(vec_session_db: DbConfig) -> None:
    _seed_canonical(vec_session_db)
    retriever = HybridRetriever(db_config=vec_session_db)
    hits = retriever.search("alpha", embedding=_vec(0.1), branch="main")
    assert retriever.last_retrieval_mode == "hybrid"
    assert hits


def test_missing_extension_config_fails_visibly(vec_session_db: DbConfig) -> None:
    """With no sqlite_vec_so the vec write raises and the whole write rolls back."""
    no_vec = replace(vec_session_db, sqlite_vec_so="")
    with pytest.raises(sqlite3.OperationalError):
        write_ops.save_event(_event("m1", "main"), _vec(0.1), _DIMS, db_config=no_vec)
    with SQLiteHelper("session", db_config=no_vec).open() as db:
        rows = db.fetchall("SELECT COUNT(*) FROM episodic_events")
    assert rows[0][0] == 0


def test_vector_disabled_save_ignores_the_embedding(tmp_path: Path) -> None:
    """Disabled mode: the event is saved FTS-only and no vector table is touched."""
    from db.create_schema import create_session_schema

    cfg = replace(_config(tmp_path, _VEC_SO), session_vector_enabled=False)
    create_session_schema(cfg)
    write_ops.save_event(_event("m1", "main"), _vec(0.1), _DIMS, db_config=cfg)
    with SQLiteHelper("session", db_config=cfg).open() as db:
        assert db.fetchall("SELECT event_id FROM episodic_events") == [("m1",)]
        assert db.fetchall("SELECT event_id FROM episodic_events_fts") == [("m1",)]
        names = {
            row[0]
            for row in db.fetchall("SELECT name FROM sqlite_master WHERE type='table'")
        }
    assert "episodic_events_vec" not in names


def test_knn_widens_the_bound_to_fill_in_scope_hits(vec_session_db: DbConfig) -> None:
    """Rows that satisfy the hard filters are not lost behind nearer out-of-scope rows."""
    for i in range(55):
        write_ops.save_event(
            _event(f"w{i}", "main", "other"),
            _vec(0.1 + 0.01 * i),
            _DIMS,
            db_config=vec_session_db,
        )
    for i in range(2):
        write_ops.save_event(
            _event(f"w{i + 55}", "main"),
            _vec(0.9 + 0.01 * i),
            _DIMS,
            db_config=vec_session_db,
        )
    hits = VectorRetriever(db_config=vec_session_db).knn_search(_vec(0.1), 2)
    assert [h.event.event_id for h in hits] == ["w55", "w56"]


def test_knn_filters_the_scope_before_the_neighbour_search(
    vec_session_db: DbConfig,
) -> None:
    """More nearer out-of-scope vectors than vec0 can scan do not break or starve recall."""
    with SQLiteHelper("session", db_config=vec_session_db).open(write_mode=True) as db:
        blob = db.fetchall("SELECT vec_f32(?)", (str(_vec(0.1)),))[0][0]
        for i in range(4200):
            db.execute(
                "INSERT INTO episodic_events (event_id, event_type, content, repository)"
                " VALUES (?, 'failure', 'x', 'other')",
                (f"d{i}",),
            )
            db.execute(
                "INSERT INTO episodic_events_vec (event_id, embedding) VALUES (?, ?)",
                (f"d{i}", blob),
            )
        db.commit()
    for event_id, seed in (("in1", 0.8), ("in2", 0.9)):
        write_ops.save_event(
            _event(event_id, "main"), _vec(seed), _DIMS, db_config=vec_session_db
        )

    retriever = VectorRetriever(db_config=vec_session_db)
    hits = retriever.knn_search(_vec(0.1), 50)

    assert [h.event.event_id for h in hits] == ["in1", "in2"]
    assert retriever.knn_search(_vec(0.1), 5, repo="nowhere") == []


def test_saved_extracted_event_has_event_time(vec_session_db: DbConfig) -> None:
    """An extracted event read back from the real database carries a parseable event_time."""
    history = [
        HistoryMessage(role="user", content="What happened?"),
        HistoryMessage(
            role="assistant",
            content=(
                "The suite failed with an exception in the timeout handler and the "
                "worker crashed on the second retry."
            ),
        ),
    ]
    events = extract_memories(history)
    assert len(events) == 1
    event = events[0]
    write_ops.save_event(event, _vec(0.1), _DIMS, db_config=vec_session_db)
    with SQLiteHelper("session", db_config=vec_session_db).open() as db:
        rows = db.fetchall(
            "SELECT event_time, julianday(event_time) FROM episodic_events"
            " WHERE event_id = ?",
            (event.event_id,),
        )
    assert rows[0][0] == event.event_time
    assert rows[0][0]
    assert rows[0][1] is not None


class _StubEmbeddingClient:
    """An embedding client that always succeeds, so ingestion reaches the KNN path."""

    async def fetch(self, text: str) -> EmbeddingResult:
        return EmbeddingResult(success=True, embedding=_vec(0.1))


def _vector_disabled_config(tmp_path: Path) -> DbConfig:
    """Session DB created in the vector-disabled mode, without the Vector table."""
    from db.create_schema import create_session_schema

    cfg = replace(_config(tmp_path, _VEC_SO), session_vector_enabled=False)
    create_session_schema(cfg)
    return cfg


@pytest.mark.asyncio
async def test_vector_disabled_ingestion_persists_every_event(tmp_path: Path) -> None:
    """With embedding enabled, near-duplicate linking must not stop the ingestion loop."""
    cfg = _vector_disabled_config(tmp_path)
    history = [
        HistoryMessage(role="user", content="What happened?"),
        HistoryMessage(
            role="assistant",
            content=(
                "The suite failed with an exception in the timeout handler and the "
                "worker crashed on the second retry."
            ),
        ),
        HistoryMessage(role="user", content="And the deployment?"),
        HistoryMessage(
            role="assistant",
            content=(
                "The deployment failed with an error because the migration script "
                "raised an exception on the missing column."
            ),
        ),
    ]
    events = extract_memories(history)
    assert len(events) > 1
    service = MemoryIngestionService(
        store=MemoryStore(embed_dim=_DIMS, db_config=cfg),
        retriever=HybridRetriever(db_config=cfg),
        embed_client=cast("Any", _StubEmbeddingClient()),
        db_config=cfg,
    )

    assert await service.on_session_stop(None, history) is True

    with SQLiteHelper("session", db_config=cfg).open() as db:
        rows = db.fetchall("SELECT content FROM episodic_events")
    assert sorted(row[0] for row in rows) == sorted(event.content for event in events)


def test_hybrid_knn_search_is_empty_when_vector_is_disabled(tmp_path: Path) -> None:
    cfg = _vector_disabled_config(tmp_path)
    assert HybridRetriever(db_config=cfg).knn_search(_vec(0.1), 5) == []


def test_hybrid_knn_search_is_empty_when_the_vector_table_is_missing(
    tmp_path: Path,
) -> None:
    """The mode is enabled, but the schema was created without the Vector table."""
    cfg = replace(_vector_disabled_config(tmp_path), session_vector_enabled=True)
    assert HybridRetriever(db_config=cfg).knn_search(_vec(0.1), 5) == []


def test_hybrid_knn_search_propagates_other_operational_errors(
    vec_session_db: DbConfig, monkeypatch: pytest.MonkeyPatch
) -> None:
    def _fail(*args: object, **kwargs: object) -> None:
        raise sqlite3.OperationalError("database is locked")

    retriever = HybridRetriever(db_config=vec_session_db)
    monkeypatch.setattr(VectorRetriever, "knn_search", _fail)
    with pytest.raises(sqlite3.OperationalError, match="database is locked"):
        retriever.knn_search(_vec(0.1), 5)


def test_the_distance_floor_applies_to_real_vector_distances(
    vec_session_db: DbConfig,
) -> None:
    write_ops.save_event(
        _event("near", "main"), _vec(0.1), _DIMS, db_config=vec_session_db
    )
    write_ops.save_event(
        _event("far", "main"), _vec(0.9), _DIMS, db_config=vec_session_db
    )
    retriever = HybridRetriever(db_config=vec_session_db, vector_max_distance=1.0)

    hits = retriever.search("nothing", embedding=_vec(0.1))

    assert [h.event.event_id for h in hits] == ["near"]
