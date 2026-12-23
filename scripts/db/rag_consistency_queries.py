#!/usr/bin/env python3
"""scripts/db/rag_consistency_queries.py — read-only SQL probes for RAG index consistency.

Probe layer for db/rag_consistency.py. This module owns every query the consistency
report is built from:
  _collect_basic_counts / _collect_document_checks: table-level row and orphan counts
  _safe_url_count_query / _collect_url_counts_and_mismatches: per-URL chunk/vec/fts counts
  _query_ids_or_none / _query_pairs: top-10 identifier readers
  _collect_affected_identifiers: the affected-identifier set for each consistency rule
  _check_read_smoke_test: one COUNT(*) read per required RAG table
  _check_fk_consistency / _check_embedding_dimension / _check_schema_recognition: the
  fatal-class probes added for
  _check_stored_vector_elements / _observed_dimensions: the stored-vector element scan and
  the observed dimensions of the length-mismatch sample
"""

import dataclasses
import sqlite3

from shared.schema_fingerprint import assert_matches
from shared.vector_validation import VectorFault, blob_violation

from db.helper import SQLiteHelper
from db.schema_sql import canonical_ddl

# Outcomes of the schema-recognition probe.
SCHEMA_OK = "ok"
SCHEMA_UNKNOWN = "unknown"  # no documents table: not a rag database
SCHEMA_DRIFT = "drift"  # fingerprint deviation detected


@dataclasses.dataclass(frozen=True)
class BasicCounts:
    """Table-level row and orphan counts; the defaults stand for "not collected"."""

    chunks: int = 0
    fts: int = 0
    vec: int = 0
    orphan_vec_count: int = 0
    fts_gap: int = 0
    fts_orphan_count: int = 0


@dataclasses.dataclass(frozen=True)
class AffectedIdentifiers:
    """Affected identifiers per consistency rule; None means none found or not collected."""

    affected_chunk_ids: tuple[int, ...] | None = None
    affected_doc_ids: tuple[int, ...] | None = None
    affected_orphan_chunk_ids: tuple[int, ...] | None = None
    affected_orphan_urls: tuple[str, ...] | None = None
    affected_docs_without_chunks: tuple[int, ...] | None = None
    affected_chunks_without_vec: tuple[int, ...] | None = None
    affected_duplicate_chunk_indices: tuple[tuple[int, int], ...] | None = None
    affected_url_mismatches: tuple[str, ...] | None = None


def _collect_basic_counts(db: SQLiteHelper) -> BasicCounts:
    """Return the table-level row and orphan counts."""
    chunks = db.execute("SELECT COUNT(*) FROM chunks").fetchone()[0]
    fts = db.execute("SELECT COUNT(*) FROM chunks_fts_docsize").fetchone()[0]
    vec = db.execute("SELECT COUNT(*) FROM chunks_vec").fetchone()[0]
    orphan_vec_count = db.execute(
        "SELECT COUNT(*) FROM chunks_vec WHERE chunk_id NOT IN (SELECT chunk_id FROM chunks)"
    ).fetchone()[0]
    fts_gap = max(0, chunks - fts)
    fts_orphan_count = max(0, fts - chunks)
    return BasicCounts(
        chunks=chunks,
        fts=fts,
        vec=vec,
        orphan_vec_count=orphan_vec_count,
        fts_gap=fts_gap,
        fts_orphan_count=fts_orphan_count,
    )


def _collect_document_checks(db: SQLiteHelper) -> tuple[int, int, int]:
    """Return (docs_without_chunks, chunks_without_vec, duplicate_chunk_index_count)."""
    docs_without_chunks = db.execute(
        "SELECT COUNT(*) FROM documents WHERE doc_id NOT IN (SELECT DISTINCT doc_id FROM chunks)"
    ).fetchone()[0]
    chunks_without_vec = db.execute(
        "SELECT COUNT(*) FROM chunks WHERE chunk_id NOT IN (SELECT chunk_id FROM chunks_vec)"
    ).fetchone()[0]
    dup_chunk_indices = db.execute(
        "SELECT doc_id, chunk_index FROM chunks"
        " GROUP BY doc_id, chunk_index HAVING COUNT(*) > 1"
    ).fetchall()
    duplicate_chunk_index_count = len(dup_chunk_indices)
    return docs_without_chunks, chunks_without_vec, duplicate_chunk_index_count


def _safe_url_count_query(db: SQLiteHelper, sql: str) -> tuple[dict[str, int], bool]:
    """Run a (url, count) query; return (counts, verified).

    A failed query returns ({}, False): an empty mapping from a probe that could not run
    is not a clean result, so the caller records the probe as unverified.
    """
    try:
        rows = db.execute(sql).fetchall()
        return dict(rows), True
    except sqlite3.Error:
        return {}, False


def _collect_url_counts_and_mismatches(
    db: SQLiteHelper,
) -> tuple[dict[str, dict[str, int]], tuple[str, ...]]:
    """Return (URL-level mismatch map, names of the probes that could not run).

    The map is keyed by URL with chunk/vec/fts counts and is built only from the
    probes that ran; an unverified probe is reported by name so it never reads as clean.
    """
    url_chunk_counts, chunk_ok = _safe_url_count_query(
        db,
        "SELECT d.url, COUNT(c.chunk_id) FROM documents d"
        " LEFT JOIN chunks c ON d.doc_id = c.doc_id"
        " GROUP BY d.url",
    )
    url_vec_counts, vec_ok = _safe_url_count_query(
        db,
        "SELECT d.url, COUNT(cv.chunk_id) FROM documents d"
        " LEFT JOIN chunks c ON d.doc_id = c.doc_id"
        " LEFT JOIN chunks_vec cv ON c.chunk_id = cv.chunk_id"
        " GROUP BY d.url",
    )
    url_fts_counts, fts_ok = _safe_url_count_query(
        db,
        "SELECT d.url, COUNT(cf.rowid) FROM documents d"
        " LEFT JOIN chunks c ON d.doc_id = c.doc_id"
        " LEFT JOIN chunks_fts cf ON c.chunk_id = cf.rowid"
        " GROUP BY d.url",
    )

    probes = (
        ("chunk_url_counts", "chunk_count", url_chunk_counts, chunk_ok),
        ("vec_url_counts", "vec_count", url_vec_counts, vec_ok),
        ("fts_url_counts", "fts_count", url_fts_counts, fts_ok),
    )
    unverified = tuple(name for name, _, _, ok in probes if not ok)
    verified = [(key, counts) for _, key, counts, ok in probes if ok]

    url_level_mismatches: dict[str, dict[str, int]] = {}
    all_urls: set[str] = set()
    for _, counts in verified:
        all_urls |= set(counts)
    for url in all_urls:
        per_probe = {key: counts.get(url, 0) for key, counts in verified}
        if len(set(per_probe.values())) > 1:
            url_level_mismatches[url] = per_probe
    return url_level_mismatches, unverified


def _query_ids_or_none[T](db: SQLiteHelper, sql: str) -> tuple[T, ...] | None:
    """Return the first column of a top-10 identifier query, or None when it finds no rows.

    An empty result means the issue does not exist, so callers never receive an empty tuple.
    """
    return tuple(row[0] for row in db.execute(sql).fetchall()) or None


def _query_pairs(db: SQLiteHelper, sql: str) -> tuple[tuple[int, int], ...]:
    """Return the first two columns of a top-10 identifier query."""
    return tuple((row[0], row[1]) for row in db.execute(sql).fetchall())


def _collect_affected_identifiers(
    db: SQLiteHelper,
    *,
    docs_without_chunks: int,
    chunks_without_vec: int,
    duplicate_chunk_index_count: int,
    url_level_mismatches: dict[str, dict[str, int]],
) -> AffectedIdentifiers:
    """Collect affected identifiers for each issue type (read-only; top 10 each).

    Every query reports None when it finds no rows, so an absent issue has one
    representation regardless of which guard skipped its query. The guarded
    queries only run when a count already says the issue exists.
    """
    affected_chunk_ids: tuple[int, ...] | None = _query_ids_or_none(
        db,
        "SELECT chunk_id FROM chunks EXCEPT SELECT id FROM chunks_fts_docsize LIMIT 10",
    )
    affected_doc_ids: tuple[int, ...] | None = _query_ids_or_none(
        db,
        "SELECT c.doc_id FROM chunks c "
        "WHERE c.chunk_id IN (SELECT chunk_id FROM chunks EXCEPT SELECT id FROM chunks_fts_docsize) "
        "ORDER BY c.doc_id LIMIT 10",
    )
    affected_orphan_chunk_ids: tuple[int, ...] | None = _query_ids_or_none(
        db,
        "SELECT chunk_id FROM chunks_vec EXCEPT SELECT chunk_id FROM chunks LIMIT 10",
    )
    affected_orphan_urls: tuple[str, ...] | None = _query_ids_or_none(
        db,
        "SELECT DISTINCT d.url FROM chunks_vec cv "
        "JOIN chunks c ON cv.chunk_id = c.chunk_id "
        "JOIN documents d ON c.doc_id = d.doc_id "
        "WHERE cv.chunk_id NOT IN (SELECT chunk_id FROM chunks) "
        "ORDER BY d.url LIMIT 10",
    )
    affected_docs_without_chunks: tuple[int, ...] | None = (
        _query_ids_or_none(
            db,
            "SELECT doc_id FROM documents WHERE doc_id NOT IN (SELECT DISTINCT doc_id FROM chunks)"
            " ORDER BY doc_id LIMIT 10",
        )
        if docs_without_chunks > 0
        else None
    )
    affected_chunks_without_vec: tuple[int, ...] | None = (
        _query_ids_or_none(
            db,
            "SELECT chunk_id FROM chunks WHERE chunk_id NOT IN (SELECT chunk_id FROM chunks_vec)"
            " ORDER BY chunk_id LIMIT 10",
        )
        if chunks_without_vec > 0
        else None
    )
    affected_duplicate_chunk_indices: tuple[tuple[int, int], ...] | None = (
        (
            _query_pairs(
                db,
                "SELECT doc_id, chunk_index FROM chunks"
                " GROUP BY doc_id, chunk_index HAVING COUNT(*) > 1"
                " ORDER BY doc_id, chunk_index LIMIT 10",
            )
            or None
        )
        if duplicate_chunk_index_count > 0
        else None
    )
    affected_url_mismatches: tuple[str, ...] | None = (
        tuple(list(url_level_mismatches.keys())[:5]) if url_level_mismatches else None
    )

    return AffectedIdentifiers(
        affected_chunk_ids=affected_chunk_ids,
        affected_doc_ids=affected_doc_ids,
        affected_orphan_chunk_ids=affected_orphan_chunk_ids,
        affected_orphan_urls=affected_orphan_urls,
        affected_docs_without_chunks=affected_docs_without_chunks,
        affected_chunks_without_vec=affected_chunks_without_vec,
        affected_duplicate_chunk_indices=affected_duplicate_chunk_indices,
        affected_url_mismatches=affected_url_mismatches,
    )


def _check_read_smoke_test(db: SQLiteHelper) -> bool:
    """Verify each required RAG table can be read without raising."""
    required_tables = [
        "documents",
        "chunks",
        "chunks_fts_docsize",
        "chunks_vec",
    ]
    for table in required_tables:
        try:
            db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()  # nosec B608 — table names are hardcoded constants from required_tables, not user-controlled
        except sqlite3.Error:
            return False
    return True


def _check_fk_consistency(db: SQLiteHelper) -> int:
    """Return the number of chunk rows whose doc_id has no matching documents row.

    0 means the chunks->documents foreign key is intact. Lets sqlite3.Error
    propagate so check_rag_consistency records a missing-table read as a
    diagnostic error (caught by the schema-recognition check).
    """
    count: int = db.execute(
        "SELECT COUNT(*) FROM chunks WHERE doc_id NOT IN (SELECT doc_id FROM documents)"
    ).fetchone()[0]
    return count


def _check_embedding_dimension(
    db: SQLiteHelper, expected_dims: int
) -> tuple[int, tuple[int, ...]]:
    """Return (mismatching row count, up to 10 sample chunk_ids) over every vector row.

    A vec0 vector is stored as float32, so a row is valid when its byte length equals
    `expected_dims * 4`; a NULL or differently sized embedding is a mismatch. One statement
    counts all rows (window count) and samples the first ten ids. An empty chunks_vec has
    nothing to contradict the config and returns (0, ()).
    """
    rows = db.execute(
        "SELECT chunk_id, COUNT(*) OVER () FROM chunks_vec"
        " WHERE length(embedding) IS NOT ? ORDER BY chunk_id LIMIT 10",
        (expected_dims * 4,),
    ).fetchall()
    if not rows:
        return 0, ()
    return int(rows[0][1]), tuple(int(row[0]) for row in rows)


_VECTOR_SCAN_BATCH = 256
_SAMPLE_LIMIT = 10


def _observed_dimensions(
    db: SQLiteHelper, chunk_ids: tuple[int, ...]
) -> tuple[int | None, ...]:
    """Return the observed element count of each sampled row (None for NULL).

    Only the sampled ids are queried; the result aligns with `chunk_ids`.
    """
    if not chunk_ids:
        return ()
    placeholders = ",".join("?" * len(chunk_ids))
    rows = db.execute(
        "SELECT chunk_id, length(embedding) FROM chunks_vec"  # nosec B608 — placeholders only
        f" WHERE chunk_id IN ({placeholders})",
        chunk_ids,
    ).fetchall()
    sizes = {int(row[0]): row[1] for row in rows}
    return tuple(
        None if sizes.get(chunk_id) is None else int(sizes[chunk_id]) // 4
        for chunk_id in chunk_ids
    )


def _check_stored_vector_elements(
    db: SQLiteHelper, expected_dims: int
) -> tuple[int, tuple[int, ...]]:
    """Return (rows holding non-finite elements, up to 10 sample chunk_ids).

    SQL cannot decide the finiteness of a float32 BLOB, so every stored row is read by
    cursor in batches and checked through the shared contract. Only rows of the right
    length are counted here: a NULL or wrongly sized embedding is already counted by
    `_check_embedding_dimension`, so no row is counted twice. Blobs are never kept.
    """
    cursor = db.execute("SELECT chunk_id, embedding FROM chunks_vec ORDER BY chunk_id")
    count = 0
    sample: list[int] = []
    while rows := cursor.fetchmany(_VECTOR_SCAN_BATCH):
        for chunk_id, blob in rows:
            violation = blob_violation(blob, expected_dims)
            if violation is None or violation.fault is not VectorFault.NON_FINITE:
                continue
            count += 1
            if len(sample) < _SAMPLE_LIMIT:
                sample.append(int(chunk_id))
    return count, tuple(sample)


def _check_schema_recognition(db: SQLiteHelper) -> str:
    """Recognise the rag schema by canonical fingerprint, not by table names.

    A database without the ``documents`` table is not a rag database: it stays
    the unrecognised-schema fatal class (return ``unknown``). Once ``documents`` is
    present, the shared fingerprint compares every table shape against
    the canonical rag DDL; a deviation returns ``drift`` (the archive-and-recreate
    refusal is caught here, so drift is a structured result and a probe that could
    not run stays a ``sqlite3.Error`` for the caller). FTS5/vec virtual tables (``chunks_fts``, ``chunks_vec``) are
    required by name only and their shadows are excluded (UNK-01).
    """
    present = db.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='documents'"
    ).fetchone()
    if present is None:
        return SCHEMA_UNKNOWN
    conn = db.conn
    if conn is None:
        raise RuntimeError("rag_consistency_queries: database connection is not open")
    try:
        assert_matches(conn, canonical_ddl("rag"), label="rag.sqlite")
    except RuntimeError:
        return SCHEMA_DRIFT
    return SCHEMA_OK
