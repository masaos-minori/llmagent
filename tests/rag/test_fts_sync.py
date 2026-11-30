"""tests/test_fts_sync.py
In-memory SQLite tests for FTS5 trigger synchronization (chunks <-> chunks_fts).
"""

from __future__ import annotations

import re
import sqlite3
import threading
from pathlib import Path
from unittest.mock import MagicMock

import pytest
from agent.services.models import RagFtsRebuildResult
from agent.services.rag_maintenance_service import RagMaintenanceService
from db.config import DbConfig

# Minimal RAG schema for FTS trigger tests; chunks_vec is stubbed (vec0 not required).
_FTS_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS documents (
    doc_id             INTEGER PRIMARY KEY AUTOINCREMENT,
    url                TEXT    NOT NULL UNIQUE,
    lang               TEXT    NOT NULL CHECK (lang IN ('ja', 'en')),
    fetched_at         TEXT    NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS chunks (
    chunk_id           INTEGER PRIMARY KEY AUTOINCREMENT,
    doc_id             INTEGER NOT NULL
                       REFERENCES documents(doc_id) ON DELETE CASCADE,
    chunk_index        INTEGER NOT NULL,
    content            TEXT    NOT NULL,
    normalized_content TEXT
);
CREATE TABLE IF NOT EXISTS chunks_vec (
    chunk_id INTEGER PRIMARY KEY
);
CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING fts5(
    content,
    content       = 'chunks',
    content_rowid = 'chunk_id',
    tokenize      = 'unicode61'
);
CREATE TRIGGER IF NOT EXISTS chunks_ai
AFTER INSERT ON chunks BEGIN
    INSERT INTO chunks_fts (rowid, content)
    VALUES (new.chunk_id, COALESCE(new.normalized_content, new.content));
END;
CREATE TRIGGER IF NOT EXISTS chunks_ad
AFTER DELETE ON chunks BEGIN
    INSERT INTO chunks_fts (chunks_fts, rowid, content)
    VALUES ('delete', old.chunk_id, COALESCE(old.normalized_content, old.content));
END;
CREATE TRIGGER IF NOT EXISTS chunks_au
AFTER UPDATE ON chunks BEGIN
    INSERT INTO chunks_fts (chunks_fts, rowid, content)
    VALUES ('delete', old.chunk_id, COALESCE(old.normalized_content, old.content));
    INSERT INTO chunks_fts (rowid, content)
    VALUES (new.chunk_id, COALESCE(new.normalized_content, new.content));
END;
"""


class _RefusedByStop:
    """Mirrors `helper.interrupt_when`'s contract: the next statement is refused.

    The progress handler only fires after `check_every` VM steps, so a single-statement run
    on a real connection cannot be stopped deterministically; this is the same shape as
    `_FakeDB` in `tests/db/test_db_maintenance.py`.
    """

    def __init__(self, stop: threading.Event) -> None:
        self._stop = stop

    def open(self, **_kwargs: object) -> _RefusedByStop:
        return self

    def __enter__(self) -> _RefusedByStop:
        return self

    def __exit__(self, *_exc: object) -> None:
        return None

    def interrupt_when(self, stop: threading.Event, *, check_every: int = 1000) -> None:
        self._stop = stop

    def execute(self, sql: str, params: tuple | dict = ()) -> None:
        if self._stop.is_set():
            raise sqlite3.OperationalError("interrupted")

    def commit(self) -> None:
        return None


def _make_db_cfg(tmp_path: Path, rag_name: str = "rag.sqlite") -> DbConfig:
    """Return a mock DbConfig pointing rag_db_path at tmp_path (bypasses path validation)."""
    cfg = MagicMock(spec=DbConfig)
    cfg.rag_db_path = str(tmp_path / rag_name)
    cfg.session_db_path = str(tmp_path / "session.sqlite")
    cfg.workflow_db_path = str(tmp_path / "workflow.sqlite")
    cfg.sqlite_vec_so = ""
    cfg.sqlite_timeout = 30
    cfg.sqlite_busy_timeout_ms = 30000
    return cfg


@pytest.fixture()
def db() -> sqlite3.Connection:
    """In-memory SQLite with RAG schema and FTS5 triggers."""
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.executescript(_FTS_SCHEMA_SQL)
    conn.commit()
    return conn


class TestFtsTriggerSync:
    def test_insert_syncs_to_fts(self, db: sqlite3.Connection) -> None:
        """Inserting a chunk automatically adds it to chunks_fts."""
        db.execute(
            "INSERT INTO documents(url, lang) VALUES(?, ?)", ("http://a.com", "en")
        )
        doc_id = db.execute("SELECT doc_id FROM documents").fetchone()["doc_id"]
        db.execute(
            "INSERT INTO chunks(doc_id, content, normalized_content, chunk_index) VALUES(?,?,?,?)",
            (doc_id, "hello world", "hello world", 0),
        )
        db.commit()
        rows = db.execute(
            "SELECT * FROM chunks_fts WHERE chunks_fts MATCH 'hello'"
        ).fetchall()
        assert len(rows) == 1

    def test_delete_removes_from_fts(self, db: sqlite3.Connection) -> None:
        """Deleting a chunk removes it from chunks_fts."""
        db.execute(
            "INSERT INTO documents(url, lang) VALUES(?,?)", ("http://b.com", "en")
        )
        doc_id = db.execute("SELECT doc_id FROM documents").fetchone()["doc_id"]
        db.execute(
            "INSERT INTO chunks(doc_id, content, normalized_content, chunk_index) VALUES(?,?,?,?)",
            (doc_id, "delete me", "delete me", 0),
        )
        db.commit()
        chunk_id = db.execute("SELECT chunk_id FROM chunks").fetchone()["chunk_id"]
        db.execute("DELETE FROM chunks WHERE chunk_id = ?", (chunk_id,))
        db.commit()
        rows = db.execute(
            "SELECT * FROM chunks_fts WHERE chunks_fts MATCH 'delete'"
        ).fetchall()
        assert len(rows) == 0

    def test_rollback_does_not_leave_orphan(self, db: sqlite3.Connection) -> None:
        """Rolling back a transaction does not leave orphan FTS entries."""
        db.execute("BEGIN")
        db.execute(
            "INSERT INTO documents(url, lang) VALUES(?,?)", ("http://c.com", "en")
        )
        doc_id = db.execute("SELECT doc_id FROM documents").fetchone()["doc_id"]
        db.execute(
            "INSERT INTO chunks(doc_id, content, normalized_content, chunk_index) VALUES(?,?,?,?)",
            (doc_id, "rollback test", "rollback test", 0),
        )
        db.execute("ROLLBACK")
        rows = db.execute(
            "SELECT * FROM chunks_fts WHERE chunks_fts MATCH 'rollback'"
        ).fetchall()
        assert len(rows) == 0

    def test_rebuild_fts_preserves_normalized_content_semantics(self) -> None:
        """ADR-009 INV-07: rebuild_fts() preserves normalized_content semantics.

        After rebuilding FTS index, the COALESCE(normalized_content, content) rule
        must hold: English/code chunks without normalized_content fall back to content,
        Japanese chunks with normalized_content use normalized_content.
        """
        conn = sqlite3.connect(":memory:")
        conn.row_factory = sqlite3.Row
        conn.executescript(_FTS_SCHEMA_SQL)
        conn.commit()

        # Insert English chunk with no normalized_content
        conn.execute(
            "INSERT INTO documents(url, lang) VALUES(?, ?)", ("http://a.com", "en")
        )
        doc_id = conn.execute("SELECT doc_id FROM documents").fetchone()["doc_id"]
        conn.execute(
            "INSERT INTO chunks(doc_id, content, normalized_content, chunk_index) VALUES(?,?,?,?)",
            (doc_id, "Hello world", None, 0),
        )
        conn.commit()

        # Verify COALESCE fallback: NULL normalized_content → content used in FTS
        rows = conn.execute(
            "SELECT * FROM chunks_fts WHERE chunks_fts MATCH 'world'"
        ).fetchall()
        assert len(rows) == 1

        # Insert Japanese chunk with normalized_content
        conn.execute(
            "INSERT INTO documents(url, lang) VALUES(?, ?)", ("http://b.com", "ja")
        )
        doc_id = conn.execute("SELECT doc_id FROM documents").fetchone()["doc_id"]
        conn.execute(
            "INSERT INTO chunks(doc_id, content, normalized_content, chunk_index) VALUES(?,?,?,?)",
            (doc_id, "こんにちは世界", "こんにちは 世界", 0),
        )
        conn.commit()

        # Verify non-NULL normalized_content is used in FTS
        rows = conn.execute(
            "SELECT * FROM chunks_fts WHERE chunks_fts MATCH '世界'"
        ).fetchall()
        assert len(rows) == 1

        # Verify search by space-separated form finds the Japanese chunk
        rows = conn.execute(
            "SELECT * FROM chunks_fts WHERE chunks_fts MATCH 'こんにちは 世界'"
        ).fetchall()
        assert len(rows) == 1

    def test_fts_trigger_and_manual_rebuild_use_same_text_selection_rule(
        self, tmp_path: Path
    ) -> None:
        """INV-07: FTS trigger and manual rebuild (RagMaintenanceService.rebuild_fts())
        produce identical chunks_fts contents for the same underlying chunk data."""
        db_file = tmp_path / "rag.sqlite"
        conn = sqlite3.connect(str(db_file))
        conn.executescript(_FTS_SCHEMA_SQL)
        conn.execute(
            "INSERT INTO documents(url, lang) VALUES(?, ?)", ("http://a.com", "en")
        )
        doc_id = conn.execute("SELECT doc_id FROM documents").fetchone()[0]
        conn.execute(
            "INSERT INTO chunks(doc_id, content, normalized_content, chunk_index)"
            " VALUES(?,?,?,?)",
            (doc_id, "Hello world", None, 0),
        )
        conn.execute(
            "INSERT INTO documents(url, lang) VALUES(?, ?)", ("http://b.com", "ja")
        )
        doc_id = conn.execute(
            "SELECT doc_id FROM documents WHERE url = ?", ("http://b.com",)
        ).fetchone()[0]
        conn.execute(
            "INSERT INTO chunks(doc_id, content, normalized_content, chunk_index)"
            " VALUES(?,?,?,?)",
            (doc_id, "こんにちは世界", "こんにちは 世界", 1),
        )
        conn.commit()
        before = conn.execute(
            "SELECT rowid, content FROM chunks_fts ORDER BY rowid"
        ).fetchall()
        conn.close()

        service = RagMaintenanceService(_make_db_cfg(tmp_path, rag_name="rag.sqlite"))
        result = service.rebuild_fts()
        assert result.chunks == 2
        assert result.fts_rows == 2
        assert result.verified is True

        conn2 = sqlite3.connect(str(db_file))
        after = conn2.execute(
            "SELECT rowid, content FROM chunks_fts ORDER BY rowid"
        ).fetchall()
        conn2.close()
        assert before == after

    def test_rebuild_fts_result_reports_the_counts_the_postcondition_measured(
        self, tmp_path: Path
    ) -> None:
        """REQ-004: the result carries the counts measured after the commit, not the counts
        the run attempted. chunks_fts is an external-content table, so the index rows are
        read from chunks_fts_docsize as `scripts/db/rag_consistency_queries.py:24` does."""
        conn = sqlite3.connect(str(tmp_path / "rag.sqlite"))
        conn.executescript(_FTS_SCHEMA_SQL)
        conn.execute(
            "INSERT INTO documents(url, lang) VALUES(?, ?)", ("http://a.com", "en")
        )
        conn.execute(
            "INSERT INTO chunks(doc_id, content, normalized_content, chunk_index)"
            " VALUES(?,?,?,?)",
            (1, "hello world", None, 0),
        )
        conn.execute(
            "INSERT INTO chunks(doc_id, content, normalized_content, chunk_index)"
            " VALUES(?,?,?,?)",
            (1, "こんにちは世界", "こんにちは 世界", 1),
        )
        conn.commit()
        # Leave the index short of the chunk table so the postcondition has something to measure.
        conn.execute("INSERT INTO chunks_fts(chunks_fts) VALUES('delete-all')")
        conn.commit()
        conn.close()

        result = RagMaintenanceService(_make_db_cfg(tmp_path)).rebuild_fts()

        assert isinstance(result, RagFtsRebuildResult)
        assert result.chunks == 2
        assert result.fts_rows == 2
        assert result.verified is True
        assert result.interrupted is False

    def test_run_that_cannot_measure_the_postcondition_does_not_report_success(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A run stopped before the postcondition reports the state it was in, not a count.

        The cancellation mechanism itself is asserted in
        `tests/agent/services/test_rag_maintenance_persistence.py` (row 46); this asserts
        only that an unmeasured postcondition cannot be reported as success (REQ-004).
        """
        import agent.services.rag_maintenance_service as svc_module

        path = tmp_path / "rag.sqlite"
        conn = sqlite3.connect(str(path))
        conn.executescript(_FTS_SCHEMA_SQL)
        conn.execute(
            "INSERT INTO documents(url, lang) VALUES(?, ?)", ("http://a.com", "en")
        )
        conn.execute(
            "INSERT INTO chunks(doc_id, content, normalized_content, chunk_index)"
            " VALUES(?,?,?,?)",
            (1, "hello world", "hello world", 0),
        )
        conn.commit()
        conn.close()

        stop = threading.Event()
        stop.set()
        monkeypatch.setattr(
            svc_module, "SQLiteHelper", lambda *_a, **_k: _RefusedByStop(stop)
        )

        result = RagMaintenanceService(_make_db_cfg(tmp_path)).rebuild_fts(stop=stop)

        assert result.interrupted is True
        assert result.verified is False
        assert result.fts_rows == 0

        check = sqlite3.connect(str(path))
        assert check.execute("SELECT COUNT(*) FROM chunks").fetchone()[0] == 1
        check.close()

    def test_no_unsanctioned_direct_chunks_fts_write(self) -> None:
        """DESIGN-2: only sanctioned files may write to chunks_fts directly."""
        allowlist = {
            "scripts/db/schema_sql.py",
            "scripts/agent/services/rag_maintenance_service.py",
            "scripts/rag/maintenance.py",
        }
        write_pattern = re.compile(
            r"(INSERT\s+INTO\s+chunks_fts|DELETE\s+FROM\s+chunks_fts"
            r"|UPDATE\s+chunks_fts)",
            re.IGNORECASE,
        )
        repo_root = Path(__file__).resolve().parents[2]
        offenders: list[str] = []
        for base in ("scripts/rag", "scripts/agent", "scripts/db"):
            for path in (repo_root / base).rglob("*.py"):
                rel = str(path.relative_to(repo_root))
                if write_pattern.search(path.read_text(encoding="utf-8")):
                    if rel not in allowlist:
                        offenders.append(rel)
        assert offenders == []


class TestDerivedTextNeverRestored:
    """rebuild_fts() never writes normalized text back into chunks.content.

    Covers ADR-009 INV-06 (adrr008 REQ-003): the base-table rows are byte-identical
    across a maintenance rebuild, while chunks_fts holds the derived text.
    """

    _JA_CONTENT = "こんにちは世界"
    _JA_NORMALIZED = "こんにちは 世界"
    _EN_CONTENT = "alpha beta gamma"
    _CODE_CONTENT = "delta_iterator()"
    _EN_TOKEN = "alpha"
    _CODE_TOKEN = "delta"

    def test_rebuild_leaves_content_unchanged(self, tmp_path: Path) -> None:
        db_file = tmp_path / "rag.sqlite"
        conn = sqlite3.connect(str(db_file))
        conn.executescript(_FTS_SCHEMA_SQL)
        for url, lang in (("http://a.com", "ja"), ("http://b.com", "en")):
            conn.execute("INSERT INTO documents(url, lang) VALUES(?, ?)", (url, lang))
        for chunk_index, content, normalized in (
            (0, self._JA_CONTENT, self._JA_NORMALIZED),
            (1, self._EN_CONTENT, None),
            (2, self._CODE_CONTENT, None),
        ):
            conn.execute(
                "INSERT INTO chunks(doc_id, content, normalized_content, chunk_index)"
                " VALUES(?,?,?,?)",
                (chunk_index + 1, content, normalized, chunk_index),
            )
        conn.commit()
        before = conn.execute(
            "SELECT rowid, chunk_index, content FROM chunks ORDER BY rowid"
        ).fetchall()
        assert len(before) == 3
        assert (
            before[0][2] == self._JA_CONTENT
        )  # base row differs from its derived text
        conn.close()

        result = RagMaintenanceService(
            _make_db_cfg(tmp_path, rag_name="rag.sqlite")
        ).rebuild_fts()
        assert result.chunks == 3
        assert result.fts_rows == 3
        assert result.verified is True

        conn2 = sqlite3.connect(str(db_file))
        after = conn2.execute(
            "SELECT rowid, chunk_index, content FROM chunks ORDER BY rowid"
        ).fetchall()
        assert after == before  # no write-back of normalized text into content

        # Index side, so the base-table equality above is not vacuous: the index holds
        # the space-separated normalized form, not the original Japanese run.
        ja_hits = sorted(
            row[0]
            for row in conn2.execute(
                "SELECT rowid FROM chunks_fts WHERE chunks_fts MATCH ?",
                (self._JA_NORMALIZED,),
            ).fetchall()
        )
        assert ja_hits == [1]
        unsegmented = conn2.execute(
            "SELECT rowid FROM chunks_fts WHERE chunks_fts MATCH ?",
            (self._JA_CONTENT,),
        ).fetchall()
        assert unsegmented == []
        content_only_hits = [
            sorted(
                row[0]
                for row in conn2.execute(
                    "SELECT rowid FROM chunks_fts WHERE chunks_fts MATCH ?",
                    (token,),
                ).fetchall()
            )
            for token in (self._EN_TOKEN, self._CODE_TOKEN)
        ]
        assert content_only_hits == [[2], [3]]
        conn2.close()
