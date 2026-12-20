"""tests/mcp_servers/mdq/test_mdq_health_endpoint.py

Full acceptance-criteria coverage for mdq-mcp /health endpoint.

Tests against the current production schema: chunks/chunks_fts/documents/index_state. Uses
httpx.ASGITransport for FastAPI app testing, and supplies the shared startup-configuration result
for the test DB path instead of patching a configuration read (REQ-007). The body assertions pin
the closed state and reason vocabularies: no absolute database path, no database-wide count, no
database-wide timestamp, and no configuration path (REQ-003). The capacity level is supplied by
this file's own seam fixture rather than read from the process-global sampler, so no test here
classifies a host measurement (REQ-002).
"""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from pathlib import Path
from types import MappingProxyType
from unittest.mock import patch

import pytest
from httpx import ASGITransport, AsyncClient
from mcp_servers.mdq import mdq_server
from mcp_servers.mdq.startup_config import StartupConfig
from shared.capacity_metrics import CapacityLevel, RevalidationTracker
from shared.mcp_health_contract import (
    HEALTH_REASON_SERVER_UNAVAILABLE,
    parse_health_body,
)
from shared.mdq_schema import (
    _CHUNKS_DDL,
    _CHUNKS_FTS_DDL,
    _DOCUMENTS_DDL,
    _FTS_SYNC_TRIGGERS_DDL,
    _INDEX_STATE_DDL,
    MDQ_CREATE_STATEMENTS,
    mdq_schema_id,
)

from tests.mcp_servers._auth_headers import MCP_TEST_AUTH_HEADERS

pytestmark = pytest.mark.contract

# The capacity level this file's tests read comes from its own seam, not from the
# process-global sampler, so the ready-state assertion cannot be decided by a host
# measurement (REQ-002).


class _SeamSampler:
    """The capacity input this file's tests read, with no measurement (REQ-002).

    `refresh()` performs no measurement, so a handler call cannot record a level from a host
    reading inside the freshness window (`scripts/mcp_servers/mdq/mdq_capacity.py:80-81`).
    `tracker` is this test's own tracker, pinned `ok` for store `mdq` through `record()`, which
    records the supplied level directly on a fresh tracker
    (`scripts/shared/capacity_metrics.py:237`). Built per test, never reused.
    """

    def __init__(self) -> None:
        self._tracker = RevalidationTracker()
        # Store key `mdq` (`scripts/mcp_servers/mdq/mdq_capacity.py:34`).
        self._tracker.record("mdq", CapacityLevel.OK, True)

    @property
    def tracker(self) -> RevalidationTracker:
        return self._tracker

    def refresh(self) -> None:
        """No measurement: the level stays the one this test supplied."""


@pytest.fixture(autouse=True)
def capacity_seam() -> Iterator[None]:
    """Replace the process-global sampler for the duration of each test (REQ-002).

    The endpoint handler reads only `refresh()` and `tracker`
    (`scripts/mcp_servers/mdq/mdq_server.py:547`, `:549`), so the stand-in is the whole seam.
    The module attribute is restored after the test, so no capacity state crosses tests inside a
    worker.
    """
    with patch.object(mdq_server, "_capacity", _SeamSampler()):
        yield


# The statements are the canonical source, not a copy, so a fixture cannot pass readiness on a
# shape the canonical definitions do not define.
DOCUMENTS_SQL = _DOCUMENTS_DDL
CHUNKS_SQL = _CHUNKS_DDL
FTS_SQL = _CHUNKS_FTS_DDL
INDEX_STATE_SQL = _INDEX_STATE_DDL
FULL_TRIGGERS = _FTS_SYNC_TRIGGERS_DDL
# A regular table named chunks_fts without the probe column: the FTS5 probe query fails on it.
CORRUPT_FTS_SQL = "CREATE TABLE chunks_fts (rowid INTEGER PRIMARY KEY, col1 TEXT)"


def _create_db(tmp_path: Path, name: str, statements: tuple[str, ...]) -> str:
    """Create a test database by applying the given statements.

    A trigger statement is only included when its `chunks` table is included, so a fixture that
    omits `chunks` does not carry the FTS sync triggers.
    """
    path = str(tmp_path / name)
    conn = sqlite3.connect(path)
    try:
        for sql in statements:
            conn.execute(sql)
        conn.commit()
    finally:
        conn.close()
    return path


def _create_test_db(tmp_path: Path) -> str:
    """The full production-shape schema: the canonical statements applied as written."""
    return _create_db(tmp_path, "mdq_health_test.sqlite", MDQ_CREATE_STATEMENTS)


def _create_test_db_no_documents(tmp_path: Path) -> str:
    """A test database missing the documents table."""
    return _create_db(
        tmp_path,
        "mdq_no_documents.sqlite",
        (CHUNKS_SQL, FTS_SQL, *FULL_TRIGGERS, INDEX_STATE_SQL),
    )


def _create_test_db_no_chunks(tmp_path: Path) -> str:
    """A test database with documents but missing the chunks table."""
    return _create_db(
        tmp_path,
        "mdq_no_chunks.sqlite",
        (DOCUMENTS_SQL, FTS_SQL, INDEX_STATE_SQL),
    )


def _create_test_db_no_chunks_fts(tmp_path: Path) -> str:
    """A test database missing the chunks_fts table."""
    return _create_db(
        tmp_path,
        "mdq_no_fts.sqlite",
        (DOCUMENTS_SQL, CHUNKS_SQL, *FULL_TRIGGERS, INDEX_STATE_SQL),
    )


def _create_test_db_no_triggers(tmp_path: Path) -> str:
    """A test database with the canonical tables but no triggers."""
    return _create_db(
        tmp_path,
        "mdq_no_triggers.sqlite",
        (DOCUMENTS_SQL, CHUNKS_SQL, FTS_SQL, INDEX_STATE_SQL),
    )


def _create_test_db_no_ai_trigger(tmp_path: Path) -> str:
    """A test database missing only the insert trigger."""
    return _create_db(
        tmp_path,
        "mdq_no_ai.sqlite",
        (DOCUMENTS_SQL, CHUNKS_SQL, FTS_SQL, *FULL_TRIGGERS[1:], INDEX_STATE_SQL),
    )


def _create_test_db_corrupt_fts(tmp_path: Path) -> str:
    """A test database with a regular table named chunks_fts (corrupt FTS5) and the triggers."""
    return _create_db(
        tmp_path,
        "mdq_corrupt_fts.sqlite",
        (DOCUMENTS_SQL, CHUNKS_SQL, CORRUPT_FTS_SQL, *FULL_TRIGGERS, INDEX_STATE_SQL),
    )


def _create_test_db_broken_fts_index(tmp_path: Path) -> str:
    """A test database with the canonical shape but an FTS5 index that cannot answer a query.

    The shadow table holding the index content is dropped, so the definition comparison still passes
    and only the read-only query probe can show the failure.
    """
    path = str(tmp_path / "mdq_broken_index.sqlite")
    conn = sqlite3.connect(path)
    try:
        for statement in MDQ_CREATE_STATEMENTS:
            conn.execute(statement)
        conn.execute("DROP TABLE chunks_fts_data")
        conn.commit()
    finally:
        conn.close()
    return path


def _startup(db_path: str, values: dict[str, object] | None = None) -> StartupConfig:
    """The shared startup result pointed at the test DB.

    `allowed_dirs` is present because a deny-all allowlist is a readiness failure, so a test that
    expects a ready response has to supply it. The supplied directory is the directory holding the
    test DB, which always exists, so no test depends on a host path.
    """
    merged: dict[str, object] = {"allowed_dirs": [str(Path(db_path).parent)]}
    if values:
        merged.update(values)
    return StartupConfig(
        values=MappingProxyType(merged), db_path=db_path, auth_token="test-token"
    )


async def _get_health(startup: StartupConfig) -> tuple[int, dict]:
    """Read /health for the supplied startup result, the one the server already holds."""
    with patch.object(mdq_server, "_cfg", startup):
        async with AsyncClient(
            transport=ASGITransport(app=mdq_server.app),
            base_url="http://test",
            headers=MCP_TEST_AUTH_HEADERS,
        ) as client:
            resp = await client.get("/health")
    return resp.status_code, resp.json()


class TestHealthEndpointReady:
    """Verify /health returns ready=true when DB is valid."""

    async def test_health_returns_ready_true_with_valid_schema(
        self, tmp_path: Path
    ) -> None:
        """GET /health returns ready:true when all tables and triggers exist."""
        status, body = await _get_health(_startup(_create_test_db(tmp_path)))
        assert status == 200
        assert body["ready"] is True
        assert body["status"] == "ok"
        assert body["dependencies"] == {}

    async def test_health_response_contains_no_stub_key(self, tmp_path: Path) -> None:
        """Response must not contain a 'stub' key."""
        _, body = await _get_health(_startup(_create_test_db(tmp_path)))
        assert "stub" not in body

    async def test_health_response_details_fields(self, tmp_path: Path) -> None:
        """Response details carries only the non-sensitive state the contract defines."""
        _, body = await _get_health(_startup(_create_test_db(tmp_path)))
        details = body["details"]
        assert details["service"] == "mdq-mcp"
        assert details["allowed_dirs_count"] == 1
        assert details["deny_all"] is False
        assert set(details) <= {
            "service",
            "allowed_dirs_count",
            "deny_all",
            "dedup",
            "mdq_schema_id",
            "readiness_condition",
        }

    async def test_details_publishes_the_canonical_identity(
        self, tmp_path: Path
    ) -> None:
        """The details map carries the canonical schema identity (AC-2)."""
        _, body = await _get_health(_startup(_create_test_db(tmp_path)))
        assert body["details"]["mdq_schema_id"] == mdq_schema_id

    async def test_details_names_the_readiness_condition(self, tmp_path: Path) -> None:
        """The details map names the condition the probe observed (REQ-006)."""
        _, body = await _get_health(_startup(_create_test_db(tmp_path)))
        assert body["details"]["readiness_condition"] == "healthy"

    async def test_definition_refusal_names_the_failed_condition(
        self, tmp_path: Path
    ) -> None:
        """A shape refusal names `failed`, which is the condition the refusal is."""
        _, body = await _get_health(_startup(_create_test_db_corrupt_fts(tmp_path)))
        assert body["details"]["readiness_condition"] == "failed"

    async def test_ready_body_reports_the_capability_state(
        self, tmp_path: Path
    ) -> None:
        """Readiness is reported as the corpus capability state, not as counts."""
        _, body = await _get_health(_startup(_create_test_db(tmp_path)))
        report = parse_health_body(body)
        assert report.capabilities["mdq.corpus"].state == "ok"
        assert report.degraded_reasons == ()


class TestHealthEndpointMissingSchema:
    """Verify /health returns ready=false when required schema elements are missing."""

    async def test_missing_documents_table_returns_ready_false(
        self, tmp_path: Path
    ) -> None:
        """Missing documents table → ready:false with the availability reason code."""
        _, body = await _get_health(_startup(_create_test_db_no_documents(tmp_path)))
        assert body["ready"] is False
        assert body["status"] == "degraded"
        assert body["dependencies"]["db_schema"] == HEALTH_REASON_SERVER_UNAVAILABLE

    async def test_missing_chunks_table_returns_ready_false(
        self, tmp_path: Path
    ) -> None:
        """Missing chunks table → ready:false with the same reason code."""
        _, body = await _get_health(_startup(_create_test_db_no_chunks(tmp_path)))
        assert body["ready"] is False
        assert body["status"] == "degraded"
        assert body["dependencies"]["db_schema"] == HEALTH_REASON_SERVER_UNAVAILABLE

    async def test_missing_chunks_fts_table_returns_ready_false(
        self, tmp_path: Path
    ) -> None:
        """Missing chunks_fts table → ready:false with the same reason code."""
        _, body = await _get_health(_startup(_create_test_db_no_chunks_fts(tmp_path)))
        assert body["ready"] is False
        assert body["dependencies"]["db_schema"] == HEALTH_REASON_SERVER_UNAVAILABLE

    async def test_missing_triggers_returns_ready_false(self, tmp_path: Path) -> None:
        """Missing triggers → ready:false."""
        _, body = await _get_health(_startup(_create_test_db_no_triggers(tmp_path)))
        assert body["ready"] is False
        assert body["dependencies"]["db_schema"] == HEALTH_REASON_SERVER_UNAVAILABLE

    async def test_plain_table_named_chunks_fts_returns_ready_false(
        self, tmp_path: Path
    ) -> None:
        """A regular table named chunks_fts is a shape deviation, so readiness refuses (AC-1)."""
        _, body = await _get_health(_startup(_create_test_db_corrupt_fts(tmp_path)))
        assert body["ready"] is False
        assert body["dependencies"]["db_schema"] == HEALTH_REASON_SERVER_UNAVAILABLE

    async def test_fts5_query_failure_returns_ready_false(self, tmp_path: Path) -> None:
        """An FTS5 index that cannot answer the probe query refuses on its own dependency key."""
        _, body = await _get_health(
            _startup(_create_test_db_broken_fts_index(tmp_path))
        )
        assert body["ready"] is False
        assert body["dependencies"]["fts5"] == HEALTH_REASON_SERVER_UNAVAILABLE

    async def test_degraded_body_names_the_capability_as_unavailable(
        self, tmp_path: Path
    ) -> None:
        """A schema failure makes the corpus capability unavailable, and the reason is reported."""
        _, body = await _get_health(_startup(_create_test_db_no_chunks(tmp_path)))
        report = parse_health_body(body)
        assert report.capabilities["mdq.corpus"].state == "unavailable"
        assert report.capabilities["mdq.corpus"].reason_code == (
            HEALTH_REASON_SERVER_UNAVAILABLE
        )
        assert report.degraded_reasons == (HEALTH_REASON_SERVER_UNAVAILABLE,)

    async def test_db_file_not_found_returns_ready_false(self, tmp_path: Path) -> None:
        """Missing DB file → ready:false, and the value names no path."""
        _, body = await _get_health(_startup(str(tmp_path / "nonexistent.mdq.sqlite")))
        assert body["ready"] is False
        assert body["dependencies"]["db_file"] == HEALTH_REASON_SERVER_UNAVAILABLE
        assert str(tmp_path) not in str(body)


class TestHealthEndpointNonSensitiveBody:
    """The ordinary health body reports state codes, not database-wide facts (REQ-003)."""

    async def test_body_carries_no_database_path(self, tmp_path: Path) -> None:
        """No absolute database path appears anywhere in the body."""
        db_path = _create_test_db(tmp_path)
        _, body = await _get_health(_startup(db_path))
        assert str(tmp_path) not in str(body)

    async def test_body_carries_no_database_wide_counts(self, tmp_path: Path) -> None:
        """Counts the posture judges are not written into the health body."""
        db_path = _create_test_db(tmp_path)
        conn = sqlite3.connect(db_path)
        try:
            conn.execute(
                "INSERT INTO documents (doc_id, source_path, mtime_ns, size_bytes, path_mtime_fingerprint, source_content_hash, indexed_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                ("doc1", "/test/file.md", 1000000, 1024, "fp", "abc", 1000.0),
            )
            conn.execute(
                "INSERT INTO chunks (chunk_id, doc_id, source_path, heading, content, normalized_content, start_line, end_line, section_content_hash, content_hash, indexed_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    "chunk1",
                    "doc1",
                    "/test/file.md",
                    "Heading",
                    "content",
                    "content",
                    1,
                    1,
                    "abc",
                    "abc",
                    1000.0,
                ),
            )
            conn.commit()
        finally:
            conn.close()
        _, body = await _get_health(_startup(db_path))
        for key in (
            "document_count",
            "chunk_count",
            "fts_row_count",
            "stale_document_count",
            "last_indexed",
        ):
            assert key not in body["details"]

    async def test_degraded_response_reports_reason_codes_only(
        self, tmp_path: Path
    ) -> None:
        """A degraded body holds reason codes and no configuration path (AC-2, AC-4)."""
        _, body = await _get_health(_startup(_create_test_db_no_documents(tmp_path)))
        for value in body["dependencies"].values():
            assert value in {HEALTH_REASON_SERVER_UNAVAILABLE}
        assert "config" not in body["dependencies"]


class TestHealthEndpointStatusCodes:
    """Verify the status code follows readiness (MCP-08 guidance)."""

    async def test_health_returns_http_200_when_ready(self, tmp_path: Path) -> None:
        status, _ = await _get_health(_startup(_create_test_db(tmp_path)))
        assert status == 200

    async def test_health_returns_http_503_when_degraded(self, tmp_path: Path) -> None:
        status, _ = await _get_health(_startup(_create_test_db_no_chunks(tmp_path)))
        assert status == 503

    async def test_health_response_has_correct_top_level_keys(
        self, tmp_path: Path
    ) -> None:
        """Response has exactly the expected top-level keys."""
        _, body = await _get_health(_startup(_create_test_db(tmp_path)))
        assert {"status", "ready", "dependencies", "details"}.issubset(body.keys())
        assert body["status"] in ("ok", "degraded")
        assert isinstance(body["ready"], bool)
        assert isinstance(body["dependencies"], dict)
        assert isinstance(body["details"], dict)
