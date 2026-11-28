#!/usr/bin/env python3
"""tests/mcp_servers/mdq/test_mdq_stale_detection.py

Unit and behavior coverage for the shared stale-state vocabulary
(`STALE_STATES`/`classify_stale_state`), the `is_stale()` boundary predicate, the redesigned
`STALE_SQL_CONDITION` and `STALE_STATE_SQL_CASE`, and `MdqService.outline()`'s staleness
comparison (mtime_ns in nanoseconds vs. indexed_at in seconds). Requirement source:
`issues/20261119-142126_mdqmcp004_mdq-file-identity-stale.md` (REQ-004).
"""

from __future__ import annotations

import asyncio
import os
import sqlite3
from pathlib import Path
from tempfile import mkstemp

import pytest
from mcp_servers.mdq.indexer import index_paths
from mcp_servers.mdq.mdq_models import (
    ORPHAN_CHUNK_SQL_CONDITION,
    STALE_SQL_CONDITION,
    STALE_STATE_SQL_CASE,
    STALE_STATES,
    IndexPathsRequest,
    OutlineRequest,
    classify_stale_state,
    is_stale,
)
from mcp_servers.mdq.mdq_service import MdqService

from tests.mcp_servers.mdq._startup import make_startup

# A stored row and a filesystem observation that agree on the timestamp, so the state decision
# depends only on the case being tested.
BASE_MTIME_NS = int(1000.0 * 1e9)
BASE_INDEXED_AT = 1000.0

_DOCUMENT_INSERT = (
    "INSERT INTO documents (doc_id, source_path, mtime_ns, size_bytes, "
    "path_mtime_fingerprint, source_content_hash, indexed_at) "
    "VALUES (?, ?, ?, ?, ?, ?, ?)"
)


@pytest.fixture
def service(tmp_path: Path) -> MdqService:
    """MdqService with a temp DB path and tmp_path in allowed_dirs."""
    fd, db = mkstemp(suffix=".db", dir=str(tmp_path))
    try:
        svc = MdqService(make_startup(db))
        svc._allowed_dirs = [str(tmp_path)]
        return svc
    finally:
        os.close(fd)


class TestIsStale:
    def test_not_stale_at_exact_boundary(self) -> None:
        """Equal mtime_ns/indexed_at (in ns terms) is not stale — `>` not `>=`."""
        assert is_stale(mtime_ns=int(1000.0 * 1e9), indexed_at=1000.0) is False

    def test_stale_one_nanosecond_past_boundary(self) -> None:
        assert is_stale(mtime_ns=int(1000.0 * 1e9) + 1, indexed_at=1000.0) is True

    def test_not_stale_when_mtime_much_older(self) -> None:
        """Regression case: under the old buggy direct comparison
        (`mtime_ns > indexed_at`, i.e. `500_000_000_000 > 1000.0`), this
        would have incorrectly evaluated True; is_stale() correctly
        evaluates False."""
        assert is_stale(mtime_ns=int(500.0 * 1e9), indexed_at=1000.0) is False

    def test_sql_condition_agrees_with_python_predicate(self) -> None:
        """STALE_SQL_CONDITION's SQL formula must never diverge from
        is_stale()'s Python formula, including the new hash columns that make an
        incomparable row the unknown state rather than a stale one."""
        conn = sqlite3.connect(":memory:")
        conn.row_factory = sqlite3.Row
        try:
            conn.execute(
                "CREATE TABLE t (mtime_ns INTEGER, indexed_at REAL, "
                "path_mtime_fingerprint TEXT, source_content_hash TEXT)"
            )
            base = int(1000.0 * 1e9)
            rows = [
                (base, 1000.0, "fp", "h"),
                (base + 1, 1000.0, "fp", "h"),
                (int(500.0 * 1e9), 1000.0, "fp", "h"),
            ]
            conn.executemany("INSERT INTO t VALUES (?, ?, ?, ?)", rows)
            conn.commit()
            result_rows = conn.execute(
                f"SELECT mtime_ns, indexed_at, ({STALE_SQL_CONDITION}) as is_stale_sql FROM t"
            ).fetchall()
            for row, (mtime_ns, indexed_at, _fingerprint, _source_hash) in zip(
                result_rows, rows, strict=True
            ):
                # A row whose hash fields are present is the part both readings can agree on.
                assert bool(row["is_stale_sql"]) == is_stale(mtime_ns, indexed_at)

            # A row whose hash fields cannot be compared is the unknown state, so the SQL
            # condition does not report it as stale even when the timestamp comparison would.
            conn.execute(
                "INSERT INTO t VALUES (?, ?, ?, ?)", (base + 1, 1000.0, "", "")
            )
            conn.commit()
            unknown = conn.execute(
                f"SELECT ({STALE_SQL_CONDITION}) AS is_stale_sql FROM t "
                "WHERE path_mtime_fingerprint = ''"
            ).fetchone()
            assert unknown is not None and not bool(unknown["is_stale_sql"])
            assert is_stale(base + 1, 1000.0) is True

            # A row whose stored timestamps are NULL is the unknown state in both readings.
            conn.execute("INSERT INTO t VALUES (?, ?, ?, ?)", (None, None, "fp", "h"))
            conn.commit()
            null_row = conn.execute(
                f"SELECT *, ({STALE_STATE_SQL_CASE}) AS state_sql FROM t "
                "WHERE mtime_ns IS NULL"
            ).fetchone()
            assert null_row is not None
            assert null_row["state_sql"] == "unknown"
            assert classify_stale_state(dict(null_row), None) == "unknown"
        finally:
            conn.close()


class TestStateSetIsClosed:
    """The vocabulary is exactly the five states, with no other name reachable."""

    def test_state_set_is_the_five_named_states(self) -> None:
        assert set(STALE_STATES) == {
            "fresh",
            "stale",
            "missing",
            "unknown",
            "inconsistent",
        }

    def test_state_function_returns_only_membership_of_the_set(
        self, service: MdqService
    ) -> None:
        row = {
            "mtime_ns": BASE_MTIME_NS,
            "indexed_at": BASE_INDEXED_AT,
            "path_mtime_fingerprint": "fp",
            "source_content_hash": "h",
        }
        assert classify_stale_state(row, None) in STALE_STATES
        assert classify_stale_state(None, None) in STALE_STATES


class TestStateClassificationWithRealFiles:
    """The five states read from a stored row plus the current filesystem observation."""

    def _stored_row(
        self,
        service: MdqService,
        path: Path,
        *,
        fingerprint: str,
        source_hash: str,
        mtime_ns: int,
        indexed_at: float,
    ) -> dict[str, object]:
        """Store a document row and set the real file's mtime to the stored value."""
        path.write_text("# Title\n\nContent here.", encoding="utf-8")
        os.utime(path, ns=(path.stat().st_atime_ns, mtime_ns))
        conn = service._get_db_connection()
        try:
            conn.execute(
                _DOCUMENT_INSERT,
                (
                    "d1",
                    str(path),
                    mtime_ns,
                    path.stat().st_size,
                    fingerprint,
                    source_hash,
                    indexed_at,
                ),
            )
            conn.commit()
            row = conn.execute(
                "SELECT * FROM documents WHERE source_path = ?", (str(path),)
            ).fetchone()
        finally:
            conn.close()
        assert row is not None
        return dict(row)

    def test_fresh_state_when_the_observation_matches_the_stored_row(
        self, service: MdqService, tmp_path: Path
    ) -> None:
        path = tmp_path / "fresh.md"
        row = self._stored_row(
            service,
            path,
            fingerprint="fp",
            source_hash="h",
            mtime_ns=BASE_MTIME_NS,
            indexed_at=BASE_INDEXED_AT,
        )
        assert classify_stale_state(row, path.stat()) == "fresh"

    def test_stale_state_when_the_current_mtime_is_newer(
        self, service: MdqService, tmp_path: Path
    ) -> None:
        path = tmp_path / "stale.md"
        row = self._stored_row(
            service,
            path,
            fingerprint="fp",
            source_hash="h",
            mtime_ns=BASE_MTIME_NS,
            indexed_at=BASE_INDEXED_AT,
        )
        os.utime(path, ns=(path.stat().st_atime_ns, BASE_MTIME_NS + 1))
        assert classify_stale_state(row, path.stat()) == "stale"

    def test_missing_state_when_the_path_no_longer_exists(
        self, service: MdqService, tmp_path: Path
    ) -> None:
        path = tmp_path / "missing.md"
        row = self._stored_row(
            service,
            path,
            fingerprint="fp",
            source_hash="h",
            mtime_ns=BASE_MTIME_NS,
            indexed_at=BASE_INDEXED_AT,
        )
        path.unlink()
        assert classify_stale_state(row, None) == "missing"

    def test_unknown_state_when_the_stored_hash_fields_cannot_be_compared(
        self, service: MdqService, tmp_path: Path
    ) -> None:
        path = tmp_path / "unknown.md"
        row = self._stored_row(
            service,
            path,
            fingerprint="",
            source_hash="",
            mtime_ns=BASE_MTIME_NS,
            indexed_at=BASE_INDEXED_AT,
        )
        assert classify_stale_state(row, path.stat()) == "unknown"

    def test_inconsistent_state_for_a_chunk_without_a_document_row(
        self, service: MdqService
    ) -> None:
        assert classify_stale_state(None, None) == "inconsistent"

    def test_sql_state_case_agrees_with_the_state_function(
        self, service: MdqService, tmp_path: Path
    ) -> None:
        """For every row the database can observe on its own, the SQL case and the Python
        function report the same state."""
        cases = [
            ("fresh.md", "fp", "h", BASE_MTIME_NS, BASE_INDEXED_AT),
            ("stale.md", "fp", "h", BASE_MTIME_NS + 1, BASE_INDEXED_AT),
            ("unknown.md", "", "", BASE_MTIME_NS, BASE_INDEXED_AT),
        ]
        paths: dict[str, Path] = {}
        conn = service._get_db_connection()
        try:
            for name, fingerprint, source_hash, mtime_ns, indexed_at in cases:
                path = tmp_path / name
                paths[str(path)] = path
                path.write_text("# Title\n\nContent here.", encoding="utf-8")
                os.utime(path, ns=(path.stat().st_atime_ns, mtime_ns))
                conn.execute(
                    _DOCUMENT_INSERT,
                    (
                        name,
                        str(path),
                        mtime_ns,
                        path.stat().st_size,
                        fingerprint,
                        source_hash,
                        indexed_at,
                    ),
                )
            conn.commit()
            rows = conn.execute(
                f"SELECT *, ({STALE_STATE_SQL_CASE}) AS state_sql FROM documents"
            ).fetchall()
            assert len(rows) == len(cases)
            for row in rows:
                state = classify_stale_state(
                    dict(row), paths[row["source_path"]].stat()
                )
                assert state == row["state_sql"]
        finally:
            conn.close()

    def test_orphan_chunk_query_reports_the_inconsistent_state(
        self, service: MdqService, tmp_path: Path
    ) -> None:
        """A chunk with no document row is reachable only through the orphan-chunk condition."""
        path = tmp_path / "orphan.md"
        path.write_text("# Title\n\nContent here.", encoding="utf-8")
        conn = service._get_db_connection()
        try:
            # A row that predates the foreign key: with foreign keys on, an orphan chunk cannot be
            # stored, so the inconsistent state is reachable only for a legacy row.
            conn.execute("PRAGMA foreign_keys = OFF")
            conn.execute(
                "INSERT INTO chunks (chunk_id, doc_id, source_path, heading, content, "
                "start_line, end_line, section_content_hash, content_hash, indexed_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    "c1",
                    "no-such-doc",
                    str(path),
                    "Title",
                    "Content here.",
                    1,
                    2,
                    "h",
                    "h",
                    BASE_INDEXED_AT,
                ),
            )
            conn.commit()
            count = conn.execute(
                f"SELECT COUNT(*) AS cnt FROM chunks WHERE {ORPHAN_CHUNK_SQL_CONDITION}"
            ).fetchone()
            assert count is not None and count["cnt"] == 1
        finally:
            conn.close()

    def test_same_mtime_content_change_is_not_visible_to_the_state_function(
        self, service: MdqService, tmp_path: Path
    ) -> None:
        """Boundary characterization: the state function reads the timestamp, so a content
        change at an unchanged mtime stays `fresh`; the stored source hash is what records it."""
        path = tmp_path / "same-mtime.md"
        path.write_text("# Title\n\nContent here.", encoding="utf-8")
        asyncio.run(index_paths(service, IndexPathsRequest(paths=[str(path)])))

        conn = service._get_db_connection()
        try:
            stored = conn.execute(
                "SELECT path_mtime_fingerprint, source_content_hash, mtime_ns, indexed_at "
                "FROM documents WHERE source_path = ?",
                (str(path),),
            ).fetchone()
        finally:
            conn.close()
        assert stored is not None

        path.write_text("# Title\n\nContent here, changed.", encoding="utf-8")
        os.utime(path, ns=(path.stat().st_atime_ns, stored["mtime_ns"]))
        row = dict(stored)
        assert classify_stale_state(row, path.stat()) == "fresh"

        asyncio.run(index_paths(service, IndexPathsRequest(paths=[str(path)])))
        conn = service._get_db_connection()
        try:
            after = conn.execute(
                "SELECT path_mtime_fingerprint, source_content_hash, mtime_ns "
                "FROM documents WHERE source_path = ?",
                (str(path),),
            ).fetchone()
        finally:
            conn.close()
        assert after is not None
        assert after["path_mtime_fingerprint"] == row["path_mtime_fingerprint"]
        assert after["source_content_hash"] != row["source_content_hash"]

    def test_mtime_rollback_before_the_index_time_is_not_stale(
        self, service: MdqService, tmp_path: Path
    ) -> None:
        """Rolling the timestamp back to an earlier value reports `fresh`, not `stale`."""
        path = tmp_path / "rolled-back.md"
        row = self._stored_row(
            service,
            path,
            fingerprint="fp",
            source_hash="h",
            mtime_ns=BASE_MTIME_NS,
            indexed_at=BASE_INDEXED_AT,
        )
        os.utime(path, ns=(path.stat().st_atime_ns, BASE_MTIME_NS - 1000))
        assert classify_stale_state(row, path.stat()) == "fresh"


class TestOutlineStaleWarning:
    def test_outline_no_stale_warning_immediately_after_indexing(
        self, service: MdqService, tmp_path: Path
    ) -> None:
        """Regression test for the reported bug: freshly indexed files must
        not spuriously show a stale warning."""
        f = tmp_path / "doc.md"
        f.write_text("# Title\n\nContent here.", encoding="utf-8")
        asyncio.run(index_paths(service, IndexPathsRequest(paths=[str(f)])))
        result = asyncio.run(service.outline(OutlineRequest(path=str(f))))
        assert result.rsplit("\n\n", 1)[-1] not in STALE_STATES

    def test_outline_shows_stale_warning_when_mtime_is_newer(
        self, service: MdqService, tmp_path: Path
    ) -> None:
        """A genuinely stale document (mtime_ns newer than indexed_at) must
        still be flagged — the fix must not simply suppress the warning
        unconditionally.

        The timestamp is moved on disk rather than in the stored row, because the reader is
        filesystem-aware. The warning carries the state name from the shared vocabulary, which is
        what makes this assertion independent of the sentence wording the helper used before.
        """
        f = tmp_path / "doc.md"
        f.write_text("# Title\n\nContent here.", encoding="utf-8")
        asyncio.run(index_paths(service, IndexPathsRequest(paths=[str(f)])))

        conn = service._get_db_connection()
        try:
            row = conn.execute(
                "SELECT indexed_at FROM documents WHERE source_path = ?",
                (str(f),),
            ).fetchone()
        finally:
            conn.close()
        assert row is not None
        stale_mtime_ns = int(row["indexed_at"] * 1e9) + 1
        os.utime(f, ns=(f.stat().st_atime_ns, stale_mtime_ns))

        result = asyncio.run(service.outline(OutlineRequest(path=str(f))))
        assert result.rsplit("\n\n", 1)[-1] == "stale"
