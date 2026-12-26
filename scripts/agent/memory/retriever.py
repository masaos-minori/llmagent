#!/usr/bin/env python3
"""scripts/agent/memory/retriever.py

FTS5-based canonical event search with relevance / recency / resolution / recurrence scoring.
Phase 2: optional KNN search via episodic_events_vec + RRF merge.

Classes:
  FtsRetriever     — FTS5 BM25 search + rescoring
  VectorRetriever  — KNN search on episodic_events_vec; knn_search() is the public API
  HybridRetriever  — composes both; primary external interface

See scoring.py for scoring formula details.
"""

from __future__ import annotations

import logging
import sqlite3
from dataclasses import replace

from db.config import DbConfig
from db.helper import SQLiteHelper
from shared.memory_defaults import (
    MEMORY_FTS_LIMIT,
    MEMORY_RECENCY_DAYS,
    MEMORY_RRF_K,
    MEMORY_VECTOR_MAX_DISTANCE,
)

from agent.memory.fts_text import query_terms
from agent.memory.mapper import _floats_to_blob, row_to_event, superseded_condition
from agent.memory.models import EpisodicHit
from agent.memory.scoring import event_factors, score

# RRF constant
RRF_K = MEMORY_RRF_K

_CANONICAL_FTS_COLUMNS = ("content", "summary")


# The largest k a vec0 KNN query accepts.
_VEC_MAX_K = 4096


def build_fts_query(text: str) -> str:
    """Build FTS5 MATCH query with token quoting to escape reserved terms.

    All tokens are double-quoted to escape AND/OR/NOT/NEAR as literals.
    Tokens are matched against the canonical event columns, so the query is scoped to content and
    summary; the canonical FTS table has no tags column. The user text is treated as data, so a token
    that reads as FTS5 syntax cannot change the query structure.
    """
    tokens = query_terms(text)
    if not tokens:
        return '""'
    clauses = [
        f'{column}:"{token}"' for token in tokens for column in _CANONICAL_FTS_COLUMNS
    ]
    return " OR ".join(clauses)


def rrf_merge(
    hit_lists: list[list[EpisodicHit]],
    k: int = RRF_K,
) -> list[EpisodicHit]:
    """Reciprocal Rank Fusion: merge multiple ranked hit lists by rank position.

    Each list contributes 1/(k + rank) to the event_id's final RRF score.
    The canonical hit is frozen, so the score is carried by a new instance rather than assigned in
    place. Returns a deduplicated list sorted by descending RRF score.
    """
    rrf_scores: dict[str, float] = {}
    by_id: dict[str, EpisodicHit] = {}
    for lst in hit_lists:
        for rank, hit in enumerate(lst):
            event_id = hit.event.event_id
            rrf_scores[event_id] = rrf_scores.get(event_id, 0.0) + 1.0 / (k + rank + 1)
            by_id[event_id] = hit
    ordered = sorted(by_id.items(), key=lambda item: rrf_scores[item[0]], reverse=True)
    return [replace(hit, score=rrf_scores[event_id]) for event_id, hit in ordered]


logger = logging.getLogger(__name__)

# Maximum number of raw FTS5 candidates before rescoring
_FTS_CANDIDATE_LIMIT = MEMORY_FTS_LIMIT
# A full-text hit below this share of the best hit's relevance is dropped.
_FTS_RELEVANCE_FLOOR_RATIO = 0.2


# Hard repository filter and current-session exclusion clauses. The repository filter compares
# the caller's values with the row exactly, so an empty value matches only rows that also carry
# an empty value instead of matching every row.


def _build_exclusion(session_id: int | None) -> str:
    """Build the current-session exclusion clause; no clause when the caller has no session.

    A row without a session is not the current session, so it stays in the result set.
    """
    if session_id is None:
        return ""
    return "AND (m.session_id IS NULL OR m.session_id != ?)"


def _repo_filter(repositories: tuple[str, ...]) -> str:
    """Build the recall clause over the repository identities."""
    return f"AND m.repository IN ({','.join('?' * len(repositories))})"


def _build_query_params(
    repo: str,
    session_id: int | None = None,
    extra_repos: tuple[str, ...] = (),
) -> tuple[list[object], str, str]:
    """Build the scope query params, the repository filter, and the exclusion clause.

    Returns (params, repo_filter_sql, exclusion_sql). Rows of `repo` and of `extra_repos`
    are recalled; the branch never filters.
    Param order matches SQL clause order: repositories, [session].
    """
    exclusion = _build_exclusion(session_id)
    repositories = (repo, *extra_repos)

    params: list[object] = [*repositories]
    if exclusion:
        params.append(session_id)
    return params, _repo_filter(repositories), exclusion


def _missing_vector_capability(exc: sqlite3.OperationalError) -> bool:
    """True when the error says the Vector capability itself is absent.

    The two shapes that mean the extension or its table is not installed are
    "no such table: episodic_events_vec" and "no such module: vec0". Every other
    `OperationalError` is a query-integrity failure and must reach the caller.
    """
    message = str(exc)
    return (
        "no such table: episodic_events_vec" in message
        or "no such module: vec0" in message
    )


def _drop_weak_matches(rows: list) -> list:
    """Drop the rows whose BM25 relevance is far below the best row of the same query.

    The query joins its terms with OR, so a row can match on one incidental token.
    """
    best = max((-float(row["bm25_rank"]) for row in rows), default=0.0)
    if best <= 0:
        return rows
    floor = best * _FTS_RELEVANCE_FLOOR_RATIO
    return [row for row in rows if -float(row["bm25_rank"]) >= floor]


def _unique_content(hits: list[EpisodicHit]) -> list[EpisodicHit]:
    """Keep the first, highest-ranked hit of each content, ignoring white-space differences."""
    seen: set[str] = set()
    unique: list[EpisodicHit] = []
    for hit in hits:
        key = " ".join(hit.event.content.split())
        if key not in seen:
            seen.add(key)
            unique.append(hit)
    return unique


class FtsRetriever:
    """FTS5 BM25 search with relevance / recency / resolution / recurrence rescoring."""

    def __init__(
        self,
        *,
        fts_limit: int = _FTS_CANDIDATE_LIMIT,
        recency_days: float = MEMORY_RECENCY_DAYS,
        db_config: DbConfig,
    ) -> None:
        """Initialize FTS5 search with configurable candidate limit and recency window."""
        self._db_config = db_config
        self._fts_limit = fts_limit
        self._recency_days = recency_days

    @property
    def candidate_limit(self) -> int:
        """Return the candidate limit for hybrid search."""
        return self._fts_limit

    def search(
        self,
        query: str,
        limit: int = 10,
        repo: str = "",
        branch: str = "",
        session_id: int | None = None,
        extra_repos: tuple[str, ...] = (),
    ) -> list[EpisodicHit]:
        """FTS5 BM25 search; returns [] on error or empty query."""
        fts_query = build_fts_query(query)
        if not fts_query or fts_query == '""':
            return []

        sql, params = self._build_search_query(fts_query, repo, session_id, extra_repos)
        hits = self._fetch_hits(sql, tuple(params), query, repo, branch)
        hits.sort(key=lambda h: h.score, reverse=True)
        return _unique_content(hits)[:limit]

    def _build_search_query(
        self,
        fts_query: str,
        repo: str,
        session_id: int | None,
        extra_repos: tuple[str, ...],
    ) -> tuple[str, list[object]]:
        """Build FTS5 search SQL and parameter tuple for the canonical event table."""
        scope, repo_filter, exclusion = _build_query_params(
            repo, session_id, extra_repos
        )

        sql = f"""
            SELECT m.*, f.rank AS bm25_rank
            FROM episodic_events_fts f
            JOIN episodic_events m ON m.event_id = f.event_id
            WHERE episodic_events_fts MATCH ?
            {repo_filter}
            {exclusion}
            AND NOT {superseded_condition("m")}
            ORDER BY f.rank
            LIMIT ?
        """  # nosec B608 — the clauses are literal strings; all values use ? placeholders

        return sql, [fts_query, *scope, self._fts_limit]

    def _fetch_hits(
        self,
        sql: str,
        params: tuple[object, ...],
        query: str,
        repo: str,
        branch: str = "",
    ) -> list[EpisodicHit]:
        """Execute query and build scored EpisodicHit list."""
        with SQLiteHelper("session", db_config=self._db_config).open(
            row_factory=True
        ) as db:
            rows = db.fetchall(sql, params)

        hits: list[EpisodicHit] = []
        for row in _drop_weak_matches(rows):
            d = dict(row)
            bm25_rank = float(d.pop("bm25_rank", 0.0))
            event = row_to_event(d)
            hit = EpisodicHit(event=event, score=0.0)
            s = score(bm25_rank, hit, repo, self._recency_days, branch, query)
            hits.append(EpisodicHit(event=event, score=s))
        return hits


class VectorRetriever:
    """KNN search on episodic_events_vec using the sqlite-vec extension."""

    def __init__(self, *, db_config: DbConfig) -> None:
        """Initialize KNN search with the typed DB configuration supplied by the owner."""
        self._db_config = db_config

    def knn_search(
        self,
        embedding: list[float],
        limit: int,
        repo: str = "",
        session_id: int | None = None,
        extra_repos: tuple[str, ...] = (),
    ) -> list[EpisodicHit]:
        """KNN search on episodic_events_vec.

        Degraded-mode contract: raises `sqlite3.OperationalError` when the vec table or
        the vec0 module is missing; the retrieval row classifies that cause and degrades
        to FTS-only, while any other `OperationalError` reaches the caller.

        The scope (repository identities, current-session exclusion) is applied as an
        `event_id IN` constraint of the vec0 query, so it filters before the neighbour
        search and out-of-scope vectors never use up the bound. The bound is capped at
        `_VEC_MAX_K`; a larger `limit` is truncated with a warning.
        """
        blob = _floats_to_blob(embedding)
        if limit > _VEC_MAX_K:
            logger.warning(
                "Memory KNN limit %s exceeds %s; truncated", limit, _VEC_MAX_K
            )
        bound = min(limit, _VEC_MAX_K)
        scope, repo_filter, exclusion = _build_query_params(
            repo, session_id, extra_repos
        )
        sql = f"""
            SELECT m.*, mv.distance
            FROM (
                SELECT event_id, distance
                FROM episodic_events_vec
                WHERE embedding MATCH ? AND k = ? AND event_id IN (
                    SELECT m.event_id FROM episodic_events m
                    WHERE 1 = 1
                    {repo_filter}
                    {exclusion}
                    AND NOT {superseded_condition("m")}
                )
            ) mv
            JOIN episodic_events m ON m.event_id = mv.event_id
            ORDER BY mv.distance
        """  # nosec B608 — the clauses are literal strings; all values use ? placeholders
        query_params = (blob, bound, *scope)
        with SQLiteHelper("session", db_config=self._db_config).open(
            row_factory=True
        ) as db:
            rows = db.fetchall(sql, query_params)

        hits: list[EpisodicHit] = []
        for row in rows:
            d = dict(row)
            distance = float(d.pop("distance", 999.0))
            event = row_to_event(d)
            # Negate L2 (Euclidean) distance: the hit score convention is higher-is-better
            # Embeddings are not normalized before insertion, so ranking is magnitude-sensitive.
            hits.append(EpisodicHit(event=event, score=-distance))
        return hits


class HybridRetriever:
    """FTS5 + optional KNN hybrid search with RRF merge.

    Primary external interface. Composes FtsRetriever and VectorRetriever.
    """

    def __init__(
        self,
        *,
        fts_limit: int = _FTS_CANDIDATE_LIMIT,
        rrf_k: int = RRF_K,
        recency_days: float = MEMORY_RECENCY_DAYS,
        vector_max_distance: float = MEMORY_VECTOR_MAX_DISTANCE,
        db_config: DbConfig,
    ) -> None:
        """Initialize hybrid retrieval with FTS and optional vector search backends."""
        self._db_config = db_config
        self._fts = FtsRetriever(
            fts_limit=fts_limit, recency_days=recency_days, db_config=self._db_config
        )
        self._vec = VectorRetriever(db_config=self._db_config)
        self._rrf_k = rrf_k
        self._recency_days = recency_days
        self._vector_max_distance = vector_max_distance
        self.last_retrieval_mode: str = "unknown"
        self.fts_fallback_count: int = 0

    def search(
        self,
        query: str,
        limit: int = 10,
        embedding: list[float] | None = None,
        repo: str = "",
        branch: str = "",
        session_id: int | None = None,
        extra_repos: tuple[str, ...] = (),
    ) -> list[EpisodicHit]:
        """Run FTS5 search (and optionally KNN) and return ranked EpisodicHit list.

        Falls back to FTS-only when embedding is None or the vec table is unavailable.
        When embedding is supplied, merges FTS5 and KNN results via RRF: vector hits
        farther than `vector_max_distance` are dropped first (0 keeps all), and each merged
        score is the rank-fusion score multiplied by one plus the event factors.

        When `session_id` is given, rows whose provenance `session_id` equals it are excluded
        inside the query, before `limit` is applied, so they never consume the result cap;
        rows with no session are kept. `session_id=None` adds no clause. This is the single
        owner of the current-session exclusion: callers pass the id and do not post-filter.
        """

        fts_hits = self._fts.search(query, limit, repo, branch, session_id, extra_repos)
        if embedding is None:
            logger.info("retrieval: fts_only (reason=embedding_disabled_or_none)")
            return self._fts_only(fts_hits)

        if not self._db_config.session_vector_enabled:
            logger.info("retrieval: fts_only (reason=vector_mode_disabled)")
            return self._fts_only(fts_hits)

        try:
            vec_hits = self._vec.knn_search(
                embedding,
                self._fts.candidate_limit,
                repo,
                session_id,
                extra_repos,
            )
        except sqlite3.OperationalError as e:
            if not _missing_vector_capability(e):
                raise
            logger.warning("Vector KNN failed, falling back to FTS-only: %s", e)
            return self._fts_only(fts_hits)

        if not vec_hits:
            logger.info("retrieval: fts_only (reason=vec_returned_empty)")
            return self._fts_only(fts_hits)

        self.last_retrieval_mode = "hybrid"
        # A vector hit's score is its negated distance. Filtering all of them is not a
        # fallback.
        if self._vector_max_distance > 0:
            vec_hits = [h for h in vec_hits if -h.score <= self._vector_max_distance]
        merged = [
            replace(
                hit,
                score=hit.score
                * (1.0 + event_factors(hit, repo, self._recency_days, branch, query)),
            )
            for hit in rrf_merge([fts_hits, _unique_content(vec_hits)], k=self._rrf_k)
        ]
        merged.sort(key=lambda hit: hit.score, reverse=True)
        return _unique_content(merged)[:limit]

    def _fts_only(self, fts_hits: list[EpisodicHit]) -> list[EpisodicHit]:
        """Record an FTS-only retrieval for `/stats` and return its hits."""
        self.last_retrieval_mode = "fts_only"
        self.fts_fallback_count += 1
        return fts_hits

    def knn_search(
        self,
        embedding: list[float],
        limit: int,
        repo: str = "",
    ) -> list[EpisodicHit]:
        """KNN search used by the canonical ingestion path.

        Returns no neighbors when the vector mode is disabled or the vector capability is
        missing, as `search()` degrades; every other `OperationalError` propagates.
        """
        if not self._db_config.session_vector_enabled:
            return []
        try:
            return self._vec.knn_search(embedding, limit, repo)
        except sqlite3.OperationalError as e:
            if not _missing_vector_capability(e):
                raise
            return []
