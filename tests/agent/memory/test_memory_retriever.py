"""
tests/agent/memory/test_memory_retriever.py
Behavior-lock tests for the canonical HybridRetriever (FTS5 search + scoring).

SQLiteHelper is patched with _FakeSQLiteHelper backed by in-memory SQLite. The fixture DDL is the
session DDL read from `db.schema_sql` with one plain stand-in per vec0 table, so the names the
fixture creates are the names the DDL declares and the FTS-only cases run without the sqlite-vec
extension. The legacy entry tables stay declared in the DDL, so the legacy path's cases keep the
shape they read.
"""

from __future__ import annotations

import re
import sqlite3
from collections.abc import Generator
from contextlib import contextmanager
from datetime import UTC, datetime
from unittest.mock import MagicMock, patch

import pytest
from agent.memory.embedding_client import EmbeddingClient
from agent.memory.enums import EventType, ResolutionState
from agent.memory.fts_query import build_fts_query
from agent.memory.injection import InjectionPolicy, MemoryInjectionService
from agent.memory.models import EpisodicEvent, EpisodicHit
from agent.memory.retriever import (
    HybridRetriever,
    _build_exclusion,
    _build_filters,
    _build_query_params,
)
from agent.memory.rrf import rrf_merge
from agent.memory.scoring import recency_boost as _recency_boost
from agent.memory.scoring import score as _score
from agent.memory.types import MemoryQuery
from db.schema_sql import build_session_schema_sql

from tests.agent._config_test_defaults import MIN_DB_CONFIG

# Alias kept for test readability
MemoryRetriever = HybridRetriever

# Fixture dimension for the DDL text the fixture is built from. The plain stand-in carries no vec0
# dimension, so this value never reaches a compared shape.
_EMBED_DIM = 384

_VEC0_PLAIN_SUBSTITUTES: dict[str, str] = {
    "memories_vec": (
        "CREATE TABLE IF NOT EXISTS memories_vec (memory_id TEXT PRIMARY KEY, embedding BLOB)"
    ),
    # Canonical Vector stand-in. The shape is not compared here, so the DDL's name with a plain
    # BLOB column is enough to keep the fixture buildable without the extension.
    "episodic_events_vec": (
        "CREATE TABLE IF NOT EXISTS episodic_events_vec (event_id TEXT PRIMARY KEY, embedding BLOB)"
    ),
}

_VEC0_STMT_RE = re.compile(
    r"CREATE VIRTUAL TABLE IF NOT EXISTS (\w+) USING vec0\(.*?\n    \)",
    re.DOTALL,
)

# sqlite_master also lists each fts5 table's shadow tables, which the DDL text does not name, and
# its own bookkeeping table for an AUTOINCREMENT column.
_FTS5_SHADOW_SUFFIXES = ("_config", "_content", "_data", "_docsize", "_idx")
_SQLITE_MANAGED_TABLES = {"sqlite_sequence"}


def _ddl_table_names(ddl: str) -> set[str]:
    """Table names a DDL text declares, virtual tables included."""
    return {
        match.group(1)
        for match in re.finditer(r"CREATE (?:VIRTUAL )?TABLE IF NOT EXISTS (\w+)", ddl)
    }


def _plain_ddl(ddl: str) -> str:
    """The DDL text with each vec0 table replaced by its plain stand-in."""

    def sub(match: re.Match[str]) -> str:
        name = match.group(1)
        if name not in _VEC0_PLAIN_SUBSTITUTES:
            raise AssertionError(f"no plain stand-in defined for vec0 table {name!r}")
        return _VEC0_PLAIN_SUBSTITUTES[name]

    return _VEC0_STMT_RE.sub(sub, ddl)


def _no_vec_ddl(ddl: str) -> str:
    """The DDL text without the vec0 statements, which is the missing-Vector shape."""
    return _VEC0_STMT_RE.sub("", ddl)


def _observed_tables(conn: sqlite3.Connection) -> set[str]:
    """The fixture's tables, excluding fts5 shadow tables and SQLite's own bookkeeping."""
    names = {
        row[0]
        for row in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")
    }
    return {
        name
        for name in names
        if name not in _SQLITE_MANAGED_TABLES
        and not any(name.endswith(suffix) for suffix in _FTS5_SHADOW_SUFFIXES)
    }


def _insert(conn: sqlite3.Connection, **kwargs) -> None:
    defaults = dict(
        event_id="test-id",
        event_type="failure",
        resolution_state="unresolved",
        repository="",
        # The hard filter compares the row value with the caller's value, so the fixture default
        # matches the retriever's default caller value.
        branch="",
        session_id=None,
        turn_id=None,
        tool_call_id=None,
        content="test content",
        summary="test summary",
        entities='["test"]',
        recurrence=1,
        importance=0.5,
        event_time="2020-01-01T00:00:00Z",
        created_at="2020-01-01T00:00:00Z",
        updated_at="2020-01-01T00:00:00Z",
    )
    defaults.update(kwargs)
    conn.execute(
        """INSERT INTO episodic_events (
            event_id, event_type, resolution_state, repository, branch,
            session_id, turn_id, tool_call_id, content, summary, entities,
            recurrence, importance, event_time, created_at, updated_at
        ) VALUES (
            :event_id, :event_type, :resolution_state, :repository, :branch,
            :session_id, :turn_id, :tool_call_id, :content, :summary, :entities,
            :recurrence, :importance, :event_time, :created_at, :updated_at
        )""",
        defaults,
    )
    conn.execute(
        """INSERT INTO episodic_events_fts (event_id, content, summary, entities)
        VALUES (?, ?, ?, ?)""",
        (
            defaults["event_id"],
            defaults["content"],
            defaults["summary"],
            defaults["entities"],
        ),
    )
    conn.commit()


def _recent_time() -> str:
    """An event_time inside the recency window."""
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _make_event(**kwargs) -> EpisodicEvent:
    defaults = dict(
        event_id="id",
        event_type=EventType.FAILURE,
        content="content",
        repository="",
        branch="",
        importance=0.5,
        event_time="2020-01-01T00:00:00Z",
    )
    defaults.update(kwargs)
    return EpisodicEvent(**defaults)


# The score of one fixture event with no factor applied: recurrence 1 at 0.05, an event_time outside
# the recency window, no repository or branch match, and no resolution boost.
_BASE_SCORE = 0.05


def _make_hit(event_id: str, score: float = 0.5) -> EpisodicHit:
    return EpisodicHit(event=_make_event(event_id=event_id), score=score)


class _FakeSQLiteHelper:
    def __init__(self, conn: sqlite3.Connection) -> None:
        self._conn = conn

    def open(
        self, *, write_mode: bool = False, row_factory: bool = False
    ) -> _FakeSQLiteHelper:
        self._conn.row_factory = sqlite3.Row if row_factory else None
        return self

    def __enter__(self) -> _FakeSQLiteHelper:
        return self

    def __exit__(self, *_: object) -> None:
        pass

    def fetchall(self, sql: str, params: tuple = ()) -> list:
        return self._conn.execute(sql, params).fetchall()

    def execute(self, sql: str, params: tuple = ()) -> sqlite3.Cursor:
        return self._conn.execute(sql, params)

    def commit(self) -> None:
        self._conn.commit()

    @contextmanager
    def begin_immediate(self) -> Generator[None]:
        self._conn.execute("BEGIN IMMEDIATE")
        try:
            yield
            self._conn.execute("COMMIT")
        except Exception:
            try:
                self._conn.execute("ROLLBACK")
            except sqlite3.OperationalError:
                pass
            raise

    def close(self) -> None:
        pass


@pytest.fixture()
def db_conn() -> Generator[sqlite3.Connection]:
    conn = sqlite3.connect(":memory:")
    conn.executescript(_plain_ddl(build_session_schema_sql(_EMBED_DIM)))
    conn.commit()
    yield conn
    conn.close()


@pytest.fixture()
def db_conn_without_vec() -> Generator[sqlite3.Connection]:
    """The same fixture without the Vector tables, which is the degraded-mode shape."""
    conn = sqlite3.connect(":memory:")
    conn.executescript(_no_vec_ddl(build_session_schema_sql(_EMBED_DIM)))
    conn.commit()
    yield conn
    conn.close()


@pytest.fixture()
def retriever(db_conn: sqlite3.Connection) -> Generator[MemoryRetriever]:
    fake = _FakeSQLiteHelper(db_conn)
    with patch("agent.memory.retriever.SQLiteHelper", return_value=fake):
        yield MemoryRetriever(db_config=MIN_DB_CONFIG)


@pytest.fixture()
def retriever_without_vec(
    db_conn_without_vec: sqlite3.Connection,
) -> Generator[MemoryRetriever]:
    fake = _FakeSQLiteHelper(db_conn_without_vec)
    with patch("agent.memory.retriever.SQLiteHelper", return_value=fake):
        yield MemoryRetriever(db_config=MIN_DB_CONFIG)


# ── Unit helpers ───────────────────────────────────────────────────────────────


class TestBuildFtsQuery:
    def test_single_word_is_scoped_to_the_canonical_columns(self) -> None:
        assert build_fts_query("policy") == 'content:"policy" OR summary:"policy"'

    def test_multi_word_joins_with_or(self) -> None:
        result = build_fts_query("rule policy")
        assert '"rule"' in result
        assert "OR" in result
        assert '"policy"' in result

    def test_empty_string_returns_fallback(self) -> None:
        assert build_fts_query("") == '""'

    def test_non_word_chars_stripped(self) -> None:
        result = build_fts_query("!!! ???")
        assert result == '""'


class TestQueryBuilder:
    """The hard filter clauses and the clause order the search SQL is assembled from."""

    def test_filter_clauses_compare_values_exactly(self) -> None:
        assert _build_filters("", "") == ("AND m.repository = ?", "AND m.branch = ?")

    def test_no_exclusion_clause_without_a_session(self) -> None:
        assert _build_exclusion(None) == ""

    def test_exclusion_keeps_rows_without_a_session(self) -> None:
        assert _build_exclusion(7) == "AND (m.session_id IS NULL OR m.session_id != ?)"

    def test_param_order_matches_clause_order(self) -> None:
        params, repo_filter, branch_filter, exclusion = _build_query_params(
            "q", 50, "llmagent", "master", 7
        )
        assert (repo_filter, branch_filter, exclusion) == (
            "AND m.repository = ?",
            "AND m.branch = ?",
            "AND (m.session_id IS NULL OR m.session_id != ?)",
        )
        assert params == ["q", "llmagent", "master", 7, 50]

    def test_session_param_is_omitted_when_there_is_no_session(self) -> None:
        params, _, _, exclusion = _build_query_params("q", 50, "", "", None)
        assert exclusion == ""
        assert params == ["q", "", "", 50]


class TestRecencyBoost:
    def test_today_returns_near_max(self) -> None:
        boost = _recency_boost(_recent_time())
        # Should be close to _RECENCY_MAX_BOOST (0.2)
        assert boost > 0.15

    def test_old_entry_returns_zero(self) -> None:
        assert _recency_boost("2020-01-01T00:00:00Z") == pytest.approx(0.0)

    def test_invalid_date_raises_schema_error(self) -> None:
        from agent.memory.exceptions import MemorySchemaError

        with pytest.raises(MemorySchemaError, match="invalid created_at"):
            _recency_boost("not-a-date")


class TestScore:
    """The canonical scoring factors: relevance, resolution, recurrence, recency, context."""

    def test_negative_bm25_rank_raises_score(self) -> None:
        # FTS5 BM25 rank is negative; more negative = better match → score = -rank
        s_good = _score(-10.0, _make_hit("id"), "", "")
        s_bad = _score(-1.0, _make_hit("id"), "", "")
        assert s_good > s_bad

    def test_resolved_state_scores_higher_than_unresolved(self) -> None:
        unresolved = _make_hit("id")
        resolved = EpisodicHit(
            event=_make_event(event_id="id", resolution_state=ResolutionState.RESOLVED),
            score=0.0,
        )
        assert _score(0.0, resolved, "", "") > _score(0.0, unresolved, "", "")

    def test_verified_state_scores_higher_than_unresolved(self) -> None:
        unresolved = _make_hit("id")
        verified = EpisodicHit(
            event=_make_event(event_id="id", resolution_state=ResolutionState.VERIFIED),
            score=0.0,
        )
        assert _score(0.0, verified, "", "") > _score(0.0, unresolved, "", "")

    def test_higher_recurrence_scores_higher(self) -> None:
        once = _make_hit("id")
        repeated = EpisodicHit(
            event=_make_event(event_id="id", recurrence=4), score=0.0
        )
        assert _score(0.0, repeated, "", "") > _score(0.0, once, "", "")

    def test_recurrence_boost_is_capped(self) -> None:
        capped = EpisodicHit(event=_make_event(event_id="id", recurrence=10), score=0.0)
        # 10 occurrences at 0.05 each would be 0.5; the cap is _RECENCY_MAX_BOOST.
        assert _score(0.0, capped, "", "") == pytest.approx(0.2)

    def test_newer_event_time_scores_higher(self) -> None:
        old = _make_hit("id")
        recent = EpisodicHit(
            event=_make_event(event_id="id", event_time=_recent_time()), score=0.0
        )
        assert _score(0.0, recent, "", "") > _score(0.0, old, "", "")

    def test_empty_event_time_contributes_no_recency(self) -> None:
        no_time = EpisodicHit(
            event=_make_event(event_id="id", event_time=""), score=0.0
        )
        assert _score(0.0, no_time, "", "") == pytest.approx(_BASE_SCORE)

    def test_branch_match_beats_repository_match(self) -> None:
        event = _make_event(event_id="id", repository="llmagent", branch="master")
        hit = EpisodicHit(event=event, score=0.0)
        repo_only = _score(0.0, hit, "", "llmagent", 7.0, "", "")
        branch_match = _score(0.0, hit, "", "llmagent", 7.0, "master", "")
        assert repo_only == pytest.approx(_BASE_SCORE + 0.10)
        assert branch_match == pytest.approx(_BASE_SCORE + 0.15)

    def test_project_contributes_no_canonical_context(self) -> None:
        # The canonical event shape has no project field, so the argument matches nothing.
        hit = _make_hit("id")
        assert _score(0.0, hit, project="proj", repo="") == pytest.approx(_BASE_SCORE)

    def test_unresolved_failure_is_boosted_for_a_matching_query(self) -> None:
        hit = _make_hit("id")
        assert _score(0.0, hit, "", "", 7.0, "", "why the run failed") == pytest.approx(
            _BASE_SCORE + 0.15
        )

    def test_unresolved_failure_is_not_boosted_for_an_unrelated_query(self) -> None:
        hit = _make_hit("id")
        assert _score(
            0.0, hit, "", "", 7.0, "", "what is the weather"
        ) == pytest.approx(_BASE_SCORE)

    def test_resolved_state_is_boosted_for_an_unrelated_query(self) -> None:
        # The query-intent rule applies only to the unresolved case, not to a resolved event.
        resolved = EpisodicHit(
            event=_make_event(event_id="id", resolution_state=ResolutionState.RESOLVED),
            score=0.0,
        )
        assert _score(
            0.0, resolved, "", "", 7.0, "", "what is the weather"
        ) == pytest.approx(_BASE_SCORE + 0.15)


# ── MemoryRetriever.search() ───────────────────────────────────────────────────


class TestSearch:
    def test_returns_matching_event(
        self, retriever: MemoryRetriever, db_conn: sqlite3.Connection
    ) -> None:
        _insert(db_conn, event_id="id-1", content="unique keyword match")
        hits = retriever.search(MemoryQuery(query="unique keyword"))
        assert len(hits) >= 1
        assert hits[0].event.event_id == "id-1"

    def test_returns_empty_for_no_match(
        self, retriever: MemoryRetriever, db_conn: sqlite3.Connection
    ) -> None:
        _insert(db_conn, event_id="id-1", content="some random text")
        hits = retriever.search(MemoryQuery(query="zzznomatch"))
        assert hits == []

    def test_caller_memory_type_does_not_filter_the_canonical_path(
        self, retriever: MemoryRetriever, db_conn: sqlite3.Connection
    ) -> None:
        """The canonical event shape has no type column, so the caller's value is not a filter."""
        _insert(db_conn, event_id="id-1", content="policy rule")
        hits = retriever.search(
            MemoryQuery(query="policy rule", memory_type="semantic")
        )
        assert [h.event.event_id for h in hits] == ["id-1"]

    def test_respects_limit(
        self, retriever: MemoryRetriever, db_conn: sqlite3.Connection
    ) -> None:
        for i in range(5):
            _insert(db_conn, event_id=f"id-{i}", content=f"common keyword entry {i}")
        hits = retriever.search(MemoryQuery(query="common keyword", limit=2))
        assert len(hits) <= 2

    def test_resolution_state_ranks_first_for_equal_relevance(
        self, retriever: MemoryRetriever, db_conn: sqlite3.Connection
    ) -> None:
        """Equal BM25 ranks are ordered by the canonical factors, not by importance."""
        _insert(db_conn, event_id="plain", content="important decision entry")
        _insert(
            db_conn,
            event_id="repeated",
            content="important decision entry",
            recurrence=3,
        )
        _insert(
            db_conn,
            event_id="resolved",
            content="important decision entry",
            resolution_state=ResolutionState.RESOLVED,
        )
        hits = retriever.search(MemoryQuery(query="important decision", limit=10))
        ids = [h.event.event_id for h in hits]
        assert ids == ["resolved", "repeated", "plain"]

    def test_raises_on_db_error(self) -> None:
        with patch(
            "agent.memory.retriever.SQLiteHelper", side_effect=Exception("db error")
        ):
            ret = MemoryRetriever(db_config=MIN_DB_CONFIG)
            with pytest.raises(Exception, match="db error"):
                ret.search(MemoryQuery(query="anything"))

    def test_empty_query_raises(self, retriever: MemoryRetriever) -> None:
        with pytest.raises(ValueError, match="must not be empty"):
            MemoryQuery(query="")


class TestCurrentSessionExclusion:
    def test_excludes_the_current_session_rows(
        self, retriever: MemoryRetriever, db_conn: sqlite3.Connection
    ) -> None:
        _insert(
            db_conn, event_id="current", session_id=7, content="current session keyword"
        )
        _insert(
            db_conn, event_id="other", session_id=8, content="current session keyword"
        )
        hits = retriever.search(MemoryQuery(query="current session", session_id=7))
        ids = [h.event.event_id for h in hits]
        assert "current" not in ids
        assert "other" in ids

    def test_keeps_rows_without_a_session(
        self, retriever: MemoryRetriever, db_conn: sqlite3.Connection
    ) -> None:
        _insert(
            db_conn,
            event_id="no-session",
            session_id=None,
            content="no session keyword",
        )
        hits = retriever.search(MemoryQuery(query="no session", session_id=7))
        assert [h.event.event_id for h in hits] == ["no-session"]

    def test_nothing_is_excluded_without_a_current_session(
        self, retriever: MemoryRetriever, db_conn: sqlite3.Connection
    ) -> None:
        _insert(
            db_conn, event_id="current", session_id=7, content="current session keyword"
        )
        hits = retriever.search(MemoryQuery(query="current session"))
        assert [h.event.event_id for h in hits] == ["current"]


# ── MemoryRetriever.top_semantic() — the legacy path ──────────────────────────


class TestTopSemantic:
    def test_returns_semantic_entries_only(
        self, retriever: MemoryRetriever, db_conn: sqlite3.Connection
    ) -> None:
        _insert_legacy(
            db_conn, memory_id="sem-1", memory_type="semantic", importance=0.8
        )
        _insert_legacy(
            db_conn, memory_id="epi-1", memory_type="episodic", importance=0.9
        )
        entries = retriever.top_semantic()
        ids = [e.memory_id for e in entries]
        assert "sem-1" in ids
        assert "epi-1" not in ids

    def test_respects_min_importance(
        self, retriever: MemoryRetriever, db_conn: sqlite3.Connection
    ) -> None:
        _insert_legacy(db_conn, memory_id="low", memory_type="semantic", importance=0.2)
        _insert_legacy(
            db_conn, memory_id="high", memory_type="semantic", importance=0.8
        )
        entries = retriever.top_semantic(min_importance=0.5)
        ids = [e.memory_id for e in entries]
        assert "high" in ids
        assert "low" not in ids

    def test_respects_limit(
        self, retriever: MemoryRetriever, db_conn: sqlite3.Connection
    ) -> None:
        for i in range(10):
            _insert_legacy(
                db_conn, memory_id=f"sem-{i}", memory_type="semantic", importance=0.5
            )
        entries = retriever.top_semantic(limit=3)
        assert len(entries) <= 3

    def test_returns_empty_when_no_semantic(
        self, retriever: MemoryRetriever, db_conn: sqlite3.Connection
    ) -> None:
        _insert_legacy(db_conn, memory_id="epi-1", memory_type="episodic")
        assert retriever.top_semantic() == []

    def test_raises_on_db_error(self) -> None:
        with patch(
            "agent.memory.retriever.SQLiteHelper", side_effect=Exception("db error")
        ):
            ret = MemoryRetriever(db_config=MIN_DB_CONFIG)
            with pytest.raises(Exception, match="db error"):
                ret.top_semantic()

    def test_pinned_entry_ordered_first(
        self, retriever: MemoryRetriever, db_conn: sqlite3.Connection
    ) -> None:
        _insert_legacy(
            db_conn,
            memory_id="unpinned",
            memory_type="semantic",
            importance=0.9,
            pinned=0,
        )
        _insert_legacy(
            db_conn,
            memory_id="pinned",
            memory_type="semantic",
            importance=0.5,
            pinned=1,
        )
        entries = retriever.top_semantic()
        assert entries[0].memory_id == "pinned"

    def test_pinned_below_threshold_is_returned(
        self, retriever: MemoryRetriever, db_conn: sqlite3.Connection
    ) -> None:
        _insert_legacy(
            db_conn,
            memory_id="pinned-low",
            memory_type="semantic",
            importance=0.2,
            pinned=1,
        )
        entries = retriever.top_semantic(min_importance=0.5)
        assert [e.memory_id for e in entries] == ["pinned-low"]

    def test_unpinned_below_threshold_is_excluded(
        self, retriever: MemoryRetriever, db_conn: sqlite3.Connection
    ) -> None:
        _insert_legacy(
            db_conn,
            memory_id="unpinned-low",
            memory_type="semantic",
            importance=0.2,
            pinned=0,
        )
        assert retriever.top_semantic(min_importance=0.5) == []

    def test_pinned_returned_first_under_limit(
        self, retriever: MemoryRetriever, db_conn: sqlite3.Connection
    ) -> None:
        for i in range(3):
            _insert_legacy(
                db_conn,
                memory_id=f"unpinned-{i}",
                memory_type="semantic",
                importance=0.9,
                pinned=0,
            )
        _insert_legacy(
            db_conn,
            memory_id="pinned-low",
            memory_type="semantic",
            importance=0.2,
            pinned=1,
        )
        entries = retriever.top_semantic(limit=2, min_importance=0.5)
        assert len(entries) == 2
        assert entries[0].memory_id == "pinned-low"


def _insert_legacy(conn: sqlite3.Connection, **kwargs) -> None:
    """Insert into the legacy entry table, which the DDL still declares until the amem008 cutover."""
    defaults = dict(
        memory_id="test-id",
        memory_type="semantic",
        source_type="rule",
        session_id=None,
        turn_id=None,
        project="",
        repo="",
        branch="main",
        content="test content",
        summary="test summary",
        tags='["test"]',
        importance=0.5,
        pinned=0,
        created_at="2020-01-01T00:00:00Z",
        updated_at="2020-01-01T00:00:00Z",
    )
    defaults.update(kwargs)
    conn.execute(
        """INSERT INTO memories VALUES (
            :memory_id,:memory_type,:source_type,:session_id,:turn_id,
            :project,:repo,:branch,:content,:summary,:tags,
            :importance,:pinned,:created_at,:updated_at
        )""",
        defaults,
    )
    conn.execute(
        "INSERT INTO memories_fts(memory_id,content,summary,tags) VALUES (?,?,?,?)",
        (
            defaults["memory_id"],
            defaults["content"],
            defaults["summary"],
            defaults["tags"],
        ),
    )
    conn.commit()


class TestSessionStartPinnedInjection:
    def test_pinned_low_importance_memory_is_injected(
        self, retriever: MemoryRetriever, db_conn: sqlite3.Connection
    ) -> None:
        _insert_legacy(
            db_conn,
            memory_id="pinned-low",
            memory_type="semantic",
            summary="always remember this rule",
            importance=0.2,
            pinned=1,
        )
        svc = MemoryInjectionService(
            policy=InjectionPolicy(min_importance=0.5),
            retriever=retriever,
            embed_client=MagicMock(spec=EmbeddingClient),
        )
        snippets = svc.on_session_start()
        assert len(snippets) == 1
        assert "always remember this rule" in snippets[0].text


# ── rrf_merge() ──────────────────────────────────────────────────────────────


class TestRrfMerge:
    def test_single_list_passthrough(self) -> None:
        hits = [_make_hit("a"), _make_hit("b")]
        merged = rrf_merge([hits])
        ids = [h.event.event_id for h in merged]
        assert "a" in ids and "b" in ids

    def test_deduplication_across_lists(self) -> None:
        """The same event_id appearing in both lists is deduplicated."""
        list1 = [_make_hit("x"), _make_hit("y")]
        list2 = [_make_hit("x"), _make_hit("z")]
        merged = rrf_merge([list1, list2])
        ids = [h.event.event_id for h in merged]
        assert ids.count("x") == 1

    def test_shared_event_scores_higher(self) -> None:
        """An event appearing in both lists accumulates higher RRF score."""
        list1 = [_make_hit("shared"), _make_hit("only1")]
        list2 = [_make_hit("shared"), _make_hit("only2")]
        merged = rrf_merge([list1, list2])
        shared_rank = next(
            i for i, h in enumerate(merged) if h.event.event_id == "shared"
        )
        only1_rank = next(
            i for i, h in enumerate(merged) if h.event.event_id == "only1"
        )
        assert shared_rank < only1_rank

    def test_empty_lists_returns_empty(self) -> None:
        assert rrf_merge([]) == []
        assert rrf_merge([[]]) == []

    def test_duplicate_event_id_within_single_list(self) -> None:
        """Duplicate event_id in a single list is deduplicated with accumulated score."""
        hits = [_make_hit("dup"), _make_hit("other"), _make_hit("dup")]
        merged = rrf_merge([hits])
        ids = [h.event.event_id for h in merged]
        assert ids.count("dup") == 1
        assert "dup" in ids
        assert "other" in ids
        dup_score = next(h.score for h in merged if h.event.event_id == "dup")
        other_score = next(h.score for h in merged if h.event.event_id == "other")
        assert dup_score == pytest.approx(1.0 / 61 + 1.0 / 63)
        assert other_score == pytest.approx(1.0 / 62)
        assert dup_score > other_score

    def test_same_rrf_score_both_events_present(self) -> None:
        """Symmetric placement yields identical RRF scores for both events."""
        list1 = [_make_hit("a"), _make_hit("b")]
        list2 = [_make_hit("b"), _make_hit("a")]
        merged = rrf_merge([list1, list2])
        ids = [h.event.event_id for h in merged]
        assert "a" in ids and "b" in ids
        score_a = next(h.score for h in merged if h.event.event_id == "a")
        score_b = next(h.score for h in merged if h.event.event_id == "b")
        assert score_a == score_b

    def test_three_way_duplicate_across_lists(self) -> None:
        """Three-way duplicate event_id across 3 lists accumulates all scores."""
        list1 = [_make_hit("dup"), _make_hit("only1")]
        list2 = [_make_hit("dup"), _make_hit("only2")]
        list3 = [_make_hit("dup"), _make_hit("only3")]
        merged = rrf_merge([list1, list2, list3])
        ids = [h.event.event_id for h in merged]
        assert ids.count("dup") == 1
        dup_score = next(h.score for h in merged if h.event.event_id == "dup")
        assert dup_score == pytest.approx(3.0 / 61)

    def test_scores_are_carried_by_a_new_hit(self) -> None:
        """The canonical hit is frozen, so the merged score is a new instance, not an in-place write."""
        original = _make_hit("x", score=0.9)
        merged = rrf_merge([[original]])
        assert original.score == 0.9
        assert merged[0].score == pytest.approx(1.0 / 61)


# ── Vector table (degraded mode without the extension) ────────────────────────


class TestMissingVectorTable:
    def test_knn_search_raises_when_the_table_is_missing(
        self, retriever_without_vec: MemoryRetriever
    ) -> None:
        # The fixture omits the vec0 statements, so the DDL's Vector name does not exist.
        with pytest.raises(sqlite3.OperationalError, match="no such table"):
            retriever_without_vec.knn_search([0.1] * _EMBED_DIM, None, limit=5)

    def test_hybrid_search_falls_back_to_fts_only(
        self,
        retriever_without_vec: MemoryRetriever,
        db_conn_without_vec: sqlite3.Connection,
    ) -> None:
        _insert(
            db_conn_without_vec, event_id="fts-fallback", content="fallback keyword xyz"
        )
        hits = retriever_without_vec.search(
            MemoryQuery(query="fallback keyword", limit=5), embedding=[0.1] * _EMBED_DIM
        )
        assert [h.event.event_id for h in hits] == ["fts-fallback"]
        assert retriever_without_vec.last_retrieval_mode == "fts_only"
        assert retriever_without_vec.fts_fallback_count == 1


# ── Hybrid search with RRF (mocked embedding) ─────────────────────────────────


class TestHybridSearch:
    def test_search_without_embedding_uses_fts_only(
        self, retriever: MemoryRetriever, db_conn: sqlite3.Connection
    ) -> None:
        _insert(db_conn, event_id="fts-only", content="unique keyword abc")
        hits = retriever.search(
            MemoryQuery(query="unique keyword", limit=5), embedding=None
        )
        assert [h.event.event_id for h in hits] == ["fts-only"]

    def test_search_with_embedding_falls_back_to_fts_when_vec_empty(
        self, retriever: MemoryRetriever, db_conn: sqlite3.Connection
    ) -> None:
        """When knn_search returns [], RRF is skipped and FTS results are used."""
        _insert(db_conn, event_id="fts-fallback", content="fallback keyword xyz")
        with patch.object(retriever._vec, "knn_search", return_value=[]):
            hits = retriever.search(
                MemoryQuery(query="fallback keyword", limit=5), embedding=[0.1] * 3
            )
        assert [h.event.event_id for h in hits] == ["fts-fallback"]

    def test_search_with_both_fts_and_vec_results_uses_rrf_merge(
        self, retriever: MemoryRetriever, db_conn: sqlite3.Connection
    ) -> None:
        """When knn_search returns hits, RRF merge is applied and results are returned."""
        _insert(db_conn, event_id="fts-entry", content="hybrid search term")
        vec_hit = _make_hit("vec-entry", score=0.9)
        with patch.object(retriever._vec, "knn_search", return_value=[vec_hit]):
            hits = retriever.search(
                MemoryQuery(query="hybrid search", limit=5), embedding=[0.1] * 3
            )
        assert len(hits) > 0
        # All hits carry the RRF score assigned by rrf_merge.
        assert all(isinstance(h.score, float) for h in hits)
        ids = [h.event.event_id for h in hits]
        assert "fts-entry" in ids and "vec-entry" in ids


class TestRetrieverInit:
    def test_default_values(self) -> None:
        r = MemoryRetriever(db_config=MIN_DB_CONFIG)
        assert r._fts._fts_limit == 50
        assert r._rrf_k == 60
        assert r._recency_days == 7.0

    def test_custom_values(self) -> None:
        """MemoryRetriever stores custom fts_limit, rrf_k, recency_days."""
        r = MemoryRetriever(
            fts_limit=10, rrf_k=30, recency_days=3.0, db_config=MIN_DB_CONFIG
        )
        assert r._fts._fts_limit == 10
        assert r._rrf_k == 30
        assert r._recency_days == 3.0


# ── fts_fallback_count counter ────────────────────────────────────────────────


class TestHybridRetrieverFallbackCount:
    def test_counter_starts_at_zero(self) -> None:
        r = MemoryRetriever(db_config=MIN_DB_CONFIG)
        assert r.fts_fallback_count == 0

    def test_counter_increments_on_embedding_none(
        self, retriever: MemoryRetriever, db_conn: sqlite3.Connection
    ) -> None:
        _insert(db_conn, event_id="id-1", content="test keyword")
        hits = retriever.search(
            MemoryQuery(query="test keyword", limit=5), embedding=None
        )
        assert len(hits) >= 1
        assert retriever.fts_fallback_count == 1

    def test_counter_increments_on_vec_empty(
        self, retriever: MemoryRetriever, db_conn: sqlite3.Connection
    ) -> None:
        _insert(db_conn, event_id="id-1", content="test keyword")
        with patch.object(retriever._vec, "knn_search", return_value=[]):
            hits = retriever.search(
                MemoryQuery(query="test keyword", limit=5), embedding=[0.1] * 3
            )
        assert len(hits) >= 1
        assert retriever.fts_fallback_count == 1

    def test_counter_increments_multiple_times(
        self, retriever: MemoryRetriever, db_conn: sqlite3.Connection
    ) -> None:
        _insert(db_conn, event_id="id-1", content="test keyword")
        query = MemoryQuery(query="test keyword", limit=5)

        with patch.object(retriever._vec, "knn_search", return_value=[]):
            retriever.search(query, embedding=[0.1] * 3)
        assert retriever.fts_fallback_count == 1

        with patch.object(retriever._vec, "knn_search", return_value=[]):
            retriever.search(query, embedding=[0.1] * 3)
        assert retriever.fts_fallback_count == 2

    def test_counter_not_incremented_when_hybrid_works(
        self, retriever: MemoryRetriever, db_conn: sqlite3.Connection
    ) -> None:
        _insert(db_conn, event_id="id-1", content="test keyword")
        query = MemoryQuery(query="test keyword", limit=5)
        vec_hit = _make_hit("vec-entry", score=0.9)

        with patch.object(retriever._vec, "knn_search", return_value=[vec_hit]):
            hits = retriever.search(query, embedding=[0.1] * 3)

        assert len(hits) > 0
        assert retriever.fts_fallback_count == 0

    def test_last_retrieval_mode_set_to_fts_only_on_embedding_none(
        self, retriever: MemoryRetriever, db_conn: sqlite3.Connection
    ) -> None:
        _insert(db_conn, event_id="id-1", content="test keyword")
        retriever.search(MemoryQuery(query="test keyword", limit=5), embedding=None)
        assert retriever.last_retrieval_mode == "fts_only"

    def test_last_retrieval_mode_set_to_fts_only_on_vec_empty(
        self, retriever: MemoryRetriever, db_conn: sqlite3.Connection
    ) -> None:
        _insert(db_conn, event_id="id-1", content="test keyword")
        with patch.object(retriever._vec, "knn_search", return_value=[]):
            retriever.search(
                MemoryQuery(query="test keyword", limit=5), embedding=[0.1] * 3
            )
        assert retriever.last_retrieval_mode == "fts_only"

    def test_vector_operational_error_falls_back_to_fts(
        self, retriever: MemoryRetriever, db_conn: sqlite3.Connection
    ) -> None:
        """When knn_search raises sqlite3.OperationalError, FTS results are returned."""
        _insert(db_conn, event_id="fts-fallback", content="fallback keyword xyz")
        with patch.object(
            retriever._vec,
            "knn_search",
            side_effect=sqlite3.OperationalError("no such table: episodic_events_vec"),
        ):
            hits = retriever.search(
                MemoryQuery(query="fallback keyword", limit=5), embedding=[0.1] * 3
            )

        assert "fts-fallback" in [h.event.event_id for h in hits]
        assert retriever.last_retrieval_mode == "fts_only"
        assert retriever.fts_fallback_count == 1


# ── Hard repository and branch filters ────────────────────────────────────────


class TestHardFilters:
    """AC-04: the canonical filters compare the caller's value with the row exactly."""

    def test_excludes_another_repository(
        self, retriever: MemoryRetriever, db_conn: sqlite3.Connection
    ) -> None:
        _insert(
            db_conn,
            event_id="other-repo",
            repository="other",
            branch="feat/a",
            content="other repo keyword",
        )
        hits = retriever.search(
            MemoryQuery(query="other repo"), repo="llmagent", branch="feat/a"
        )
        assert not any(h.event.event_id == "other-repo" for h in hits)

    def test_excludes_another_branch(
        self, retriever: MemoryRetriever, db_conn: sqlite3.Connection
    ) -> None:
        _insert(
            db_conn,
            event_id="feat-b",
            branch="feat/b",
            content="feat-b specific keyword",
        )
        hits = retriever.search(MemoryQuery(query="feat-b specific"), branch="feat/a")
        assert not any(h.event.event_id == "feat-b" for h in hits)

    def test_empty_caller_value_matches_only_empty_rows(
        self, retriever: MemoryRetriever, db_conn: sqlite3.Connection
    ) -> None:
        """The pass-through behavior is no longer the contract, so a named row is not returned."""
        _insert(
            db_conn, event_id="named-branch", branch="feat/a", content="shared keyword"
        )
        _insert(db_conn, event_id="empty-branch", branch="", content="shared keyword")
        hits = retriever.search(
            MemoryQuery(query="shared keyword", limit=10), branch=""
        )
        ids = [h.event.event_id for h in hits]
        assert ids == ["empty-branch"]

    def test_same_branch_and_repository_are_returned(
        self, retriever: MemoryRetriever, db_conn: sqlite3.Connection
    ) -> None:
        _insert(
            db_conn,
            event_id="feat-a",
            repository="llmagent",
            branch="feat/a",
            content="feat-a specific keyword",
        )
        hits = retriever.search(
            MemoryQuery(query="feat-a specific"), repo="llmagent", branch="feat/a"
        )
        assert [h.event.event_id for h in hits] == ["feat-a"]

    def test_knn_path_applies_the_same_hard_clauses(
        self, retriever: MemoryRetriever, db_conn: sqlite3.Connection
    ) -> None:
        """The KNN path builds its params in clause order, so the filters apply after the KNN bound."""
        _insert(
            db_conn,
            event_id="feat-b-knn",
            branch="feat/b",
            content="feat-b knn keyword",
        )
        params, _, branch_filter, _ = _build_query_params(
            "blob", 50, "", "feat/a", None
        )
        assert branch_filter == "AND m.branch = ?"
        assert params[2] == "feat/a"
        with patch.object(retriever._vec, "knn_search", return_value=[]):
            hits = retriever.search(
                MemoryQuery(query="feat-b knn"),
                embedding=[0.1] * _EMBED_DIM,
                branch="feat/a",
            )
        assert not any(h.event.event_id == "feat-b-knn" for h in hits)

    def test_hybrid_search_excludes_another_branch(
        self, retriever: MemoryRetriever, db_conn: sqlite3.Connection
    ) -> None:
        _insert(
            db_conn,
            event_id="feat-b-hybrid",
            branch="feat/b",
            content="hybrid feat-b keyword",
        )
        _insert(
            db_conn,
            event_id="feat-a-hybrid",
            branch="feat/a",
            content="hybrid feat-a keyword",
        )
        with patch.object(retriever._vec, "knn_search", return_value=[]):
            hits = retriever.search(
                MemoryQuery(query="hybrid"),
                embedding=[0.1] * _EMBED_DIM,
                branch="feat/a",
            )
        ids = [h.event.event_id for h in hits]
        assert "feat-a-hybrid" in ids
        assert "feat-b-hybrid" not in ids


class TestBranchBoundary:
    """Branch boundary tests for the legacy top_semantic path, whose permissive clause stays."""

    def test_top_semantic_excludes_other_branch(
        self, retriever: MemoryRetriever, db_conn: sqlite3.Connection
    ) -> None:
        _insert_legacy(
            db_conn,
            memory_id="feat-x-id",
            memory_type="semantic",
            branch="feat/x",
            importance=0.9,
            content="feat-x content",
        )
        entries = retriever.top_semantic(branch="feat/y", limit=10)
        assert not any(e.memory_id == "feat-x-id" for e in entries)

    def test_top_semantic_includes_global_memory(
        self, retriever: MemoryRetriever, db_conn: sqlite3.Connection
    ) -> None:
        _insert_legacy(
            db_conn,
            memory_id="global-id",
            memory_type="semantic",
            branch="",
            importance=0.9,
            content="global rule content",
        )
        entries = retriever.top_semantic(branch="feat/x", limit=10)
        assert any(e.memory_id == "global-id" for e in entries)

    def test_top_semantic_includes_same_branch(
        self, retriever: MemoryRetriever, db_conn: sqlite3.Connection
    ) -> None:
        _insert_legacy(
            db_conn,
            memory_id="feat-x-id2",
            memory_type="semantic",
            branch="feat/x",
            importance=0.9,
            content="feat-x content",
        )
        entries = retriever.top_semantic(branch="feat/x", limit=10)
        assert any(e.memory_id == "feat-x-id2" for e in entries)


class TestFixtureShape:
    def test_fixture_names_are_the_names_the_ddl_declares(
        self, db_conn: sqlite3.Connection
    ) -> None:
        assert _observed_tables(db_conn) == _ddl_table_names(
            build_session_schema_sql(_EMBED_DIM)
        )

    def test_canonical_event_row_reads_through_the_mapper(
        self, retriever: MemoryRetriever, db_conn: sqlite3.Connection
    ) -> None:
        """The fixture rows resolve to the canonical DTO, so the asserted shape is the persisted shape."""
        _insert(
            db_conn,
            event_id="id-1",
            content="mapper keyword test",
            session_id=1,
            turn_id="turn-1",
            tool_call_id="call-1",
        )
        hits = retriever.search(MemoryQuery(query="mapper keyword"))
        assert hits
        event = hits[0].event
        assert event.event_id == "id-1"
        assert event.event_type == EventType.FAILURE
        assert event.resolution_state == ResolutionState.UNRESOLVED
        assert (event.session_id, event.turn_id, event.tool_call_id) == (
            1,
            "turn-1",
            "call-1",
        )
