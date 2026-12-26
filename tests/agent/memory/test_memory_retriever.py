"""
tests/agent/memory/test_memory_retriever.py
Behavior-lock tests for the canonical HybridRetriever (FTS5 search + scoring).

SQLiteHelper is patched with _FakeSQLiteHelper backed by in-memory SQLite. The fixture DDL is the
session DDL read from `db.schema_sql` with one plain stand-in per vec0 table, so the names the
fixture creates are the names the DDL declares and the FTS-only cases run without the sqlite-vec
extension. The DDL declares only the canonical tables, so every case here reads the canonical
shape.
"""

from __future__ import annotations

import re
import sqlite3
from collections.abc import Generator
from contextlib import contextmanager
from dataclasses import replace
from datetime import UTC, datetime
from typing import Any
from unittest.mock import patch

import pytest
from agent.memory.enums import EventType, ResolutionState
from agent.memory.models import EpisodicEvent, EpisodicHit
from agent.memory.retriever import (
    HybridRetriever,
    VectorRetriever,
    _build_exclusion,
    _build_query_params,
    _drop_weak_matches,
    _repo_filter,
    build_fts_query,
    rrf_merge,
)
from agent.memory.scoring import recency_boost as _recency_boost
from agent.memory.scoring import score as _score
from db.schema_sql import build_session_schema_sql
from shared.vector_validation import get_embedding_dims

from tests.agent._config_test_defaults import MIN_DB_CONFIG
from tests.shared.vec0_ddl_helpers import plainize_vec0, strip_vec0

# Alias kept for test readability
MemoryRetriever = HybridRetriever

# Fixture dimension for fake embeddings: the configured production dimension, because
# mapper._floats_to_blob validates against it by default (row 8 contract).
_EMBED_DIM = get_embedding_dims()

_VEC0_PLAIN_SUBSTITUTES: dict[str, str] = {
    # Canonical Vector stand-in. The shape is not compared here, so the DDL's name with a plain
    # BLOB column is enough to keep the fixture buildable without the extension. The k and
    # distance columns let the KNN statement prepare against the stand-in; the table stays empty,
    # so the hybrid cases degrade through the empty-Vector path instead of an extension error.
    "episodic_events_vec": (
        "CREATE TABLE IF NOT EXISTS episodic_events_vec ("
        "event_id TEXT PRIMARY KEY, embedding BLOB, k INTEGER, distance REAL)"
    ),
}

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
    """Canonical DDL with each vec0 table replaced by this file's plain stand-in."""
    out: str = plainize_vec0(ddl, _VEC0_PLAIN_SUBSTITUTES)
    return out


def _no_vec_ddl(ddl: str) -> str:
    """The DDL text without the vec0 statements: the missing-Vector shape."""
    out: str = strip_vec0(ddl)
    return out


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


def _make_event(**kwargs: Any) -> EpisodicEvent:
    defaults: dict[str, Any] = dict(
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


# The raw factor sum of one fixture event with nothing but its recurrence of 1 applied: an
# event_time outside the recency window, no repository or branch match, and no resolution boost.
_BASE_RAW = 0.05


def _boosted(raw: float) -> float:
    """Score of relevance 1.0 for the raw factor sum *raw* (0.70 maps to a 5 percent boost)."""
    return 1.0 + raw * 0.05 / 0.70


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

    def test_the_repository_clause_has_one_placeholder_per_identity(self) -> None:
        assert _repo_filter(("a", "b")) == "AND m.repository IN (?,?)"

    def test_no_exclusion_clause_without_a_session(self) -> None:
        assert _build_exclusion(None) == ""

    def test_exclusion_keeps_rows_without_a_session(self) -> None:
        assert _build_exclusion(7) == "AND (m.session_id IS NULL OR m.session_id != ?)"

    def test_param_order_matches_clause_order(self) -> None:
        params, repo_filter, exclusion = _build_query_params(
            "remote:h/a", 7, ("path:/a", "")
        )
        assert (repo_filter, exclusion) == (
            "AND m.repository IN (?,?,?)",
            "AND (m.session_id IS NULL OR m.session_id != ?)",
        )
        assert params == ["remote:h/a", "path:/a", "", 7]

    def test_session_param_is_omitted_when_there_is_no_session(self) -> None:
        params, _, exclusion = _build_query_params("", None)
        assert exclusion == ""
        assert params == [""]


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
        s_good = _score(-10.0, _make_hit("id"), "")
        s_bad = _score(-1.0, _make_hit("id"), "")
        assert s_good > s_bad

    def test_resolved_state_scores_higher_than_unresolved(self) -> None:
        unresolved = _make_hit("id")
        resolved = EpisodicHit(
            event=_make_event(event_id="id", resolution_state=ResolutionState.RESOLVED),
            score=0.0,
        )
        assert _score(-1.0, resolved, "") > _score(-1.0, unresolved, "")

    def test_verified_state_scores_higher_than_unresolved(self) -> None:
        unresolved = _make_hit("id")
        verified = EpisodicHit(
            event=_make_event(event_id="id", resolution_state=ResolutionState.VERIFIED),
            score=0.0,
        )
        assert _score(-1.0, verified, "") > _score(-1.0, unresolved, "")

    def test_higher_recurrence_scores_higher(self) -> None:
        once = _make_hit("id")
        repeated = EpisodicHit(
            event=_make_event(event_id="id", recurrence=4), score=0.0
        )
        assert _score(-1.0, repeated, "") > _score(-1.0, once, "")

    def test_recurrence_boost_is_capped(self) -> None:
        capped = EpisodicHit(event=_make_event(event_id="id", recurrence=10), score=0.0)
        # 10 occurrences at 0.05 each would be 0.5; the cap is _RECENCY_MAX_BOOST.
        assert _score(-1.0, capped, "") == pytest.approx(_boosted(0.2))

    def test_newer_event_time_scores_higher(self) -> None:
        old = _make_hit("id")
        recent = EpisodicHit(
            event=_make_event(event_id="id", event_time=_recent_time()), score=0.0
        )
        assert _score(-1.0, recent, "") > _score(-1.0, old, "")

    def test_empty_event_time_contributes_no_recency(self) -> None:
        no_time = EpisodicHit(
            event=_make_event(event_id="id", event_time=""), score=0.0
        )
        assert _score(-1.0, no_time, "") == pytest.approx(_boosted(_BASE_RAW))

    def test_branch_match_beats_repository_match(self) -> None:
        event = _make_event(event_id="id", repository="llmagent", branch="master")
        hit = EpisodicHit(event=event, score=0.0)
        repo_only = _score(-1.0, hit, "llmagent", 7.0, "", "")
        branch_match = _score(-1.0, hit, "llmagent", 7.0, "master", "")
        assert repo_only == pytest.approx(_boosted(_BASE_RAW + 0.10))
        assert branch_match == pytest.approx(_boosted(_BASE_RAW + 0.15))

    def test_unresolved_failure_is_boosted_for_a_matching_query(self) -> None:
        hit = _make_hit("id")
        assert _score(-1.0, hit, "", 7.0, "", "why the run failed") == pytest.approx(
            _boosted(_BASE_RAW + 0.15)
        )

    def test_unresolved_failure_is_boosted_for_a_japanese_failure_query(self) -> None:
        hit = _make_hit("id")
        assert _score(-1.0, hit, "", 7.0, "", "ビルドが失敗した理由") == pytest.approx(
            _boosted(_BASE_RAW + 0.15)
        )

    def test_unresolved_failure_is_not_boosted_for_an_unrelated_query(self) -> None:
        hit = _make_hit("id")
        assert _score(-1.0, hit, "", 7.0, "", "what is the weather") == pytest.approx(
            _boosted(_BASE_RAW)
        )

    def test_resolved_state_is_boosted_for_an_unrelated_query(self) -> None:
        # The query-intent rule applies only to the unresolved case, not to a resolved event.
        resolved = EpisodicHit(
            event=_make_event(event_id="id", resolution_state=ResolutionState.RESOLVED),
            score=0.0,
        )
        assert _score(
            -1.0, resolved, "", 7.0, "", "what is the weather"
        ) == pytest.approx(_boosted(_BASE_RAW + 0.15))


def test_all_factors_together_add_at_most_five_percent() -> None:
    event = _make_event(
        resolution_state=ResolutionState.VERIFIED,
        recurrence=100,
        event_time="2999-01-01T00:00:00Z",
        repository="llmagent",
        branch="master",
    )
    hit = EpisodicHit(event=event, score=0.0)

    assert _score(-1.0, hit, "llmagent", 7.0, "master") == pytest.approx(1.05)


def test_clearly_higher_relevance_beats_every_boost() -> None:
    boosted = EpisodicHit(
        event=_make_event(
            resolution_state=ResolutionState.RESOLVED,
            recurrence=4,
            event_time=_recent_time(),
        ),
        score=0.0,
    )

    assert _score(-1.1, _make_hit("plain"), "") > _score(-1.0, boosted, "")


@pytest.mark.parametrize(
    ("ranks", "kept"),
    [
        ([-10.0, -2.0, -1.9], [-10.0, -2.0]),
        ([-0.001], [-0.001]),
        ([0.0, 0.0], [0.0, 0.0]),
        ([], []),
    ],
    ids=["ratio-boundary", "lone-hit", "zero-best", "no-rows"],
)
def test_weak_full_text_matches_are_dropped(
    ranks: list[float], kept: list[float]
) -> None:
    rows = [{"bm25_rank": rank} for rank in ranks]

    assert [row["bm25_rank"] for row in _drop_weak_matches(rows)] == kept


# ── MemoryRetriever.search() ───────────────────────────────────────────────────


class TestSearch:
    def test_returns_matching_event(
        self, retriever: MemoryRetriever, db_conn: sqlite3.Connection
    ) -> None:
        _insert(db_conn, event_id="id-1", content="unique keyword match")
        hits = retriever.search("unique keyword")
        assert len(hits) >= 1
        assert hits[0].event.event_id == "id-1"

    def test_returns_empty_for_no_match(
        self, retriever: MemoryRetriever, db_conn: sqlite3.Connection
    ) -> None:
        _insert(db_conn, event_id="id-1", content="some random text")
        hits = retriever.search("zzznomatch")
        assert hits == []

    def test_respects_limit(
        self, retriever: MemoryRetriever, db_conn: sqlite3.Connection
    ) -> None:
        for i in range(5):
            _insert(db_conn, event_id=f"id-{i}", content=f"common keyword entry {i}")
        hits = retriever.search("common keyword", limit=2)
        assert len(hits) <= 2

    def test_resolution_state_ranks_first_for_equal_relevance(
        self, retriever: MemoryRetriever, db_conn: sqlite3.Connection
    ) -> None:
        """Equal BM25 ranks are ordered by the canonical factors, not by importance."""
        # Punctuation keeps the three distinct while their relevance stays equal.
        _insert(db_conn, event_id="plain", content="important decision entry")
        _insert(
            db_conn,
            event_id="repeated",
            content="important decision entry.",
            recurrence=3,
        )
        _insert(
            db_conn,
            event_id="resolved",
            content="important decision entry!",
            resolution_state=ResolutionState.RESOLVED,
        )
        hits = retriever.search("important decision", limit=10)
        ids = [h.event.event_id for h in hits]
        assert ids == ["resolved", "repeated", "plain"]

    def test_raises_on_db_error(self) -> None:
        with patch(
            "agent.memory.retriever.SQLiteHelper", side_effect=Exception("db error")
        ):
            ret = MemoryRetriever(db_config=MIN_DB_CONFIG)
            with pytest.raises(Exception, match="db error"):
                ret.search("anything")

    def test_empty_query_returns_no_hits(
        self, retriever: MemoryRetriever, db_conn: sqlite3.Connection
    ) -> None:
        """The canonical path has no query validation rule, so an empty query returns []."""
        _insert(db_conn, event_id="id-1", content="test keyword")
        assert retriever.search("") == []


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
        hits = retriever.search("current session", session_id=7)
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
        hits = retriever.search("no session", session_id=7)
        assert [h.event.event_id for h in hits] == ["no-session"]

    def test_nothing_is_excluded_without_a_current_session(
        self, retriever: MemoryRetriever, db_conn: sqlite3.Connection
    ) -> None:
        _insert(
            db_conn, event_id="current", session_id=7, content="current session keyword"
        )
        hits = retriever.search("current session")
        assert [h.event.event_id for h in hits] == ["current"]

    def test_current_session_rows_do_not_consume_the_result_cap(
        self, retriever: MemoryRetriever, db_conn: sqlite3.Connection
    ) -> None:
        # Current-session rows rank better (more keyword repeats), so a post-cap filter
        # would return nothing for limit=1.
        _insert(
            db_conn,
            event_id="current",
            session_id=7,
            content="capkey capkey capkey capkey",
        )
        _insert(db_conn, event_id="other", session_id=8, content="capkey")
        hits = retriever.search("capkey", limit=1, session_id=7)
        assert [h.event.event_id for h in hits] == ["other"]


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
        # The fixture also patches the helper that a directly built VectorRetriever opens.
        with pytest.raises(sqlite3.OperationalError, match="no such table"):
            VectorRetriever(db_config=MIN_DB_CONFIG).knn_search(
                [0.1] * _EMBED_DIM, limit=5
            )

    def test_hybrid_search_falls_back_to_fts_only(
        self,
        retriever_without_vec: MemoryRetriever,
        db_conn_without_vec: sqlite3.Connection,
    ) -> None:
        _insert(
            db_conn_without_vec, event_id="fts-fallback", content="fallback keyword xyz"
        )
        hits = retriever_without_vec.search(
            "fallback keyword", limit=5, embedding=[0.1] * _EMBED_DIM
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
        hits = retriever.search("unique keyword", limit=5, embedding=None)
        assert [h.event.event_id for h in hits] == ["fts-only"]

    def test_search_with_embedding_falls_back_to_fts_when_vec_empty(
        self, retriever: MemoryRetriever, db_conn: sqlite3.Connection
    ) -> None:
        """When knn_search returns [], RRF is skipped and FTS results are used."""
        _insert(db_conn, event_id="fts-fallback", content="fallback keyword xyz")
        with patch.object(retriever._vec, "knn_search", return_value=[]):
            hits = retriever.search(
                "fallback keyword", limit=5, embedding=[0.1] * _EMBED_DIM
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
                "hybrid search", limit=5, embedding=[0.1] * _EMBED_DIM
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
        assert r._fts._recency_days == 7.0

    def test_custom_values(self) -> None:
        """MemoryRetriever stores custom fts_limit, rrf_k, recency_days."""
        r = MemoryRetriever(
            fts_limit=10, rrf_k=30, recency_days=3.0, db_config=MIN_DB_CONFIG
        )
        assert r._fts._fts_limit == 10
        assert r._rrf_k == 30
        assert r._fts._recency_days == 3.0


# ── fts_fallback_count counter ────────────────────────────────────────────────


class TestHybridRetrieverFallbackCount:
    def test_counter_starts_at_zero(self) -> None:
        r = MemoryRetriever(db_config=MIN_DB_CONFIG)
        assert r.fts_fallback_count == 0

    def test_counter_increments_on_embedding_none(
        self, retriever: MemoryRetriever, db_conn: sqlite3.Connection
    ) -> None:
        _insert(db_conn, event_id="id-1", content="test keyword")
        hits = retriever.search("test keyword", limit=5, embedding=None)
        assert len(hits) >= 1
        assert retriever.fts_fallback_count == 1

    def test_counter_increments_on_vec_empty(
        self, retriever: MemoryRetriever, db_conn: sqlite3.Connection
    ) -> None:
        _insert(db_conn, event_id="id-1", content="test keyword")
        with patch.object(retriever._vec, "knn_search", return_value=[]):
            hits = retriever.search(
                "test keyword", limit=5, embedding=[0.1] * _EMBED_DIM
            )
        assert len(hits) >= 1
        assert retriever.fts_fallback_count == 1

    def test_counter_increments_multiple_times(
        self, retriever: MemoryRetriever, db_conn: sqlite3.Connection
    ) -> None:
        _insert(db_conn, event_id="id-1", content="test keyword")
        with patch.object(retriever._vec, "knn_search", return_value=[]):
            retriever.search("test keyword", limit=5, embedding=[0.1] * _EMBED_DIM)
        assert retriever.fts_fallback_count == 1

        with patch.object(retriever._vec, "knn_search", return_value=[]):
            retriever.search("test keyword", limit=5, embedding=[0.1] * _EMBED_DIM)
        assert retriever.fts_fallback_count == 2

    def test_counter_not_incremented_when_hybrid_works(
        self, retriever: MemoryRetriever, db_conn: sqlite3.Connection
    ) -> None:
        _insert(db_conn, event_id="id-1", content="test keyword")
        vec_hit = _make_hit("vec-entry", score=0.9)

        with patch.object(retriever._vec, "knn_search", return_value=[vec_hit]):
            hits = retriever.search(
                "test keyword", limit=5, embedding=[0.1] * _EMBED_DIM
            )

        assert len(hits) > 0
        assert retriever.fts_fallback_count == 0

    def test_last_retrieval_mode_set_to_fts_only_on_embedding_none(
        self, retriever: MemoryRetriever, db_conn: sqlite3.Connection
    ) -> None:
        _insert(db_conn, event_id="id-1", content="test keyword")
        retriever.search("test keyword", limit=5, embedding=None)
        assert retriever.last_retrieval_mode == "fts_only"

    def test_last_retrieval_mode_set_to_fts_only_on_vec_empty(
        self, retriever: MemoryRetriever, db_conn: sqlite3.Connection
    ) -> None:
        _insert(db_conn, event_id="id-1", content="test keyword")
        with patch.object(retriever._vec, "knn_search", return_value=[]):
            retriever.search("test keyword", limit=5, embedding=[0.1] * _EMBED_DIM)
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
                "fallback keyword", limit=5, embedding=[0.1] * _EMBED_DIM
            )

        assert "fts-fallback" in [h.event.event_id for h in hits]
        assert retriever.last_retrieval_mode == "fts_only"
        assert retriever.fts_fallback_count == 1


# ── Hard repository and branch filters ────────────────────────────────────────


class TestRepositoryScope:
    """Recall is bounded by the repository identities; the branch only affects ranking."""

    def test_excludes_another_repository_on_any_branch(
        self, retriever: MemoryRetriever, db_conn: sqlite3.Connection
    ) -> None:
        _insert(
            db_conn,
            event_id="other-repo",
            repository="other",
            branch="feat/a",
            content="scope keyword",
        )
        with patch.object(retriever._vec, "knn_search", return_value=[]):
            hits = retriever.search(
                "scope",
                embedding=[0.1] * _EMBED_DIM,
                repo="llmagent",
                branch="feat/a",
            )
        assert hits == []

    def test_returns_another_branch_below_the_same_branch(
        self, retriever: MemoryRetriever, db_conn: sqlite3.Connection
    ) -> None:
        for event_id, branch, content in (
            ("other", "feat/b", "scope keyword."),
            ("same", "feat/a", "scope keyword!"),
        ):
            _insert(
                db_conn,
                event_id=event_id,
                repository="llmagent",
                branch=branch,
                content=content,
            )
        hits = retriever.search("scope keyword", repo="llmagent", branch="feat/a")
        assert [h.event.event_id for h in hits] == ["same", "other"]

    def test_unscoped_rows_are_recalled_only_when_asked_for(
        self, retriever: MemoryRetriever, db_conn: sqlite3.Connection
    ) -> None:
        _insert(db_conn, event_id="unscoped", content="scope keyword")

        with_unscoped = retriever.search(
            "scope", repo="llmagent", extra_repos=("path:/x", "")
        )
        without = retriever.search("scope", repo="llmagent", extra_repos=("path:/x",))

        assert [h.event.event_id for h in with_unscoped] == ["unscoped"]
        assert without == []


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
        hits = retriever.search("mapper keyword")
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


# ── Vector fallback classification and mode labeling ──────────────────────────


@pytest.fixture()
def db_conn_broken_vec() -> Generator[sqlite3.Connection]:
    """A Vector table without the columns the KNN statement reads: a broken query, not a
    missing capability, so the error must reach the caller."""
    conn = sqlite3.connect(":memory:")
    conn.executescript(_no_vec_ddl(build_session_schema_sql(_EMBED_DIM)))
    conn.execute(
        "CREATE TABLE episodic_events_vec (event_id TEXT PRIMARY KEY, embedding BLOB)"
    )
    conn.commit()
    yield conn
    conn.close()


@pytest.fixture()
def retriever_broken_vec(
    db_conn_broken_vec: sqlite3.Connection,
) -> Generator[MemoryRetriever]:
    fake = _FakeSQLiteHelper(db_conn_broken_vec)
    with patch("agent.memory.retriever.SQLiteHelper", return_value=fake):
        yield MemoryRetriever(db_config=MIN_DB_CONFIG)


@pytest.fixture()
def db_conn_vector_mode_disabled() -> Generator[sqlite3.Connection]:
    """The schema built with vector_enabled=False: no Vector table exists to read."""
    conn = sqlite3.connect(":memory:")
    conn.executescript(
        _plain_ddl(build_session_schema_sql(_EMBED_DIM, vector_enabled=False))
    )
    conn.commit()
    yield conn
    conn.close()


@pytest.fixture()
def retriever_vector_mode_disabled(
    db_conn_vector_mode_disabled: sqlite3.Connection,
) -> Generator[MemoryRetriever]:
    fake = _FakeSQLiteHelper(db_conn_vector_mode_disabled)
    cfg = replace(MIN_DB_CONFIG, session_vector_enabled=False)
    with patch("agent.memory.retriever.SQLiteHelper", return_value=fake):
        yield MemoryRetriever(db_config=cfg)


class TestVectorFallbackClassification:
    """Only a missing capability degrades to FTS-only; a broken query propagates."""

    def test_non_capability_vector_error_propagates(
        self,
        retriever_broken_vec: MemoryRetriever,
        db_conn_broken_vec: sqlite3.Connection,
    ) -> None:
        _insert(
            db_conn_broken_vec, event_id="broken-vec", content="fallback keyword abc"
        )
        with pytest.raises(sqlite3.OperationalError, match="no such column"):
            retriever_broken_vec.search(
                "fallback keyword", limit=5, embedding=[0.1] * _EMBED_DIM
            )
        assert retriever_broken_vec.fts_fallback_count == 0

    def test_vector_mode_disabled_skips_the_vector_read(
        self,
        retriever_vector_mode_disabled: MemoryRetriever,
        db_conn_vector_mode_disabled: sqlite3.Connection,
    ) -> None:
        _insert(
            db_conn_vector_mode_disabled,
            event_id="mode-off",
            content="fallback keyword ghi",
        )
        hits = retriever_vector_mode_disabled.search(
            "fallback keyword", limit=5, embedding=[0.1] * _EMBED_DIM
        )
        assert [h.event.event_id for h in hits] == ["mode-off"]
        assert retriever_vector_mode_disabled.last_retrieval_mode == "fts_only"
        assert retriever_vector_mode_disabled.fts_fallback_count == 1


class TestScoreModeLabeling:
    """last_retrieval_mode tells which score shape the returned hits carry."""

    def test_same_query_distinguishes_fts_only_and_hybrid(
        self, retriever: MemoryRetriever, db_conn: sqlite3.Connection
    ) -> None:
        _insert(db_conn, event_id="score-case", content="score comparability keyword")
        vec_hit = EpisodicHit(event=_make_event(event_id="vec-hit"), score=0.9)
        with patch.object(retriever._vec, "knn_search", return_value=[vec_hit]):
            hybrid_hits = retriever.search(
                "score comparability", limit=5, embedding=[0.1] * _EMBED_DIM
            )
        assert retriever.last_retrieval_mode == "hybrid"
        assert any(h.event.event_id == "vec-hit" for h in hybrid_hits)
        fts_hits = retriever.search("score comparability", limit=5, embedding=None)
        assert retriever.last_retrieval_mode == "fts_only"
        assert [h.event.event_id for h in fts_hits] == ["score-case"]


@pytest.mark.parametrize(("limit", "bound"), [(5, 5), (50, 50), (5000, 4096)])
def test_knn_bound_is_capped(
    limit: int, bound: int, caplog: pytest.LogCaptureFixture
) -> None:
    calls: list[tuple] = []

    class _Recording:
        def open(self, **_: object) -> _Recording:
            return self

        def __enter__(self) -> _Recording:
            return self

        def __exit__(self, *_: object) -> None:
            pass

        def fetchall(self, sql: str, params: tuple) -> list:
            calls.append(params)
            return []

    with patch(
        "agent.memory.retriever.SQLiteHelper", side_effect=lambda *a, **k: _Recording()
    ):
        VectorRetriever(db_config=MIN_DB_CONFIG).knn_search(
            [0.1] * get_embedding_dims(), limit
        )

    assert calls[0][1] == bound
    assert ("truncated" in caplog.text) is (limit > 4096)


def _hit(event_id: str, content: str, event_type: EventType) -> EpisodicHit:
    return EpisodicHit(
        event=EpisodicEvent(event_id=event_id, event_type=event_type, content=content),
        score=1.0,
    )


def test_identical_content_takes_one_slot_across_both_lists() -> None:
    lexical = [
        _hit("a", "same  fact", EventType.FAILURE),
        _hit("b", "other fact", EventType.FAILURE),
    ]
    vector = [
        _hit("c", "same fact", EventType.RESOLUTION),
        _hit("d", "third fact", EventType.FAILURE),
    ]
    retriever = HybridRetriever(db_config=MIN_DB_CONFIG)
    with (
        patch.object(retriever._fts, "search", return_value=lexical),
        patch.object(retriever._vec, "knn_search", return_value=vector),
    ):
        found = retriever.search("fact", limit=3, embedding=[0.1])
        neighbours = retriever.knn_search([0.1], 3)

    assert sorted(" ".join(h.event.content.split()) for h in found) == [
        "other fact",
        "same fact",
        "third fact",
    ]
    assert neighbours == vector


def _scored(event_id: str, score: float, **kwargs: Any) -> EpisodicHit:
    event = EpisodicEvent(
        event_id=event_id,
        event_type=EventType.WORK_RESULT,
        content=f"content of {event_id}",
        **kwargs,
    )
    return EpisodicHit(event=event, score=score)


@pytest.mark.parametrize(
    ("floor", "expected"), [(1.0, {"near"}), (0.0, {"near", "far"})]
)
def test_vector_floor_drops_far_hits_from_search_only(
    floor: float, expected: set[str]
) -> None:
    vector = [_scored("near", -0.8), _scored("far", -1.2)]
    retriever = HybridRetriever(db_config=MIN_DB_CONFIG, vector_max_distance=floor)
    with (
        patch.object(retriever._fts, "search", return_value=[]),
        patch.object(retriever._vec, "knn_search", return_value=vector),
    ):
        found = retriever.search("query", embedding=[0.1])
        neighbours = retriever.knn_search([0.1], 5)

    assert {h.event.event_id for h in found} == expected
    assert neighbours == vector


def test_an_all_filtered_vector_result_is_not_a_fallback() -> None:
    retriever = HybridRetriever(db_config=MIN_DB_CONFIG, vector_max_distance=1.0)
    with (
        patch.object(retriever._fts, "search", return_value=[]),
        patch.object(retriever._vec, "knn_search", return_value=[_scored("far", -1.2)]),
    ):
        assert retriever.search("query", embedding=[0.1]) == []

    assert retriever.last_retrieval_mode == "hybrid"
    assert retriever.fts_fallback_count == 0


def test_event_factors_reorder_the_merged_hits() -> None:
    vector = [
        _scored("open", -0.1),
        _scored(
            "resolved",
            -0.2,
            resolution_state=ResolutionState.RESOLVED,
            recurrence=4,
        ),
    ]
    retriever = HybridRetriever(db_config=MIN_DB_CONFIG)
    with (
        patch.object(retriever._fts, "search", return_value=[]),
        patch.object(retriever._vec, "knn_search", return_value=vector),
    ):
        found = retriever.search("query", embedding=[0.1])

    assert [h.event.event_id for h in found] == ["resolved", "open"]


def test_rank_fusion_order_survives_full_boosts_on_a_far_lower_hit() -> None:
    boosted = _scored(
        "boosted",
        -0.9,
        resolution_state=ResolutionState.RESOLVED,
        recurrence=4,
        event_time=_recent_time(),
    )
    vector = [_scored(f"plain-{i}", -0.1 * i) for i in range(1, 6)] + [boosted]
    retriever = HybridRetriever(db_config=MIN_DB_CONFIG)
    with (
        patch.object(retriever._fts, "search", return_value=[]),
        patch.object(retriever._vec, "knn_search", return_value=vector),
    ):
        found = retriever.search("query", embedding=[0.1])

    assert found[0].event.event_id == "plain-1"
