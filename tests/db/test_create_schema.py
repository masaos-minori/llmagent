"""tests/test_create_schema.py
Unit tests for create_schema: create_rag_schema, create_session_schema, idempotency.

vec0 virtual tables (chunks_vec, episodic_events_vec) require the
sqlite-vec extension. Those DDL statements are excluded by patching build_*_schema_sql
so the tests run without the extension installed.

Schema creation is DDL-only. Idempotency is guaranteed by CREATE ... IF NOT EXISTS.
No migration helpers exist.
"""

import logging
import re
import sqlite3
from collections.abc import Generator
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch

import db.create_schema as cs
import pytest
from db.config import DbConfig
from db.helper import SQLiteHelper
from db.schema_sql import (
    build_rag_schema_sql,
    build_session_schema_sql,
    build_workflow_schema_sql,
    canonical_ddl,
)
from eventbus.db_conn import _init_schema as eventbus_init_schema
from eventbus.db_tools import schema_sql as eventbus_schema_sql
from shared.episodic_values import (
    EVENT_TYPE_VALUES,
    RELATION_TYPE_VALUES,
    RESOLUTION_STATE_VALUES,
)
from shared.schema_fingerprint import (
    apply_ddl_in_memory,
    assert_matches,
    build_fingerprint,
    expected_fingerprint,
)

from tests.agent._config_test_defaults import MIN_DB_CONFIG

# RAG schema without the vec0 virtual table (chunks_vec requires sqlite-vec).
_RAG_SCHEMA_NO_VEC0 = """
    CREATE TABLE IF NOT EXISTS documents (
        doc_id        INTEGER PRIMARY KEY AUTOINCREMENT,
        url           TEXT    NOT NULL UNIQUE,
        title         TEXT,
        lang          TEXT    NOT NULL CHECK (lang IN ('ja', 'en')),
        fetched_at    TEXT    NOT NULL,
        etag          TEXT,
        last_modified TEXT,
        chunking_strategy  TEXT    NOT NULL
    );
    CREATE TABLE IF NOT EXISTS chunks (
        chunk_id           INTEGER PRIMARY KEY AUTOINCREMENT,
        doc_id             INTEGER NOT NULL
                               REFERENCES documents(doc_id) ON DELETE CASCADE,
        chunk_index        INTEGER NOT NULL,
        content            TEXT    NOT NULL,
        normalized_content TEXT,
        chunk_type         TEXT    NOT NULL,
        source_file        TEXT    NOT NULL
    );
    CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING fts5(
        content,
        content       = 'chunks',
        content_rowid = 'chunk_id',
        tokenize      = 'unicode61'
    );
"""

# Session schema without the vec0 virtual tables (episodic_events_vec requires sqlite-vec).
# The base tables the builder declares plus the canonical block: after the amem008 cutover
# this is the whole session shape.
_SESSION_SCHEMA_BASE_NO_VEC0 = """
    CREATE TABLE IF NOT EXISTS sessions (
  session_id INTEGER PRIMARY KEY AUTOINCREMENT,
        created_at TEXT    NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
        title      TEXT
     );
     CREATE TABLE IF NOT EXISTS messages (
        message_id  INTEGER PRIMARY KEY AUTOINCREMENT,
        session_id  INTEGER NOT NULL REFERENCES sessions(session_id) ON DELETE CASCADE,
        role        TEXT    NOT NULL,
        content     TEXT    NOT NULL,
        tool_calls  TEXT,
  tool_call_id TEXT,
        created_at  TEXT    NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
     );
    CREATE TABLE IF NOT EXISTS session_diagnostics (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        session_id  INTEGER REFERENCES sessions(session_id) ON DELETE CASCADE,
        kind        TEXT    NOT NULL,
        content     TEXT    NOT NULL,
        workflow_id TEXT,
        task_id     TEXT,
        created_at  TEXT    NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
    );
    CREATE INDEX IF NOT EXISTS idx_session_diagnostics_session
        ON session_diagnostics(session_id);
"""

# The canonical additions the session fixture carries beside the base block.
_SESSION_SCHEMA_CANONICAL_NO_VEC0 = """
    CREATE TABLE IF NOT EXISTS episodic_events (
        event_id         TEXT PRIMARY KEY,
        event_type       TEXT NOT NULL CHECK (event_type IN ('failure', 'resolution', 'review_finding', 'investigation_result', 'work_result', 'decision_history')),
        resolution_state TEXT NOT NULL DEFAULT 'unresolved' CHECK (resolution_state IN ('unresolved', 'resolved', 'verified')),
        repository       TEXT NOT NULL DEFAULT '',
        branch           TEXT NOT NULL DEFAULT '',
        session_id       INTEGER,
        turn_id          TEXT,
        tool_call_id     TEXT,
        content          TEXT NOT NULL,
        summary          TEXT NOT NULL DEFAULT '',
        entities         TEXT NOT NULL DEFAULT '[]',
        recurrence       INTEGER NOT NULL DEFAULT 1 CHECK (recurrence >= 1),
        importance       REAL NOT NULL DEFAULT 0.5 CHECK (importance >= 0.0 AND importance <= 1.0),
        event_time       TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
        created_at       TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
        updated_at       TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
    );
    CREATE TABLE IF NOT EXISTS episodic_relations (
        source_event_id  TEXT NOT NULL REFERENCES episodic_events(event_id) ON DELETE CASCADE,
        target_event_id  TEXT NOT NULL REFERENCES episodic_events(event_id) ON DELETE CASCADE,
        relation_type    TEXT NOT NULL CHECK (relation_type IN ('duplicate_of', 'resolution_of', 'evidence_of')),
        created_at       TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
        PRIMARY KEY (source_event_id, target_event_id)
    );
    CREATE VIRTUAL TABLE IF NOT EXISTS episodic_events_fts USING fts5(
        event_id UNINDEXED,
        content,
        summary,
        entities,
        tokenize      = 'unicode61'
    );
    CREATE INDEX IF NOT EXISTS idx_episodic_events_type
        ON episodic_events(event_type);
"""

_SESSION_SCHEMA_NO_VEC0 = (
    _SESSION_SCHEMA_BASE_NO_VEC0 + _SESSION_SCHEMA_CANONICAL_NO_VEC0
)

# The session domain's vec0 table is the only canonical entry this fixture cannot
# carry, because it needs the extension.
_SESSION_VEC0_TABLES = {"episodic_events_vec"}

# Canonical session tables asserted by name, so the assertion follows whatever names the
# DDL source declares.
_CANONICAL_SESSION_TABLES = {
    "episodic_events",
    "episodic_relations",
    "episodic_events_fts",
}


def _ddl_table_names(ddl: str) -> set[str]:
    """Table names a DDL text declares, virtual tables included."""
    return {
        match.group(1)
        for match in re.finditer(r"CREATE (?:VIRTUAL )?TABLE IF NOT EXISTS (\w+)", ddl)
    }


def _table_names(conn: sqlite3.Connection) -> set[str]:
    rows = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
    ).fetchall()
    return {row[0] for row in rows}


def _schema_objects(db_file: Path) -> list[tuple[str, str]]:
    """Return the sorted (type, name) rows of a database file's sqlite_master."""
    conn = sqlite3.connect(str(db_file))
    try:
        return sorted(
            (str(row[0]), str(row[1]))
            for row in conn.execute("SELECT type, name FROM sqlite_master")
        )
    finally:
        conn.close()


def _make_db_config(db_file: Path, target: str) -> DbConfig:
    if target == "rag":
        return DbConfig(
            rag_db_path=str(db_file),
            session_db_path="/tmp/session.sqlite",
        )
    elif target == "workflow":
        return DbConfig(
            rag_db_path="/tmp/rag.sqlite",
            session_db_path="/tmp/session.sqlite",
            workflow_db_path=str(db_file),
        )
    return DbConfig(
        rag_db_path="/tmp/rag.sqlite",
        session_db_path=str(db_file),
    )


@pytest.fixture
def rag_tmp_db(tmp_path: Path) -> Generator[sqlite3.Connection]:
    """Open a temp rag.sqlite via SQLiteHelper with vec0 skipped."""
    db_file = tmp_path / "rag.sqlite"
    cfg = _make_db_config(db_file, "rag")
    with (
        patch("db.schema_sql.build_rag_schema_sql", return_value=_RAG_SCHEMA_NO_VEC0),
        patch.object(SQLiteHelper, "_load_vec_extension", return_value=None),
    ):
        cs.create_rag_schema(cfg)
    conn = sqlite3.connect(str(db_file))
    yield conn
    conn.close()


@pytest.fixture
def session_tmp_db(tmp_path: Path) -> Generator[sqlite3.Connection]:
    """Open a temp session.sqlite via SQLiteHelper with vec0 skipped."""
    db_file = tmp_path / "session.sqlite"
    cfg = _make_db_config(db_file, "session")
    with (
        patch(
            "db.schema_sql.build_session_schema_sql",
            return_value=_SESSION_SCHEMA_NO_VEC0,
        ),
        patch.object(SQLiteHelper, "_load_vec_extension", return_value=None),
    ):
        cs.create_session_schema(cfg)
    conn = sqlite3.connect(str(db_file))
    yield conn
    conn.close()


class TestCreateRagSchema:
    def test_creates_documents_table(self, rag_tmp_db: sqlite3.Connection) -> None:
        assert "documents" in _table_names(rag_tmp_db)

    def test_creates_chunks_table(self, rag_tmp_db: sqlite3.Connection) -> None:
        assert "chunks" in _table_names(rag_tmp_db)

    def test_creates_chunks_fts_table(self, rag_tmp_db: sqlite3.Connection) -> None:
        assert "chunks_fts" in _table_names(rag_tmp_db)

    def test_no_rag_corpus_meta_table(self, rag_tmp_db: sqlite3.Connection) -> None:
        """rag_corpus_meta was removed from the canonical RAG schema (RAGCORPUS001)."""
        assert "rag_corpus_meta" not in _table_names(rag_tmp_db)

    def test_no_schema_version_table(self, rag_tmp_db: sqlite3.Connection) -> None:
        assert "schema_version" not in _table_names(rag_tmp_db)

    def test_documents_columns(self, rag_tmp_db: sqlite3.Connection) -> None:
        cols = {row[1] for row in rag_tmp_db.execute("PRAGMA table_info(documents)")}
        assert {"doc_id", "url", "title", "lang", "etag", "last_modified"} <= cols

    def test_chunks_columns(self, rag_tmp_db: sqlite3.Connection) -> None:
        cols = {row[1] for row in rag_tmp_db.execute("PRAGMA table_info(chunks)")}
        assert {
            "chunk_id",
            "doc_id",
            "chunk_index",
            "content",
            "normalized_content",
            "chunk_type",
            "source_file",
        } <= cols

    def test_idempotent(self, tmp_path: Path) -> None:
        db_file = tmp_path / "rag2.sqlite"
        cfg = _make_db_config(db_file, "rag")
        with (
            patch(
                "db.schema_sql.build_rag_schema_sql",
                return_value=_RAG_SCHEMA_NO_VEC0,
            ),
            patch.object(SQLiteHelper, "_load_vec_extension", return_value=None),
        ):
            cs.create_rag_schema(cfg)
            cs.create_rag_schema(cfg)  # must not raise

    def test_no_session_tables_in_rag_db(self, rag_tmp_db: sqlite3.Connection) -> None:
        """RAG schema must not create Agent session tables — RAG and session schemas are independent."""
        table_names = _table_names(rag_tmp_db)
        assert "sessions" not in table_names
        assert "messages" not in table_names
        assert "workflow_tasks" not in table_names


class TestCreateSessionSchema:
    def test_creates_sessions_table(self, session_tmp_db: sqlite3.Connection) -> None:
        assert "sessions" in _table_names(session_tmp_db)

    def test_creates_messages_table(self, session_tmp_db: sqlite3.Connection) -> None:
        assert "messages" in _table_names(session_tmp_db)

    def test_no_schema_version_table(self, session_tmp_db: sqlite3.Connection) -> None:
        assert "schema_version" not in _table_names(session_tmp_db)

    def test_session_schema_no_legacy_memory_tables(
        self, session_tmp_db: sqlite3.Connection
    ) -> None:
        tables = _table_names(session_tmp_db)
        assert "memory_entries" not in tables
        assert "memory_vec" not in tables

    def test_session_schema_has_canonical_tables(
        self, session_tmp_db: sqlite3.Connection
    ) -> None:
        """The canonical shape adds the event table, the relation table, and the required FTS index."""
        tables = _table_names(session_tmp_db)
        assert _CANONICAL_SESSION_TABLES <= tables

    def test_canonical_fixture_names_come_from_the_ddl_source(self) -> None:
        """The names asserted here are the names the canonical builder declares, so a rename
        in the DDL source is visible in this test. The fixture is the canonical DDL minus the
        vec0 tables, which need the extension."""
        assert (
            _ddl_table_names(build_session_schema_sql(384))
            == _ddl_table_names(_SESSION_SCHEMA_NO_VEC0) | _SESSION_VEC0_TABLES
        )

    def test_messages_has_tool_call_id(
        self, session_tmp_db: sqlite3.Connection
    ) -> None:
        cols = {row[1] for row in session_tmp_db.execute("PRAGMA table_info(messages)")}
        assert "tool_call_id" in cols

    def test_build_session_schema_emits_undo_floor_column(self) -> None:
        """build_session_schema_sql() emits the undo_floor_message_id column with
        its NOT NULL DEFAULT 0 constraint against the real (unstubbed) builder."""
        import re

        import db.schema_sql as schema_sql_mod

        ddl = schema_sql_mod.build_session_schema_sql(384)
        assert "undo_floor_message_id" in ddl
        # Exact constraint: NOT NULL DEFAULT 0 (catches wrong nullability/default).
        assert re.search(
            r"undo_floor_message_id\s+INTEGER\s+NOT NULL\s+DEFAULT\s+0",
            ddl,
            re.IGNORECASE,
        )

    def test_idempotent(self, tmp_path: Path) -> None:
        db_file = tmp_path / "session2.sqlite"
        cfg = _make_db_config(db_file, "session")
        with (
            patch(
                "db.schema_sql.build_session_schema_sql",
                return_value=_SESSION_SCHEMA_NO_VEC0,
            ),
            patch.object(SQLiteHelper, "_load_vec_extension", return_value=None),
        ):
            cs.create_session_schema(cfg)
            cs.create_session_schema(cfg)  # must not raise

    def test_session_schema_no_notes_table(
        self, session_tmp_db: sqlite3.Connection
    ) -> None:
        """notes table must not be created in new session schema."""
        assert "notes" not in _table_names(session_tmp_db)


# Workflow schema without the vec0 virtual table (chunks_vec requires sqlite-vec).
_WORKFLOW_SCHEMA_NO_VEC0 = """
    PRAGMA journal_mode=WAL;
    PRAGMA foreign_keys=ON;

    CREATE TABLE IF NOT EXISTS tasks (
        task_id          TEXT PRIMARY KEY,
        session_id       TEXT,
        workflow_id      TEXT,
        turn_number      INTEGER,
        workflow_version TEXT NOT NULL,
        status           TEXT NOT NULL DEFAULT 'pending',
        task_nonce       TEXT UNIQUE NOT NULL,
        created_at       TEXT NOT NULL,
        updated_at       TEXT NOT NULL
    );

    CREATE TABLE IF NOT EXISTS attempts (
        attempt_id  TEXT PRIMARY KEY,
        task_id     TEXT NOT NULL REFERENCES tasks(task_id) ON DELETE CASCADE,
        stage_id    TEXT NOT NULL,
        status      TEXT NOT NULL DEFAULT 'running',
        started_at  TEXT NOT NULL,
        ended_at    TEXT,
        error_msg   TEXT,
        owner_id           TEXT,
        lease_expires_at   TEXT
    );

    CREATE TABLE IF NOT EXISTS processed_events (
        event_id    TEXT PRIMARY KEY,
        task_id     TEXT NOT NULL REFERENCES tasks(task_id) ON DELETE CASCADE,
        stage_id    TEXT NOT NULL,
        recorded_at TEXT NOT NULL
    );

    CREATE TABLE IF NOT EXISTS artifacts (
        artifact_id TEXT PRIMARY KEY,
        task_id     TEXT NOT NULL REFERENCES tasks(task_id) ON DELETE CASCADE,
        stage_id    TEXT NOT NULL,
        uri         TEXT NOT NULL,
        created_at  TEXT NOT NULL
    );
"""


class TestCreateWorkflowSchema:
    def test_creates_all_tables(self, tmp_path: Path) -> None:
        """All 4 workflow tables defined in docs/41_db/db_02_architecture_and_schema-schema-reference.md are created."""
        db_file = tmp_path / "workflow.sqlite"
        cfg = DbConfig(
            rag_db_path="/tmp/rag.sqlite",
            session_db_path="/tmp/session.sqlite",
            workflow_db_path=str(db_file),
        )
        with (
            patch(
                "db.schema_sql.build_workflow_schema_sql",
                return_value=_WORKFLOW_SCHEMA_NO_VEC0,
            ),
        ):
            cs.create_workflow_schema(cfg)
        conn = sqlite3.connect(str(db_file))
        tables = _table_names(conn)
        conn.close()
        assert {
            "tasks",
            "attempts",
            "processed_events",
            "artifacts",
        } <= tables
        assert "approvals" not in tables

    def test_idempotent(self, tmp_path: Path) -> None:
        db_file = tmp_path / "workflow2.sqlite"
        cfg = DbConfig(
            rag_db_path="/tmp/rag.sqlite",
            session_db_path="/tmp/session.sqlite",
            workflow_db_path=str(db_file),
        )
        with (
            patch(
                "db.schema_sql.build_workflow_schema_sql",
                return_value=_WORKFLOW_SCHEMA_NO_VEC0,
            ),
        ):
            cs.create_workflow_schema(cfg)
            cs.create_workflow_schema(cfg)  # must not raise

    def test_fresh_schema_has_no_snapshot_surface(self) -> None:
        """The canonical workflow DDL creates no execution_snapshots table or snapshot_id column."""
        conn = sqlite3.connect(":memory:")
        conn.executescript(build_workflow_schema_sql())
        tables = _table_names(conn)
        columns = {row[1] for row in conn.execute("PRAGMA table_info(tool_call_state)")}
        conn.close()
        assert "tool_call_state" in tables
        assert "execution_snapshots" not in tables
        assert "snapshot_id" not in columns

    def test_workflow_id_column_exists(self, tmp_path: Path) -> None:
        """create_workflow_schema() creates the workflow_id column in tasks."""
        db_file = tmp_path / "workflow_id_col.sqlite"
        cfg = DbConfig(
            rag_db_path="/tmp/rag.sqlite",
            session_db_path="/tmp/session.sqlite",
            workflow_db_path=str(db_file),
        )
        with (
            patch(
                "db.schema_sql.build_workflow_schema_sql",
                return_value=_WORKFLOW_SCHEMA_NO_VEC0,
            ),
        ):
            cs.create_workflow_schema(cfg)
        conn = sqlite3.connect(str(db_file))
        columns = {
            row[1] for row in conn.execute("PRAGMA table_info(tasks)").fetchall()
        }
        conn.close()
        assert "workflow_id" in columns

    def test_workflow_schema_creation_is_idempotent(self, tmp_path: Path) -> None:
        """Running create_workflow_schema() twice does not duplicate the column."""
        db_file = tmp_path / "workflow_idempotent.sqlite"
        cfg = DbConfig(
            rag_db_path="/tmp/rag.sqlite",
            session_db_path="/tmp/session.sqlite",
            workflow_db_path=str(db_file),
        )
        with (
            patch(
                "db.schema_sql.build_workflow_schema_sql",
                return_value=_WORKFLOW_SCHEMA_NO_VEC0,
            ),
        ):
            cs.create_workflow_schema(cfg)
            cs.create_workflow_schema(cfg)  # run twice to test idempotency
        conn = sqlite3.connect(str(db_file))
        columns = {
            row[1] for row in conn.execute("PRAGMA table_info(tasks)").fetchall()
        }
        assert "workflow_id" in columns
        # Verify column exists only once (no duplicate)
        workflow_id_count = sum(
            1
            for row in conn.execute("PRAGMA table_info(tasks)").fetchall()
            if row[1] == "workflow_id"
        )
        assert workflow_id_count == 1
        conn.close()

    def test_tasks_task_nonce_unique(self, tmp_path: Path) -> None:
        db_file = tmp_path / "workflow3.sqlite"
        cfg = DbConfig(
            rag_db_path="/tmp/rag.sqlite",
            session_db_path="/tmp/session.sqlite",
            workflow_db_path=str(db_file),
        )
        with (
            patch(
                "db.schema_sql.build_workflow_schema_sql",
                return_value=_WORKFLOW_SCHEMA_NO_VEC0,
            ),
        ):
            cs.create_workflow_schema(cfg)
        conn = sqlite3.connect(str(db_file))
        now = "2026-01-01T00:00:00+00:00"
        conn.execute(
            "INSERT INTO tasks VALUES (?,?,?,?,?,?,?,?,?)",
            ("t1", "s1", None, 1, "1.0.0", "pending", "s1:1", now, now),
        )
        conn.commit()
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                "INSERT INTO tasks VALUES (?,?,?,?,?,?,?,?,?)",
                ("t2", "s1", None, 1, "1.0.0", "pending", "s1:1", now, now),
            )
            conn.commit()
        conn.close()

    def test_attempts_foreign_key_cascade(self, tmp_path: Path) -> None:
        db_file = tmp_path / "workflow4.sqlite"
        cfg = DbConfig(
            rag_db_path="/tmp/rag.sqlite",
            session_db_path="/tmp/session.sqlite",
            workflow_db_path=str(db_file),
        )
        with (
            patch(
                "db.schema_sql.build_workflow_schema_sql",
                return_value=_WORKFLOW_SCHEMA_NO_VEC0,
            ),
        ):
            cs.create_workflow_schema(cfg)
        conn = sqlite3.connect(str(db_file))
        conn.execute("PRAGMA foreign_keys=ON")
        now = "2026-01-01T00:00:00+00:00"
        conn.execute(
            "INSERT INTO tasks VALUES (?,?,?,?,?,?,?,?,?)",
            ("t1", "s1", None, 1, "1.0.0", "pending", "s1:1", now, now),
        )
        conn.execute(
            "INSERT INTO attempts (attempt_id, task_id, stage_id, status, started_at, ended_at, error_msg, owner_id, lease_expires_at) VALUES (?,?,?,?,?,?,?,?,?)",
            (
                "a1",
                "t1",
                "plan",
                "running",
                now,
                None,
                None,
                "host-a",
                "2026-01-01T00:05:00+00:00",
            ),
        )
        conn.commit()
        conn.execute("DELETE FROM tasks WHERE task_id='t1'")
        conn.commit()
        rows = conn.execute("SELECT * FROM attempts WHERE attempt_id='a1'").fetchall()
        assert rows == []
        conn.close()

    def test_attempts_carries_the_lease_columns(self, tmp_path: Path) -> None:
        """Fresh create with the real DDL carries the lease columns as NOT NULL
        (REQ-005, AC-7): a running attempt is inseparable from lease ownership,
        so neither owner nor lease may be null."""
        db_file = tmp_path / "workflow_lease.sqlite"
        cfg = _make_db_config(db_file, "workflow")
        # The real workflow DDL has no vec0 dependency, so it is checked as-is.
        cs.create_workflow_schema(cfg)
        conn = sqlite3.connect(str(db_file))
        try:
            columns = {
                str(r[1]): r for r in conn.execute("PRAGMA table_info(attempts)")
            }
            assert {"owner_id", "lease_expires_at"} <= set(columns)
            for name in ("owner_id", "lease_expires_at"):
                assert columns[name][2] == "TEXT"  # type
                assert columns[name][3] == 1  # NOT NULL (REQ-005, AC-7)
                assert columns[name][4] is None  # no DEFAULT (client-computed)
        finally:
            conn.close()


# ── rag schema column integrity ─────────────────────────────────────────────────────

# Values valid for every INSERT into the documents/chunks tables under _RAG_SCHEMA_NO_VEC0.

_DOC_URL = "http://example.com/doc"
_CHUNKING_STRATEGY = "text"
_FETCHED_AT = "2026-01-01T00:00:00Z"
_LANG = "en"
_CHUNK_CONTENT = "hello world"
_CHUNK_INDEX = 0

# For the nullable-column pass-through test.
_ETAG = "abc123"
_LAST_MODIFIED = "Mon, 01 Jan 2026 00:00:00 GMT"
_NORMALIZED_CONTENT = "hello world"

# For the non-contiguous chunk_index test.
_CHUNK_INDEX_2 = 2

# For the duplicate chunk_index test.
_CHUNK_INDEX_DUPLICATE = 0

# For the 11-field mismatch tests — one value per field that differs from the default.
_MISMATCH_VALUES = [
    ("url", "http://other.com"),
    ("title", "Other Title"),
    ("lang", "en"),
    ("fetched_at", "2025-01-01T00:00:00Z"),
    ("etag", "xyz789"),
    ("last_modified", "Tue, 02 Jan 2026 00:00:00 GMT"),
    ("source_file", "/other/path/file.txt"),
    ("chunking_strategy", "semantic"),
    ("schema_version", "2"),
    ("artifact_type", "image"),
    ("created_by", "other-user"),
]


# A second chunk file payload differing in exactly one field from _DEFAULT_CHUNK_PAYLOAD.
def _second_chunk_payload(field: str, value: str) -> dict:
    base = {
        "url": _DOC_URL,
        "title": "Test Doc",
        "lang": "ja",
        "fetched_at": _FETCHED_AT,
        "etag": _ETAG,
        "last_modified": _LAST_MODIFIED,
        "source_file": "/test/file.json",
        "chunking_strategy": _CHUNKING_STRATEGY,
        "schema_version": "1",
        "artifact_type": "document",
        "created_by": "system",
        "chunk_index": 1,
        "content": _CHUNK_CONTENT,
        "normalized_content": _NORMALIZED_CONTENT,
    }
    base[field] = value
    return base


def _create_workflow_db(db_file: Path) -> None:
    cfg = _make_db_config(db_file, "workflow")
    with (
        patch(
            "db.schema_sql.build_workflow_schema_sql",
            return_value=_WORKFLOW_SCHEMA_NO_VEC0,
        ),
    ):
        cs.create_workflow_schema(cfg)


class TestWorkflowStatusCheckConstraints:
    """CHECK constraints on tasks.status and attempts.status (REQ-003).

    Fresh databases built from the real canonical DDL reject out-of-vocabulary
    status writes; the equality test pins the DDL sets to the Python
    vocabularies in agent/workflow/models.py without a db->agent import edge.
    """

    _NOW = "2026-01-01T00:00:00+00:00"

    def _fresh_conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(":memory:")
        conn.executescript(build_workflow_schema_sql())
        conn.execute("PRAGMA foreign_keys=ON")
        return conn

    def _insert_task(self, conn: sqlite3.Connection, status: str) -> None:
        conn.execute(
            "INSERT INTO tasks VALUES (?,?,?,?,?,?,?,?,?)",
            ("t1", "s1", None, 1, "1.0.0", status, "n1", self._NOW, self._NOW),
        )

    def _insert_attempt(self, conn: sqlite3.Connection, status: str) -> None:
        self._insert_task(conn, "pending")
        conn.execute(
            "INSERT INTO attempts (attempt_id, task_id, stage_id, status,"
            " started_at, ended_at, error_msg, owner_id, lease_expires_at) VALUES (?,?,?,?,?,?,?,?,?)",
            (
                "a1",
                "t1",
                "plan",
                status,
                self._NOW,
                None,
                None,
                "host-a",
                "2026-01-01T00:05:00+00:00",
            ),
        )

    def test_tasks_rejects_out_of_vocabulary_insert(self) -> None:
        conn = self._fresh_conn()
        with pytest.raises(sqlite3.IntegrityError):
            self._insert_task(conn, "done")

    def test_tasks_rejects_out_of_vocabulary_update(self) -> None:
        conn = self._fresh_conn()
        self._insert_task(conn, "pending")
        conn.commit()
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute("UPDATE tasks SET status='halted_x' WHERE task_id='t1'")
        rows = conn.execute("SELECT status FROM tasks WHERE task_id='t1'").fetchall()
        assert rows == [("pending",)]
        conn.close()

    def test_attempts_rejects_out_of_vocabulary_insert(self) -> None:
        conn = self._fresh_conn()
        with pytest.raises(sqlite3.IntegrityError):
            self._insert_attempt(conn, "halted")

    def test_attempts_rejects_out_of_vocabulary_update(self) -> None:
        conn = self._fresh_conn()
        self._insert_attempt(conn, "running")
        conn.commit()
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute("UPDATE attempts SET status='halted' WHERE attempt_id='a1'")
        rows = conn.execute(
            "SELECT status FROM attempts WHERE attempt_id='a1'"
        ).fetchall()
        assert rows == [("running",)]
        conn.close()

    @staticmethod
    def _ddl_check_set(table: str, column: str) -> set[str]:
        ddl = build_workflow_schema_sql()
        block = re.search(
            rf"CREATE TABLE IF NOT EXISTS {table} \((.*?)\n\);", ddl, re.S
        )
        assert block is not None, f"table {table} not found in canonical DDL"
        check = re.search(
            rf"{column}\s+TEXT NOT NULL[^,]*?CHECK\s*\(\s*{column}\s+IN\s*\((.*?)\)\s*\)",
            block.group(1),
        )
        assert check is not None, f"CHECK on {table}.{column} not found"
        return {part.strip().strip("'") for part in check.group(1).split(",")}

    def test_tasks_status_check_equals_python_vocabulary(self) -> None:
        from agent.workflow.models import TASK_STATUSES

        assert self._ddl_check_set("tasks", "status") == set(TASK_STATUSES)

    def test_attempts_status_check_equals_python_vocabulary(self) -> None:
        from agent.workflow.models import ATTEMPT_STATUSES

        assert self._ddl_check_set("attempts", "status") == set(ATTEMPT_STATUSES)

    def test_tool_call_state_check_equals_python_vocabulary(self) -> None:
        """REQ-005: the nine-state intent vocabulary is identical in the canonical
        DDL CHECK and TOOL_CALL_STATES (mcpdl001 Unit-2 same-commit rule)."""
        from agent.workflow.models import TOOL_CALL_STATES

        assert self._ddl_check_set("tool_call_state", "state") == set(TOOL_CALL_STATES)


def _refuses(
    conn: sqlite3.Connection, sql: str, params: tuple[object, ...] = ()
) -> None:
    """Assert that one statement is refused by a CHECK constraint."""
    with pytest.raises(sqlite3.IntegrityError, match="CHECK constraint failed"):
        conn.execute(sql, params)


class TestRagCheckConstraints:
    """CHECK constraints of the RAG store, built from the production builder.

    Owning layer: the ingestion pipeline validates language, index, type and
    content first; the DDL CHECK is the backstop pinned here. The fixture applies
    `build_rag_schema_sql` through `apply_ddl_in_memory`, which strips the
    virtual-table statements, so no extension is loaded and no DDL is copied.
    """

    def _conn(self) -> sqlite3.Connection:
        conn = apply_ddl_in_memory(build_rag_schema_sql(384))
        # The chunk triggers write to chunks_fts and chunks_vec, which the helper
        # strips; SQLite resolves trigger targets at statement preparation, so drop
        # the triggers (the tables under test and their CHECKs stay production DDL).
        for trigger in ("chunks_ai", "chunks_ad", "chunks_au", "chunks_vec_ad"):
            conn.execute(f"DROP TRIGGER {trigger}")
        conn.execute("PRAGMA foreign_keys=ON")
        return conn

    def _doc(self, conn: sqlite3.Connection) -> None:
        conn.execute(
            "INSERT INTO documents (doc_id, url, lang, fetched_at) VALUES (1, 'u', 'ja', 'now')"
        )

    def test_documents_lang_outside_vocabulary_is_refused(self) -> None:
        conn = self._conn()
        _refuses(
            conn,
            "INSERT INTO documents (url, lang, fetched_at) VALUES ('x', 'de', 'now')",
        )
        self._doc(conn)
        _refuses(conn, "UPDATE documents SET lang = 'de' WHERE doc_id = 1")
        assert conn.execute("SELECT lang FROM documents").fetchone() == ("ja",)

    def test_chunks_negative_chunk_index_is_refused(self) -> None:
        conn = self._conn()
        self._doc(conn)
        _refuses(
            conn,
            "INSERT INTO chunks (doc_id, chunk_index, content) VALUES (1, -1, 'b')",
        )
        conn.execute(
            "INSERT INTO chunks (chunk_id, doc_id, chunk_index, content) VALUES (1, 1, 0, 'b')"
        )
        _refuses(conn, "UPDATE chunks SET chunk_index = -1 WHERE chunk_id = 1")
        assert conn.execute("SELECT chunk_index FROM chunks").fetchone() == (0,)

    def test_chunks_chunk_type_outside_vocabulary_is_refused(self) -> None:
        conn = self._conn()
        self._doc(conn)
        _refuses(
            conn,
            "INSERT INTO chunks (doc_id, chunk_index, content, chunk_type)"
            " VALUES (1, 0, 'b', 'image')",
        )
        conn.execute(
            "INSERT INTO chunks (chunk_id, doc_id, chunk_index, content, chunk_type)"
            " VALUES (1, 1, 0, 'b', 'code')"
        )
        _refuses(conn, "UPDATE chunks SET chunk_type = 'image' WHERE chunk_id = 1")
        assert conn.execute("SELECT chunk_type FROM chunks").fetchone() == ("code",)

    def test_chunks_empty_content_is_refused(self) -> None:
        conn = self._conn()
        self._doc(conn)
        _refuses(
            conn, "INSERT INTO chunks (doc_id, chunk_index, content) VALUES (1, 0, '')"
        )
        conn.execute(
            "INSERT INTO chunks (chunk_id, doc_id, chunk_index, content) VALUES (1, 1, 0, 'b')"
        )
        _refuses(conn, "UPDATE chunks SET content = '' WHERE chunk_id = 1")
        assert conn.execute("SELECT content FROM chunks").fetchone() == ("b",)


class TestSessionCheckConstraints:
    """CHECK constraints of the Episodic tables, built without the vector table.

    Owning layer: the memory writer validates event type, state, recurrence,
    importance and relation type in Python first (vocabularies in
    `shared.episodic_values`); the DDL CHECK is the backstop pinned here.
    """

    def _conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(":memory:")
        conn.executescript(build_session_schema_sql(384, vector_enabled=False))
        conn.execute("PRAGMA foreign_keys=ON")
        return conn

    @staticmethod
    def _event(conn: sqlite3.Connection, event_id: str = "e1") -> None:
        conn.execute(
            "INSERT INTO episodic_events (event_id, event_type, content)"
            " VALUES (?, ?, 'c')",
            (event_id, EVENT_TYPE_VALUES[0]),
        )

    def test_event_type_outside_vocabulary_is_refused(self) -> None:
        conn = self._conn()
        bad = "not_an_event_type"
        assert bad not in EVENT_TYPE_VALUES
        _refuses(
            conn,
            "INSERT INTO episodic_events (event_id, event_type, content) VALUES ('x', ?, 'c')",
            (bad,),
        )
        self._event(conn)
        _refuses(conn, "UPDATE episodic_events SET event_type = ?", (bad,))
        assert conn.execute("SELECT event_type FROM episodic_events").fetchone() == (
            EVENT_TYPE_VALUES[0],
        )

    def test_resolution_state_outside_vocabulary_is_refused(self) -> None:
        conn = self._conn()
        bad = "not_a_state"
        assert bad not in RESOLUTION_STATE_VALUES
        _refuses(
            conn,
            "INSERT INTO episodic_events (event_id, event_type, resolution_state, content)"
            " VALUES ('x', ?, ?, 'c')",
            (EVENT_TYPE_VALUES[0], bad),
        )
        self._event(conn)
        before = conn.execute("SELECT resolution_state FROM episodic_events").fetchone()
        _refuses(conn, "UPDATE episodic_events SET resolution_state = ?", (bad,))
        assert (
            conn.execute("SELECT resolution_state FROM episodic_events").fetchone()
            == before
        )

    def test_recurrence_below_one_is_refused(self) -> None:
        conn = self._conn()
        _refuses(
            conn,
            "INSERT INTO episodic_events (event_id, event_type, content, recurrence)"
            " VALUES ('x', ?, 'c', 0)",
            (EVENT_TYPE_VALUES[0],),
        )
        self._event(conn)
        _refuses(conn, "UPDATE episodic_events SET recurrence = 0")
        assert conn.execute("SELECT recurrence FROM episodic_events").fetchone() == (1,)

    def test_importance_outside_unit_interval_is_refused(self) -> None:
        conn = self._conn()
        _refuses(
            conn,
            "INSERT INTO episodic_events (event_id, event_type, content, importance)"
            " VALUES ('x', ?, 'c', 1.5)",
            (EVENT_TYPE_VALUES[0],),
        )
        self._event(conn)
        _refuses(conn, "UPDATE episodic_events SET importance = 1.5")
        assert conn.execute("SELECT importance FROM episodic_events").fetchone() == (
            0.5,
        )

    def test_relation_type_outside_vocabulary_is_refused(self) -> None:
        conn = self._conn()
        bad = "not_a_relation"
        assert bad not in RELATION_TYPE_VALUES
        self._event(conn, "e1")
        self._event(conn, "e2")
        _refuses(
            conn,
            "INSERT INTO episodic_relations (source_event_id, target_event_id, relation_type)"
            " VALUES ('e1', 'e2', ?)",
            (bad,),
        )
        conn.execute(
            "INSERT INTO episodic_relations (source_event_id, target_event_id, relation_type)"
            " VALUES ('e1', 'e2', ?)",
            (RELATION_TYPE_VALUES[0],),
        )
        _refuses(conn, "UPDATE episodic_relations SET relation_type = ?", (bad,))
        assert conn.execute(
            "SELECT relation_type FROM episodic_relations"
        ).fetchone() == (RELATION_TYPE_VALUES[0],)


class TestWorkflowIdempotencyCheckConstraints:
    """CHECK constraints of the idempotency tables in the workflow store.

    Owning layer: `agent.workflow.models.TOOL_CALL_STATES` is the primary
    vocabulary (the equality pin lives in `TestWorkflowStatusCheckConstraints`);
    the owner guard `length(owner_id) > 0` is DDL-only. Both are pinned here with
    violation attempts.
    """

    _NOW = "2026-01-01T00:00:00+00:00"

    def _conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(":memory:")
        conn.executescript(build_workflow_schema_sql())
        conn.execute("PRAGMA foreign_keys=ON")
        return conn

    def test_tool_call_state_outside_vocabulary_is_refused(self) -> None:
        conn = self._conn()
        _refuses(
            conn,
            "INSERT INTO tool_call_state VALUES ('k', 't', 'tool', 'running', 'r', 'h', 1.0, 1.0)",
        )
        conn.execute(
            "INSERT INTO tool_call_state VALUES ('k', 't', 'tool', 'pending', 'r', 'h', 1.0, 1.0)"
        )
        _refuses(conn, "UPDATE tool_call_state SET state = 'running'")
        assert conn.execute("SELECT state FROM tool_call_state").fetchone() == (
            "pending",
        )

    def test_attempt_empty_owner_is_refused(self) -> None:
        conn = self._conn()
        conn.execute(
            "INSERT INTO tasks VALUES (?,?,?,?,?,?,?,?,?)",
            ("t1", "s1", None, 1, "1.0.0", "pending", "n1", self._NOW, self._NOW),
        )
        insert = (
            "INSERT INTO attempts (attempt_id, task_id, stage_id, status, started_at,"
            " ended_at, error_msg, owner_id, lease_expires_at) VALUES (?,?,?,?,?,?,?,?,?)"
        )
        _refuses(
            conn,
            insert,
            ("a1", "t1", "plan", "running", self._NOW, None, None, "", self._NOW),
        )
        conn.execute(
            insert,
            ("a1", "t1", "plan", "running", self._NOW, None, None, "host", self._NOW),
        )
        _refuses(conn, "UPDATE attempts SET owner_id = ''")
        assert conn.execute("SELECT owner_id FROM attempts").fetchone() == ("host",)


class TestWorkflowSchemaNoMarkers:
    """Fresh workflow databases carry no marker tables and no version rows (AC-002)."""

    def test_canonical_builder_emits_no_marker_tables(self) -> None:
        from db.schema_sql import build_workflow_schema_sql

        ddl = build_workflow_schema_sql()
        assert "schema_migrations" not in ddl
        assert "workflow_schema_version" not in ddl

    def test_fresh_creation_has_no_marker_tables_or_rows(self, tmp_path: Path) -> None:
        db_file = tmp_path / "first_run.sqlite"
        _create_workflow_db(db_file)
        _create_workflow_db(db_file)  # re-run stays a no-op
        conn = sqlite3.connect(str(db_file))
        try:
            tables = _table_names(conn)
            assert "workflow_schema_version" not in tables
            assert "schema_migrations" not in tables
        finally:
            conn.close()

    def test_new_database_has_no_approvals_table(self, tmp_path: Path) -> None:
        db_file = tmp_path / "new_workflow.sqlite"
        _create_workflow_db(db_file)
        conn = sqlite3.connect(str(db_file))
        tables = _table_names(conn)
        conn.close()
        assert "approvals" not in tables
        assert {"tasks", "attempts", "processed_events", "artifacts"} <= tables


class TestCreatePathMarkerAbsence:
    """Fresh workflow databases carry no marker tables or baseline rows;
    recreate-only rag/session domains carry none either (REQ-002 / AC-002)."""

    def test_workflow_fresh_creation_has_no_marker_tables(self, tmp_path: Path) -> None:
        db_file = tmp_path / "ledger_workflow.sqlite"
        _create_workflow_db(db_file)
        conn = sqlite3.connect(str(db_file))
        try:
            assert "schema_migrations" not in _table_names(conn)
            assert "workflow_schema_version" not in _table_names(conn)
        finally:
            conn.close()

    def test_rag_fresh_creation_has_no_ledger(
        self, rag_tmp_db: sqlite3.Connection
    ) -> None:
        assert "schema_migrations" not in _table_names(rag_tmp_db)

    def test_session_fresh_creation_has_no_ledger(
        self, session_tmp_db: sqlite3.Connection
    ) -> None:
        assert "schema_migrations" not in _table_names(session_tmp_db)


class TestRagSchemaColumnIntegrity:
    """Verify NOT NULL enforcement on the four target columns via real INSERT."""

    @pytest.fixture()
    def rag_conn(self, tmp_path: Path) -> sqlite3.Connection:
        db_file = tmp_path / "rag_integrity.sqlite"
        conn = sqlite3.connect(str(db_file))
        conn.executescript(_RAG_SCHEMA_NO_VEC0)
        return conn

    def test_insert_documents_without_fetched_at_raises(
        self, rag_conn: sqlite3.Connection
    ) -> None:
        with pytest.raises(sqlite3.IntegrityError):
            rag_conn.execute(
                "INSERT INTO documents(url, title, lang, etag, last_modified, chunking_strategy)"
                " VALUES(?, ?, ?, ?, ?, ?)",
                (_DOC_URL, "Test", "ja", _ETAG, _LAST_MODIFIED, _CHUNKING_STRATEGY),
            )

    def test_insert_documents_without_chunking_strategy_raises(
        self, rag_conn: sqlite3.Connection
    ) -> None:
        with pytest.raises(sqlite3.IntegrityError):
            rag_conn.execute(
                "INSERT INTO documents(url, title, lang, fetched_at, etag, last_modified)"
                " VALUES(?, ?, ?, ?, ?, ?)",
                (_DOC_URL, "Test", "ja", _FETCHED_AT, _ETAG, _LAST_MODIFIED),
            )

    def test_insert_chunks_without_chunk_type_raises(
        self, rag_conn: sqlite3.Connection
    ) -> None:
        doc_id = rag_conn.execute(
            "INSERT INTO documents(url, title, lang, fetched_at, etag, last_modified, chunking_strategy)"
            " VALUES(?, ?, ?, ?, ?, ?, ?) RETURNING doc_id",
            (
                _DOC_URL,
                "Test",
                "ja",
                _FETCHED_AT,
                _ETAG,
                _LAST_MODIFIED,
                _CHUNKING_STRATEGY,
            ),
        ).fetchone()[0]
        with pytest.raises(sqlite3.IntegrityError):
            rag_conn.execute(
                "INSERT INTO chunks(doc_id, chunk_index, content, normalized_content, source_file)"
                " VALUES(?, ?, ?, ?, ?)",
                (doc_id, _CHUNK_INDEX, _CHUNK_CONTENT, _NORMALIZED_CONTENT, ""),
            )

    def test_insert_chunks_without_source_file_raises(
        self, rag_conn: sqlite3.Connection
    ) -> None:
        doc_id = rag_conn.execute(
            "INSERT INTO documents(url, title, lang, fetched_at, etag, last_modified, chunking_strategy)"
            " VALUES(?, ?, ?, ?, ?, ?, ?) RETURNING doc_id",
            (
                _DOC_URL,
                "Test",
                "ja",
                _FETCHED_AT,
                _ETAG,
                _LAST_MODIFIED,
                _CHUNKING_STRATEGY,
            ),
        ).fetchone()[0]
        with pytest.raises(sqlite3.IntegrityError):
            rag_conn.execute(
                "INSERT INTO chunks(doc_id, chunk_index, content, normalized_content, chunk_type)"
                " VALUES(?, ?, ?, ?, ?)",
                (doc_id, _CHUNK_INDEX, _CHUNK_CONTENT, _NORMALIZED_CONTENT, "text"),
            )

    def test_nullable_columns_still_accept_null(
        self, rag_conn: sqlite3.Connection
    ) -> None:
        # Documents: etag and last_modified are nullable.
        rag_conn.execute(
            "INSERT INTO documents(url, title, lang, fetched_at, etag, last_modified, chunking_strategy)"
            " VALUES(?, ?, ?, ?, ?, ?, ?)",
            (_DOC_URL, "NullDoc", "ja", _FETCHED_AT, None, None, _CHUNKING_STRATEGY),
        )
        row = rag_conn.execute(
            "SELECT etag, last_modified FROM documents WHERE url=? AND title=?",
            (_DOC_URL, "NullDoc"),
        ).fetchone()
        assert row[0] is None
        assert row[1] is None

        # Chunks: normalized_content is nullable.
        doc_id = rag_conn.execute(
            "INSERT INTO documents(url, title, lang, fetched_at, etag, last_modified, chunking_strategy)"
            " VALUES(?, ?, ?, ?, ?, ?, ?) RETURNING doc_id",
            (
                "http://null.example.com",
                "NullChunk",
                "ja",
                _FETCHED_AT,
                None,
                None,
                _CHUNKING_STRATEGY,
            ),
        ).fetchone()[0]
        rag_conn.execute(
            "INSERT INTO chunks(doc_id, chunk_index, content, normalized_content, chunk_type, source_file)"
            " VALUES(?, ?, ?, ?, ?, ?)",
            (doc_id, _CHUNK_INDEX, _CHUNK_CONTENT, None, "text", ""),
        )
        row = rag_conn.execute(
            "SELECT normalized_content FROM chunks WHERE chunk_index=?", (_CHUNK_INDEX,)
        ).fetchone()
        assert row[0] is None


# ── timestamp defaults ────────────────────────────────────────────────────────────


class TestTimestampDefaults:
    """Verify that all DEFAULT timestamps use strftime('%Y-%m-%dT%H:%M:%SZ', 'now')."""

    def test_rag_schema_timestamps(self, tmp_path: Path) -> None:
        db_file = tmp_path / "rag_ts.sqlite"
        cfg = _make_db_config(db_file, "rag")
        with (
            patch(
                "db.schema_sql.build_rag_schema_sql",
                return_value=_RAG_SCHEMA_NO_VEC0,
            ),
            patch.object(SQLiteHelper, "_load_vec_extension", return_value=None),
        ):
            cs.create_rag_schema(cfg)
        conn = sqlite3.connect(str(db_file))
        info = conn.execute("PRAGMA table_info(documents)").fetchall()
        for row in info:
            col_name = row[1]
            default = row[4]
            if col_name == "fetched_at":
                # fetched_at no longer has a DEFAULT after the plan's removal
                assert default is None
        conn.close()

    def test_session_schema_timestamps(self, tmp_path: Path) -> None:
        db_file = tmp_path / "session_ts.sqlite"
        cfg = _make_db_config(db_file, "session")
        with (
            patch(
                "db.schema_sql.build_session_schema_sql",
                return_value=_SESSION_SCHEMA_NO_VEC0,
            ),
            patch.object(SQLiteHelper, "_load_vec_extension", return_value=None),
        ):
            cs.create_session_schema(cfg)
        conn = sqlite3.connect(str(db_file))
        for table in (
            "sessions",
            "messages",
            "session_diagnostics",
        ):
            info = conn.execute(f"PRAGMA table_info({table})").fetchall()
            for row in info:
                col_name = row[1]
                default = row[4]
                if col_name.endswith("_at"):
                    assert default is not None, f"{table}.{col_name} has no DEFAULT"
                    assert "datetime('now')" not in (default or ""), (
                        f"{table}.{col_name} uses datetime('now')"
                    )
        conn.close()

    def test_workflow_schema_timestamps(self, tmp_path: Path) -> None:
        db_file = tmp_path / "workflow_ts.sqlite"
        cfg = _make_db_config(db_file, "workflow")
        # The real workflow DDL has no vec0 dependency, so it is checked as-is;
        # the database path is redirected so no test ever writes under /opt/llm.
        cs.create_workflow_schema(cfg)
        conn = sqlite3.connect(str(db_file))
        for table in (
            "tasks",
            "attempts",
            "processed_events",
            "artifacts",
        ):
            info = conn.execute(f"PRAGMA table_info({table})").fetchall()
            assert info, f"{table} was not created in the temporary database"
            for row in info:
                col_name = row[1]
                default = row[4]
                not_null = row[3]
                # Server-generated timestamps on NOT NULL _at columns carry a
                # DEFAULT; lease_expires_at is a client-computed deadline with no
                # server default, so it is excluded here.
                if (
                    col_name.endswith("_at")
                    and not_null
                    and col_name != "lease_expires_at"
                ):
                    assert default is not None, f"{table}.{col_name} has no DEFAULT"
                    assert "datetime('now')" not in (default or ""), (
                        f"{table}.{col_name} uses datetime('now')"
                    )
        conn.close()


# ── EventBus schema fingerprint validator (REQ-001: shape gate independent of user_version) ──


_CANONICAL_EVENTBUS_DDL = eventbus_schema_sql()


def _apply_eventbus_ddl(ddl: str) -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.executescript(ddl)
    return conn


class TestEventbusSchemaFingerprint:
    """The shared fingerprint validator accepts a canonical EventBus database and
    rejects any structural deviation, even when the structural check alone proves
    the shape (no user_version involved)."""

    def test_canonical_database_matches_expected_fingerprint(
        self, tmp_path: Path
    ) -> None:
        """A database built from schema.sql matches expected_fingerprint() exactly."""
        db_file = tmp_path / "eventbus_fingerprint.sqlite"
        raw = sqlite3.connect(str(db_file))
        raw.executescript(_CANONICAL_EVENTBUS_DDL)
        raw.close()
        conn = sqlite3.connect(str(db_file))
        try:
            assert_matches(conn, _CANONICAL_EVENTBUS_DDL)
            assert build_fingerprint(conn) == expected_fingerprint(
                _CANONICAL_EVENTBUS_DDL
            )
        finally:
            conn.close()

    def test_in_memory_apply_matches_disk_apply(self) -> None:
        """apply_ddl_in_memory() and a disk apply of the same DDL fingerprint identically."""
        disk = _apply_eventbus_ddl(_CANONICAL_EVENTBUS_DDL)
        try:
            assert build_fingerprint(disk) == build_fingerprint(
                apply_ddl_in_memory(_CANONICAL_EVENTBUS_DDL)
            )
        finally:
            disk.close()

    def test_missing_column_raises(self) -> None:
        ddl = _CANONICAL_EVENTBUS_DDL.replace(
            "    acked                          INTEGER NOT NULL DEFAULT 0,\n", ""
        ).replace(
            "CREATE INDEX IF NOT EXISTS idx_consumer_delivery_consumer_ack\n"
            "    ON consumer_delivery(consumer_id, acked);",
            "",
        )
        conn = _apply_eventbus_ddl(ddl)
        try:
            with pytest.raises(RuntimeError, match="consumer_delivery: columns differ"):
                assert_matches(
                    conn, _CANONICAL_EVENTBUS_DDL, label="test-missing-column"
                )
        finally:
            conn.close()

    def test_missing_index_raises(self) -> None:
        ddl = _CANONICAL_EVENTBUS_DDL.replace(
            "CREATE INDEX IF NOT EXISTS idx_events_dlq_seq ON events(dlq_at, seq);", ""
        )
        conn = _apply_eventbus_ddl(ddl)
        try:
            with pytest.raises(RuntimeError, match="events: indexes differ"):
                assert_matches(
                    conn, _CANONICAL_EVENTBUS_DDL, label="test-missing-index"
                )
        finally:
            conn.close()

    def test_missing_redelivered_from_index_raises(self) -> None:
        """The fingerprint layer sees the redelivery-uniqueness index: removing it
        from the canonical DDL fails the shape gate (REQ-004)."""
        ddl = _CANONICAL_EVENTBUS_DDL.replace(
            "CREATE UNIQUE INDEX IF NOT EXISTS idx_events_redelivered_from "
            "ON events(redelivered_from) WHERE redelivered_from IS NOT NULL;",
            "",
        )
        conn = _apply_eventbus_ddl(ddl)
        try:
            with pytest.raises(RuntimeError, match="events: indexes differ"):
                assert_matches(
                    conn,
                    _CANONICAL_EVENTBUS_DDL,
                    label="test-missing-redelivered-index",
                )
        finally:
            conn.close()

    def test_changed_nullability_raises(self) -> None:
        ddl = _CANONICAL_EVENTBUS_DDL.replace(
            "    topic                  TEXT    NOT NULL,",
            "    topic                  TEXT,",
        )
        conn = _apply_eventbus_ddl(ddl)
        try:
            with pytest.raises(RuntimeError, match="events: columns differ"):
                assert_matches(
                    conn, _CANONICAL_EVENTBUS_DDL, label="test-changed-nullability"
                )
        finally:
            conn.close()

    def test_changed_default_raises(self) -> None:
        """A database whose published_at still carries the removed strftime default
        (the pre-v3 shape) is rejected by the fingerprint gate."""
        ddl = _CANONICAL_EVENTBUS_DDL.replace(
            "    published_at           TEXT    NOT NULL,",
            "    published_at           TEXT    NOT NULL DEFAULT "
            "(strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),",
        )
        conn = _apply_eventbus_ddl(ddl)
        try:
            with pytest.raises(RuntimeError, match="events: columns differ"):
                assert_matches(
                    conn, _CANONICAL_EVENTBUS_DDL, label="test-changed-default"
                )
        finally:
            conn.close()

    def test_extra_column_raises(self) -> None:
        ddl = _CANONICAL_EVENTBUS_DDL.replace(
            "    dlq_at                 TEXT\n);",
            "    dlq_at                 TEXT,\n"
            "    created_at             TIMESTAMP DEFAULT CURRENT_TIMESTAMP\n);",
        )
        # Fail loudly if the anchor above ever drifts: a no-op replace would
        # otherwise pass this test without injecting the extra column.
        assert ddl != _CANONICAL_EVENTBUS_DDL
        conn = _apply_eventbus_ddl(ddl)
        try:
            with pytest.raises(RuntimeError, match="events: columns differ"):
                assert_matches(conn, _CANONICAL_EVENTBUS_DDL, label="test-extra-column")
        finally:
            conn.close()

    def test_missing_table_raises(self) -> None:
        ddl = _CANONICAL_EVENTBUS_DDL.replace(
            "CREATE TABLE IF NOT EXISTS consumer_offsets (\n"
            "    consumer_id          TEXT    PRIMARY KEY,\n"
            "    offset               INTEGER NOT NULL DEFAULT 0\n"
            ");",
            "",
        )
        conn = _apply_eventbus_ddl(ddl)
        try:
            with pytest.raises(RuntimeError, match="missing table 'consumer_offsets'"):
                assert_matches(
                    conn, _CANONICAL_EVENTBUS_DDL, label="test-missing-table"
                )
        finally:
            conn.close()

    def test_extra_table_raises(self) -> None:
        ddl = (
            _CANONICAL_EVENTBUS_DDL
            + "\nCREATE TABLE audit_log (id INTEGER PRIMARY KEY);"
        )
        conn = _apply_eventbus_ddl(ddl)
        try:
            with pytest.raises(RuntimeError, match="unexpected table 'audit_log'"):
                assert_matches(conn, _CANONICAL_EVENTBUS_DDL, label="test-extra-table")
        finally:
            conn.close()

    def test_changed_table_level_constraint_raises(self) -> None:
        """Dropping the composite primary key changes both columns and table-level
        constraints; the validator must reject it."""
        ddl = _CANONICAL_EVENTBUS_DDL.replace(
            "    consumer_last_nack_attempt     TEXT,\n"
            "    PRIMARY KEY (consumer_id, event_id)\n"
            ");",
            "    consumer_last_nack_attempt     TEXT\n);",
        )
        conn = _apply_eventbus_ddl(ddl)
        try:
            with pytest.raises(RuntimeError, match="consumer_delivery.*differ"):
                assert_matches(
                    conn, _CANONICAL_EVENTBUS_DDL, label="test-changed-constraint"
                )
        finally:
            conn.close()

    def test_extra_foreign_key_raises(self) -> None:
        ddl = _CANONICAL_EVENTBUS_DDL.replace(
            "    consumer_last_nack_attempt     TEXT,\n"
            "    PRIMARY KEY (consumer_id, event_id)\n"
            ");",
            "    consumer_last_nack_attempt     TEXT,\n"
            "    PRIMARY KEY (consumer_id, event_id),\n"
            "    FOREIGN KEY (event_id) REFERENCES events(event_id)\n"
            ");",
        )
        conn = _apply_eventbus_ddl(ddl)
        try:
            with pytest.raises(
                RuntimeError, match="consumer_delivery: foreign keys differ"
            ):
                assert_matches(
                    conn, _CANONICAL_EVENTBUS_DDL, label="test-extra-foreign-key"
                )
        finally:
            conn.close()

    def test_init_path_refuses_shape_drift(self, tmp_path: Path) -> None:
        """A drifted on-disk database is refused by the eventbus init path: with the
        version gate gone, fingerprint drift is the only (and sufficient) gate."""
        db_file = tmp_path / "eventbus_drift.sqlite"
        raw = sqlite3.connect(str(db_file))
        raw.executescript(_CANONICAL_EVENTBUS_DDL)
        raw.execute("CREATE TABLE audit_log (id INTEGER PRIMARY KEY)")
        raw.commit()
        raw.close()
        conn = sqlite3.connect(str(db_file))
        try:
            with pytest.raises(RuntimeError, match="unexpected table 'audit_log'"):
                eventbus_init_schema(conn)
        finally:
            conn.close()


# ── DDL error propagation (behavior lock for the refactor extracting the shared ────
# try/except/log/raise pattern out of the four create_*_schema functions) ─────────


class TestSchemaDdlErrorPropagation:
    """Lock the DDL-execution error path shared by all create_*_schema functions:
    a sqlite3.OperationalError raised while executing the DDL script must be logged
    with the schema-specific label and re-raised unchanged (not swallowed)."""

    def test_create_rag_schema_propagates_and_logs(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        db_file = tmp_path / "rag_bad.sqlite"
        cfg = _make_db_config(db_file, "rag")
        with (
            patch("db.schema_sql.build_rag_schema_sql", return_value="NOT VALID SQL;"),
            patch.object(SQLiteHelper, "_load_vec_extension", return_value=None),
            caplog.at_level(logging.ERROR, logger="db.create_schema"),
        ):
            with pytest.raises(sqlite3.OperationalError):
                cs.create_rag_schema(cfg)
        assert "Failed to execute RAG schema DDL" in caplog.text

    def test_create_session_schema_propagates_and_logs(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        db_file = tmp_path / "session_bad.sqlite"
        cfg = _make_db_config(db_file, "session")
        with (
            patch(
                "db.schema_sql.build_session_schema_sql",
                return_value="NOT VALID SQL;",
            ),
            patch.object(SQLiteHelper, "_load_vec_extension", return_value=None),
            caplog.at_level(logging.ERROR, logger="db.create_schema"),
        ):
            with pytest.raises(sqlite3.OperationalError):
                cs.create_session_schema(cfg)
        assert "Failed to execute session schema DDL" in caplog.text

    def test_create_workflow_schema_propagates_and_logs(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        db_file = tmp_path / "workflow_bad.sqlite"
        cfg = DbConfig(
            rag_db_path="/tmp/rag.sqlite",
            session_db_path="/tmp/session.sqlite",
            workflow_db_path=str(db_file),
        )
        with (
            patch(
                "db.schema_sql.build_workflow_schema_sql",
                return_value="NOT VALID SQL;",
            ),
            caplog.at_level(logging.ERROR, logger="db.create_schema"),
        ):
            with pytest.raises(sqlite3.OperationalError):
                cs.create_workflow_schema(cfg)
        assert "Failed to execute workflow schema DDL" in caplog.text


class TestCreateSchemaWrapper:
    """Lock create_schema()'s convenience-wrapper behavior: calls all three
    schema-creation functions, in order, exactly once each."""

    def test_calls_all_three_in_order(self) -> None:
        calls: list[str] = []
        with (
            patch(
                "db.create_schema.create_rag_schema",
                side_effect=lambda _cfg: calls.append("rag"),
            ),
            patch(
                "db.create_schema.create_session_schema",
                side_effect=lambda _cfg: calls.append("session"),
            ),
            patch(
                "db.create_schema.create_workflow_schema",
                side_effect=lambda _cfg: calls.append("workflow"),
            ),
        ):
            # The wrapper takes the typed configuration from its caller and passes it to each
            # domain builder; the order is what this test pins.
            cs.create_schema(MIN_DB_CONFIG)
        assert calls == ["rag", "session", "workflow"]


# ── Validate-first gate (REQ-003): existing databases are fingerprinted before any DDL ──


class TestValidateFirstGate:
    """create_*_schema() fingerprints an existing database (primary table present)
    against the canonical DDL and refuses any drift without writing, leaving the
    file exactly as it was (archive-and-recreate path)."""

    def test_rag_existing_column_drift_is_refused_unchanged(
        self, tmp_path: Path
    ) -> None:
        db_file = tmp_path / "rag_gate.sqlite"
        cfg = _make_db_config(db_file, "rag")
        patches = (
            patch(
                "db.schema_sql.build_rag_schema_sql",
                return_value=_RAG_SCHEMA_NO_VEC0,
            ),
            patch.object(SQLiteHelper, "_load_vec_extension", return_value=None),
        )
        with ExitStack() as stack:
            stack.enter_context(patches[0])
            stack.enter_context(patches[1])
            cs.create_rag_schema(cfg)
        conn = sqlite3.connect(str(db_file))
        conn.execute("ALTER TABLE documents ADD COLUMN drifted_extra TEXT")
        conn.commit()
        conn.close()
        with ExitStack() as stack:
            stack.enter_context(patches[0])
            stack.enter_context(patches[1])
            with pytest.raises(
                RuntimeError, match="rag.sqlite.documents: columns differ"
            ):
                cs.create_rag_schema(cfg)
        conn = sqlite3.connect(str(db_file))
        try:
            cols = {row[1] for row in conn.execute("PRAGMA table_info(documents)")}
            assert "drifted_extra" in cols  # refusal neither repaired nor extended
        finally:
            conn.close()

    def test_session_existing_extra_table_is_refused_unchanged(
        self, tmp_path: Path
    ) -> None:
        db_file = tmp_path / "session_gate.sqlite"
        cfg = _make_db_config(db_file, "session")
        patches = (
            patch(
                "db.schema_sql.build_session_schema_sql",
                return_value=_SESSION_SCHEMA_NO_VEC0,
            ),
            patch.object(SQLiteHelper, "_load_vec_extension", return_value=None),
        )
        with ExitStack() as stack:
            stack.enter_context(patches[0])
            stack.enter_context(patches[1])
            cs.create_session_schema(cfg)
        conn = sqlite3.connect(str(db_file))
        conn.execute("CREATE TABLE unexpected_gate (id INTEGER)")
        conn.commit()
        conn.close()
        with ExitStack() as stack:
            stack.enter_context(patches[0])
            stack.enter_context(patches[1])
            with pytest.raises(
                RuntimeError, match="session.sqlite: unexpected table 'unexpected_gate'"
            ):
                cs.create_session_schema(cfg)
        conn = sqlite3.connect(str(db_file))
        try:
            assert "unexpected_gate" in _table_names(conn)
        finally:
            conn.close()

    def test_session_base_only_shape_is_refused_unchanged(self, tmp_path: Path) -> None:
        """A persisted database matching only the base shape is refused, not migrated: the
        canonical tables are part of the current shape, so their absence is drift, and the file
        is left as it was for archive-and-recreate."""
        db_file = tmp_path / "session_base_gate.sqlite"
        cfg = _make_db_config(db_file, "session")
        conn = sqlite3.connect(str(db_file))
        conn.executescript(_SESSION_SCHEMA_BASE_NO_VEC0)
        conn.commit()
        conn.close()

        with ExitStack() as stack:
            stack.enter_context(
                patch(
                    "db.schema_sql.build_session_schema_sql",
                    return_value=_SESSION_SCHEMA_NO_VEC0,
                )
            )
            stack.enter_context(
                patch.object(SQLiteHelper, "_load_vec_extension", return_value=None)
            )
            with pytest.raises(RuntimeError, match="missing table 'episodic_events'"):
                cs.create_session_schema(cfg)

        conn = sqlite3.connect(str(db_file))
        try:
            assert _CANONICAL_SESSION_TABLES.isdisjoint(_table_names(conn))
        finally:
            conn.close()

    def test_workflow_existing_column_drift_is_refused_unchanged(
        self, tmp_path: Path
    ) -> None:
        db_file = tmp_path / "workflow_gate.sqlite"
        cfg = _make_db_config(db_file, "workflow")
        # The typed configuration is the whole contract here: no patch of a config load remains.
        cs.create_workflow_schema(cfg)
        conn = sqlite3.connect(str(db_file))
        conn.execute("ALTER TABLE tasks ADD COLUMN drifted_extra TEXT")
        conn.commit()
        conn.close()
        with pytest.raises(RuntimeError, match="workflow.sqlite.tasks: columns differ"):
            cs.create_workflow_schema(cfg)
        conn = sqlite3.connect(str(db_file))
        try:
            cols = {row[1] for row in conn.execute("PRAGMA table_info(tasks)")}
            assert "drifted_extra" in cols
        finally:
            conn.close()

    def test_matching_existing_database_is_accepted(self, tmp_path: Path) -> None:
        """An existing database whose shape equals the canonical DDL passes the
        gate and stays idempotent."""
        db_file = tmp_path / "workflow_gate_ok.sqlite"
        cfg = _make_db_config(db_file, "workflow")
        cs.create_workflow_schema(cfg)
        cs.create_workflow_schema(cfg)

    @staticmethod
    def _create_for_domain(domain: str, cfg: DbConfig) -> None:
        """Call the create function of `domain`, with the vec0-free DDL for rag/session."""
        if domain == "workflow":
            cs.create_workflow_schema(cfg)
            return
        builder, ddl, create = {
            "rag": ("build_rag_schema_sql", _RAG_SCHEMA_NO_VEC0, cs.create_rag_schema),
            "session": (
                "build_session_schema_sql",
                _SESSION_SCHEMA_NO_VEC0,
                cs.create_session_schema,
            ),
        }[domain]
        with (
            patch(f"db.schema_sql.{builder}", return_value=ddl),
            patch.object(SQLiteHelper, "_load_vec_extension", return_value=None),
        ):
            create(cfg)

    @pytest.mark.parametrize("domain", ["rag", "session", "workflow"])
    @pytest.mark.parametrize(
        "foreign_ddl",
        [
            "CREATE TABLE unrelated_table (x TEXT)",
            "CREATE VIEW unrelated_view AS SELECT 1 AS a",
        ],
        ids=["table", "view"],
    )
    def test_foreign_only_database_is_refused_without_adding_objects(
        self, tmp_path: Path, domain: str, foreign_ddl: str
    ) -> None:
        """REQ-001: a non-empty file without the primary table is existing, so the
        fingerprint refuses it before any DDL and no schema object is added."""
        db_file = tmp_path / f"{domain}_foreign.sqlite"
        conn = sqlite3.connect(str(db_file))
        conn.execute(foreign_ddl)
        conn.commit()
        conn.close()
        before = _schema_objects(db_file)
        with pytest.raises(RuntimeError, match="(missing|unexpected) table"):
            self._create_for_domain(domain, _make_db_config(db_file, domain))
        assert _schema_objects(db_file) == before

    @pytest.mark.parametrize(
        ("domain", "primary"),
        [("rag", "documents"), ("session", "sessions"), ("workflow", "tasks")],
    )
    @pytest.mark.parametrize("state", ["empty", "missing"])
    def test_empty_and_missing_database_are_initialized(
        self, tmp_path: Path, domain: str, primary: str, state: str
    ) -> None:
        """REQ-002: a file with no schema object stays fresh and receives the schema."""
        db_file = tmp_path / f"{domain}_{state}.sqlite"
        if state == "empty":
            db_file.touch()
        self._create_for_domain(domain, _make_db_config(db_file, domain))
        assert primary in {name for _, name in _schema_objects(db_file)}

    def test_name_like_internal_prefix_without_underscore_counts_as_existing(
        self, tmp_path: Path
    ) -> None:
        """REQ-001: a name that only looks internal (no underscore after "sqlite")
        is a user object, so the file is existing and is refused."""
        db_file = tmp_path / "workflow_prefix.sqlite"
        conn = sqlite3.connect(str(db_file))
        conn.execute("CREATE TABLE sqlitex_data (x TEXT)")
        conn.commit()
        conn.close()
        before = _schema_objects(db_file)
        with pytest.raises(RuntimeError, match="(missing|unexpected) table"):
            cs.create_workflow_schema(_make_db_config(db_file, "workflow"))
        assert _schema_objects(db_file) == before


# ── Vector schema mode (ADR-008 DD-09, DD-24) ─────────────────────────────────

# SHA-256 of the vector-enabled session DDL: an unintended byte change would make
# existing databases fail the fingerprint gate. The value includes
# `idx_messages_session`, which an existing database gets from an operator statement
# (ADR-020 DD-09).
_ENABLED_DDL_SHA256 = {
    4: "2275ccbfc5a85cdf7d29143cabacf9b54ff65725620648375ea238eaedd739d3",
    1024: "42f8ce37188496b7f84b8742fa4d0444e545f4c561246497e3ad60326e9d6771",
}


def _session_cfg(db_file: Path, *, vector_enabled: bool) -> DbConfig:
    return DbConfig(
        rag_db_path="/tmp/rag.sqlite",
        session_db_path=str(db_file),
        sqlite_vec_so="/nonexistent/vec0.so",
        session_vector_enabled=vector_enabled,
    )


class TestSessionVectorMode:
    @pytest.mark.parametrize("dims", [4, 1024])
    def test_enabled_ddl_is_byte_identical_to_the_historical_ddl(
        self, dims: int
    ) -> None:
        import hashlib

        for kwargs in ({}, {"vector_enabled": True}):
            ddl = build_session_schema_sql(dims, **kwargs)
            assert hashlib.sha256(ddl.encode()).hexdigest() == _ENABLED_DDL_SHA256[dims]

    def test_disabled_ddl_has_no_vector_table_but_keeps_the_canonical_tables(
        self,
    ) -> None:
        ddl = build_session_schema_sql(1024, vector_enabled=False)
        assert "episodic_events_vec" not in ddl
        for name in ("episodic_events", "episodic_events_fts", "episodic_relations"):
            assert name in ddl

    def test_create_session_schema_works_without_sqlite_vec_when_disabled(
        self, tmp_path: Path
    ) -> None:
        db_file = tmp_path / "session.sqlite"
        cs.create_session_schema(_session_cfg(db_file, vector_enabled=False))
        conn = sqlite3.connect(str(db_file))
        try:
            tables = _table_names(conn)
        finally:
            conn.close()
        assert _CANONICAL_SESSION_TABLES <= tables
        assert "episodic_events_vec" not in tables

    def test_disabled_creation_is_idempotent(self, tmp_path: Path) -> None:
        cfg = _session_cfg(tmp_path / "session.sqlite", vector_enabled=False)
        cs.create_session_schema(cfg)
        cs.create_session_schema(cfg)

    def test_enabled_mode_refuses_an_existing_disabled_database(
        self, tmp_path: Path
    ) -> None:
        db_file = tmp_path / "session.sqlite"
        cs.create_session_schema(_session_cfg(db_file, vector_enabled=False))
        # The enabled mode needs the extension to open, so the refusal is asserted
        # through the drift gate that runs on the open connection.
        enabled = _session_cfg(db_file, vector_enabled=True)
        with patch.object(SQLiteHelper, "_load_vec_extension", return_value=None):
            with pytest.raises(RuntimeError):
                cs.create_session_schema(enabled)

    def test_disabled_mode_refuses_an_existing_enabled_shaped_database(
        self, tmp_path: Path
    ) -> None:
        db_file = tmp_path / "session.sqlite"
        conn = sqlite3.connect(str(db_file))
        conn.executescript(
            _SESSION_SCHEMA_BASE_NO_VEC0
            + _SESSION_SCHEMA_CANONICAL_NO_VEC0
            + "CREATE TABLE episodic_events_vec (event_id TEXT PRIMARY KEY, embedding BLOB);"
        )
        conn.commit()
        conn.close()
        with pytest.raises(RuntimeError):
            cs.create_session_schema(_session_cfg(db_file, vector_enabled=False))


def test_canonical_ddl_rejects_a_domain_without_one() -> None:
    with pytest.raises(ValueError, match="eventbus"):
        canonical_ddl("eventbus")
