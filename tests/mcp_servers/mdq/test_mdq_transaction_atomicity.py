"""tests/mcp_servers/mdq/test_mdq_transaction_atomicity.py

Fault injection inside one file operation's transaction. A failure at the commit, at the
statement that fires the FTS5 sync trigger, or at the `index_state` write must leave no partial
rows and must not report success (REQ-001, REQ-002, REQ-006).

The assertions are on row counts read through a separate connection, so they do not depend on
which module owns the transaction.
"""

from __future__ import annotations

import asyncio
import hashlib
import logging
import sqlite3
from pathlib import Path
from typing import cast

import pytest
from mcp_servers.mdq import indexer
from mcp_servers.mdq.mdq_models import FileOutcome
from mcp_servers.mdq.mdq_service import MdqService

from tests.mcp_servers.mdq._startup import make_startup

pytestmark = pytest.mark.contract

_CHUNK_INSERT = "INSERT INTO chunks"
_STATE_WRITE = "INSERT OR REPLACE INTO index_state"
_POSTCONDITION_READ = "SELECT COUNT(*)"


@pytest.fixture()
def service(tmp_path: Path) -> MdqService:
    """MdqService with a private database, jailed to tmp_path."""
    svc = MdqService(make_startup(str(tmp_path / "mdq.sqlite")))
    svc._allowed_dirs = [str(tmp_path)]
    return svc


class _InjectedConnection:
    """Wraps a real connection, records the statements, and fails at one named statement.

    The failure is raised where the statement would have run, so the transaction is still open
    and the rollback branch is what the test observes (REQ-001). `commit` and `rollback` are
    recorded as statements, which is what lets a test tell the executor from the transaction
    owner.
    """

    def __init__(self, conn: sqlite3.Connection, fail_on: str) -> None:
        self._conn = conn
        self._fail_on = fail_on
        self.statements: list[str] = []

    def execute(self, sql: str, params: tuple[object, ...] = ()) -> sqlite3.Cursor:
        self.statements.append(sql)
        if self._fail_on and sql.startswith(self._fail_on):
            raise sqlite3.OperationalError(f"simulated failure at {self._fail_on}")
        return self._conn.execute(sql, params)

    def commit(self) -> None:
        self.statements.append("COMMIT")
        if self._fail_on == "COMMIT":
            raise sqlite3.OperationalError("simulated failure at COMMIT")
        self._conn.commit()

    def rollback(self) -> None:
        self.statements.append("ROLLBACK")
        self._conn.rollback()

    def close(self) -> None:
        self._conn.close()


def _row_counts(service: MdqService, path: Path) -> tuple[int, int, int, int]:
    """(documents, chunks, FTS5, index_state) rows for one file on a separate connection."""
    doc_id = hashlib.sha256(str(path).encode()).hexdigest()
    conn = sqlite3.connect(service.db_path)
    try:
        counts = (
            conn.execute(
                "SELECT COUNT(*) FROM documents WHERE doc_id = ?", (doc_id,)
            ).fetchone()[0],
            conn.execute(
                "SELECT COUNT(*) FROM chunks WHERE doc_id = ?", (doc_id,)
            ).fetchone()[0],
            conn.execute(
                "SELECT COUNT(*) FROM chunks_fts f JOIN chunks c ON c.rowid = f.rowid "
                "WHERE c.doc_id = ?",
                (doc_id,),
            ).fetchone()[0],
            conn.execute(
                "SELECT COUNT(*) FROM index_state WHERE key = ?",
                (f"mtime:{str(path)}",),
            ).fetchone()[0],
        )
        return cast("tuple[int, int, int, int]", tuple(int(count) for count in counts))
    finally:
        conn.close()


class TestInjectedFailureLeavesNoPartialState:
    """REQ-001, AC-1: a failed file operation leaves nothing behind at each boundary that
    could hold partial rows, and reports failure rather than success."""

    def _run(
        self,
        service: MdqService,
        target: Path,
        fail_on: str,
        monkeypatch: pytest.MonkeyPatch,
    ) -> FileOutcome:
        """Index one file with the failure injected at `fail_on` and return the outcome.

        `record_state=True` is the shape where the transaction owner writes the state row, so
        every test here runs the same three statements the contract covers.
        """
        recorded = _InjectedConnection(service._get_db_connection(), fail_on)
        monkeypatch.setattr(service, "_get_db_connection", lambda: recorded)
        return asyncio.run(
            indexer._index_single_file(service, target, record_state=True)
        )

    def test_commit_failure_leaves_no_partial_rows(
        self, service: MdqService, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        target = tmp_path / "a.md"
        target.write_text("# A\n\nOne")

        outcome = self._run(service, target, "COMMIT", monkeypatch)

        assert (outcome.status, outcome.reason_code) == ("failed", "write_failure")
        assert _row_counts(service, target) == (0, 0, 0, 0)

    def test_trigger_path_failure_leaves_no_partial_rows(
        self, service: MdqService, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The chunk insert is the statement that fires the FTS5 sync trigger."""
        target = tmp_path / "a.md"
        target.write_text("# A\n\nOne")

        outcome = self._run(service, target, _CHUNK_INSERT, monkeypatch)

        assert (outcome.status, outcome.reason_code) == ("failed", "write_failure")
        assert _row_counts(service, target) == (0, 0, 0, 0)

    def test_state_write_failure_leaves_no_partial_rows(
        self, service: MdqService, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        target = tmp_path / "a.md"
        target.write_text("# A\n\nOne")

        outcome = self._run(service, target, _STATE_WRITE, monkeypatch)

        assert (outcome.status, outcome.reason_code) == ("failed", "write_failure")
        assert _row_counts(service, target) == (0, 0, 0, 0)


class TestPostconditionCheckRunsBeforeSuccessIsReported:
    """REQ-006, AC-4: the row counts are read inside the transaction, so a check that does not
    hold prevents the state row and the commit."""

    def test_failed_check_prevents_the_state_row_from_committing(
        self,
        service: MdqService,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        target = tmp_path / "a.md"
        target.write_text("# A\n\nOne")

        recorded = _InjectedConnection(service._get_db_connection(), "")
        monkeypatch.setattr(service, "_get_db_connection", lambda: recorded)

        original_row_count = indexer._row_count

        def chunks_missing(
            conn: sqlite3.Connection, sql: str, params: tuple[object, ...]
        ) -> int:
            """Record each count read and make the chunk count disagree with the document row."""
            recorded.statements.append(sql)
            if sql.startswith(_POSTCONDITION_READ + " FROM chunks WHERE"):
                return 0
            return original_row_count(conn, sql, params)

        monkeypatch.setattr(indexer, "_row_count", chunks_missing)

        caplog.set_level(logging.ERROR, logger="mcp_servers.mdq.indexer")
        outcome = asyncio.run(
            indexer._index_single_file(service, target, record_state=True)
        )

        # The check ran inside the open transaction and the commit never happened.
        def position(prefix: str) -> int:
            """First recorded statement that starts with `prefix`."""
            return next(
                i
                for i, statement in enumerate(recorded.statements)
                if statement.startswith(prefix)
            )

        read_positions = [
            i
            for i, statement in enumerate(recorded.statements)
            if statement.startswith(_POSTCONDITION_READ)
        ]
        assert read_positions
        assert position(_STATE_WRITE) < min(read_positions)
        assert max(read_positions) < position("ROLLBACK")
        assert "COMMIT" not in recorded.statements
        assert "Postconditions not met for" in caplog.text
        assert (outcome.status, outcome.reason_code) == ("failed", "write_failure")
        assert _row_counts(service, target) == (0, 0, 0, 0)
