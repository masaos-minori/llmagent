"""Operator list and delete on a temporary session database (mempoison001 REQ-003, REQ-004).

Every case runs through the real `SQLiteHelper` and the canonical DDL, with foreign keys
on, so relation cascades, FTS rows, and vec0 rows are the ones production has. Each delete
case compares the full surviving row set of every Episodic table, and of the session
tables, not only the delete count.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from agent.memory import operator_ops, write_ops
from agent.memory.enums import EventType, RelationType
from agent.memory.exceptions import MemoryStorageError
from agent.memory.models import EpisodicEvent
from agent.memory.operator_ops import delete_event_chain, list_events
from agent.memory.snippet_filter import ROLE_TOKENS
from db.config import DbConfig
from db.create_schema import create_session_schema
from db.episodic_retention import EpisodicRetentionPolicy, run_retention
from db.helper import SQLiteHelper
from shared.vector_validation import get_embedding_dims

_VEC_SO = "/opt/llm/sqlite-vec/vec0.so"
_DIMS = get_embedding_dims()

pytestmark = pytest.mark.contract


@pytest.fixture(params=[False, True], ids=["vector-off", "vector-on"])
def cfg(request: pytest.FixtureRequest, tmp_path: Path) -> DbConfig:
    vector: bool = request.param
    if vector and not Path(_VEC_SO).exists():
        pytest.skip("sqlite-vec extension not installed")
    config = DbConfig(
        rag_db_path=str(tmp_path / "rag.sqlite"),
        session_db_path=str(tmp_path / "session.sqlite"),
        workflow_db_path=str(tmp_path / "workflow.sqlite"),
        sqlite_vec_so=_VEC_SO if vector else "",
        session_vector_enabled=vector,
    )
    create_session_schema(config)
    return config


def _save(
    cfg: DbConfig,
    event_id: str,
    content: str = "the build failed",
    *,
    event_type: EventType = EventType.FAILURE,
    entities: list[str] | None = None,
    event_time: str = "2026-01-02T03:04:05Z",
    importance: float = 0.5,
) -> None:
    write_ops.save_event(
        EpisodicEvent(
            event_id=event_id,
            event_type=event_type,
            content=content,
            entities=entities or [],
            importance=importance,
            event_time=event_time,
        ),
        [0.1] * _DIMS if cfg.session_vector_enabled else None,
        _DIMS,
        db_config=cfg,
    )


def _relate(
    cfg: DbConfig,
    source: str,
    target: str,
    kind: RelationType = RelationType.DUPLICATE_OF,
) -> None:
    write_ops.write_relation(source, target, kind, db_config=cfg)


def _snapshot(cfg: DbConfig) -> dict[str, list[tuple[object, ...]]]:
    """Return the id rows of every table a delete could touch."""
    queries = {
        "events": "SELECT event_id FROM episodic_events",
        "fts": "SELECT event_id FROM episodic_events_fts",
        "relations": "SELECT source_event_id, target_event_id FROM episodic_relations",
        "sessions": "SELECT session_id FROM sessions",
        "messages": "SELECT content FROM messages",
    }
    if cfg.session_vector_enabled:
        queries["vec"] = "SELECT event_id FROM episodic_events_vec"
    with SQLiteHelper("session", db_config=cfg).open() as db:
        return {
            name: sorted(tuple(row) for row in db.fetchall(sql))
            for name, sql in queries.items()
        }


def _ids(*event_ids: str) -> list[tuple[object, ...]]:
    return [(event_id,) for event_id in sorted(event_ids)]


def _seed_chain(cfg: DbConfig) -> None:
    """A three-event duplicate chain, its neighbours, and one session message."""
    for event_id in ("old", "mid", "new", "bystander", "fix", "other"):
        _save(cfg, event_id)
    _relate(cfg, "mid", "old")
    _relate(cfg, "new", "mid")
    # Other relation kinds must not widen the chain.
    _relate(cfg, "fix", "mid", RelationType.RESOLUTION_OF)
    _relate(cfg, "bystander", "new", RelationType.EVIDENCE_OF)
    _relate(cfg, "other", "bystander")
    with SQLiteHelper("session", db_config=cfg).open(write_mode=True) as db:
        db.execute("INSERT INTO sessions (session_id) VALUES (1)")
        db.execute(
            "INSERT INTO messages (session_id, role, content)"
            " VALUES (1, 'user', 'the build failed')"
        )
        db.commit()


class TestDeleteEventChain:
    @pytest.mark.parametrize("start", ["old", "mid", "new"])
    def test_removes_the_whole_chain_and_nothing_else(
        self, cfg: DbConfig, start: str
    ) -> None:
        _seed_chain(cfg)
        before = _snapshot(cfg)

        assert delete_event_chain(cfg, start) == ("mid", "new", "old")

        after = _snapshot(cfg)
        survivors = _ids("bystander", "fix", "other")
        assert after["events"] == survivors
        assert after["fts"] == survivors
        assert after.get("vec", survivors) == survivors
        assert after["relations"] == [("other", "bystander")]
        assert after["sessions"] == before["sessions"]
        assert after["messages"] == before["messages"] == [("the build failed",)]

    def test_a_single_event_is_deleted_regardless_of_retention_protection(
        self, cfg: DbConfig
    ) -> None:
        _save(cfg, "protected", importance=1.0)
        _save(cfg, "kept")

        assert delete_event_chain(cfg, "protected") == ("protected",)
        assert _snapshot(cfg)["events"] == _ids("kept")

    @pytest.mark.parametrize("event_id", ["nope", "", "%", "' OR 1=1 --"])
    def test_an_unknown_id_deletes_nothing(self, cfg: DbConfig, event_id: str) -> None:
        _seed_chain(cfg)
        before = _snapshot(cfg)

        assert delete_event_chain(cfg, event_id) == ()
        assert _snapshot(cfg) == before

    def test_a_chain_larger_than_one_batch_is_removed_whole(
        self, cfg: DbConfig, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(operator_ops, "_DELETE_BATCH", 2)
        _seed_chain(cfg)

        assert len(delete_event_chain(cfg, "old")) == 3
        assert _snapshot(cfg)["events"] == _ids("bystander", "fix", "other")

    def test_a_failure_rolls_back_the_whole_chain(
        self, cfg: DbConfig, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(operator_ops, "_DELETE_BATCH", 2)
        _seed_chain(cfg)
        # The first batch succeeds, so only a rollback can bring its rows back.
        with SQLiteHelper("session", db_config=cfg).open(write_mode=True) as db:
            db.execute(
                "CREATE TRIGGER block BEFORE DELETE ON episodic_events"
                " WHEN old.event_id = 'old' BEGIN SELECT RAISE(ABORT, 'blocked'); END"
            )
            db.commit()
        before = _snapshot(cfg)

        with pytest.raises(MemoryStorageError, match="blocked"):
            delete_event_chain(cfg, "new")

        assert _snapshot(cfg) == before


class TestRetentionOnARealStore:
    def test_a_run_removes_only_the_expired_rows_and_their_derived_rows(
        self, cfg: DbConfig
    ) -> None:
        old = "2000-01-01T00:00:00Z"
        now = "2999-01-01T00:00:00Z"
        _save(cfg, "stateless-old", event_type=EventType.WORK_RESULT, event_time=old)
        _save(cfg, "stateless-new", event_type=EventType.WORK_RESULT, event_time=now)
        _save(cfg, "failure-open", event_time=old)
        _save(
            cfg,
            "stateless-important",
            event_type=EventType.WORK_RESULT,
            event_time=old,
            importance=0.9,
        )
        _relate(cfg, "stateless-old", "failure-open")
        policy = EpisodicRetentionPolicy(
            periods={"work_result": 90, "failure": 180},
            batch_size=10,
            max_rows_per_cycle=100,
            importance_threshold=0.8,
            recurrence_step=0,
        )

        with SQLiteHelper("session", db_config=cfg).open(write_mode=True) as db:
            result = run_retention(db, policy)

        assert result.deleted_ids == ("stateless-old",)
        survivors = _ids("stateless-new", "failure-open", "stateless-important")
        after = _snapshot(cfg)
        assert after["events"] == survivors
        assert after["fts"] == survivors
        assert after.get("vec", survivors) == survivors
        assert after["relations"] == []


class TestListEvents:
    def test_shows_provenance_newest_first(self, cfg: DbConfig) -> None:
        _save(cfg, "a", "first", event_time="2026-01-01T00:00:00Z")
        _save(
            cfg,
            "b",
            "second",
            event_type=EventType.WORK_RESULT,
            entities=[ROLE_TOKENS["assistant"]],
            event_time="2026-02-01T00:00:00Z",
        )

        listing = list_events(cfg)

        assert listing.total == 2
        assert [
            (e.event_id, e.date, e.event_type, e.role, e.excerpt)
            for e in listing.events
        ] == [
            ("b", "2026-02-01", "work_result", "assistant", "second"),
            ("a", "2026-01-01", "failure", "unknown", "first"),
        ]

    def test_an_excerpt_is_redacted_single_line_and_short(self, cfg: DbConfig) -> None:
        _save(cfg, "a", "mail alice@example.com\n\x1b[2Jnow " + "x " * 200)

        excerpt = list_events(cfg).events[0].excerpt

        assert "alice@example.com" not in excerpt
        assert "[REDACTED_EMAIL]" in excerpt
        assert "\n" not in excerpt and "\x1b" not in excerpt
        assert excerpt.endswith("...[truncated]") and len(excerpt) < 100

    def test_the_query_is_plain_case_insensitive_text(self, cfg: DbConfig) -> None:
        _save(cfg, "a", "Timeout at 100% load")
        _save(cfg, "b", "ビルドが失敗した")

        assert [e.event_id for e in list_events(cfg, "timeout").events] == ["a"]
        assert [e.event_id for e in list_events(cfg, "0% ").events] == ["a"]
        assert [e.event_id for e in list_events(cfg, "失敗").events] == ["b"]
        assert list_events(cfg, "_").total == 0
        # The reserved role token is not part of the searched text.
        assert list_events(cfg, "srcrole").total == 0

    def test_the_result_is_bounded_and_reports_the_total(
        self, cfg: DbConfig, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(operator_ops, "LIST_LIMIT", 2)
        for event_id in ("a", "b", "c"):
            _save(cfg, event_id)

        listing = list_events(cfg)

        assert (len(listing.events), listing.total) == (2, 3)

    def test_an_unreadable_store_raises_a_storage_error(self, tmp_path: Path) -> None:
        config = DbConfig(
            rag_db_path=str(tmp_path / "rag.sqlite"),
            session_db_path=str(tmp_path / "empty.sqlite"),
            workflow_db_path=str(tmp_path / "workflow.sqlite"),
            session_vector_enabled=False,
        )
        (tmp_path / "empty.sqlite").write_bytes(b"not a database" * 100)

        with pytest.raises(MemoryStorageError):
            list_events(config)
