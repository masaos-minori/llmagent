"""
tests/agent/_session_test_store.py
Shared session-fixture store for the agent test suites.

Single owner of the agent-session test schema: ``session_ddl()`` builds the
DDL from ``scripts/db/schema_sql.py`` instead of per-module literals. Fake
method bodies are copied unchanged from the replaced per-module fakes
(``tests/agent/test_history_compression_consistency.py``,
``tests/agent/test_agent_session.py``, ``tests/agent/test_turn_persistence.py``)
so the suites keep their exact behavior; the only recorded additions are
inert no-op ``close`` / ``begin_immediate`` / ``reset()`` members on shapes
that lacked them (Plan REQ-002).
"""

from __future__ import annotations

import sqlite3
import threading
from collections.abc import Generator
from contextlib import contextmanager

from db.schema_sql import build_session_schema_sql

# Inert while vector_enabled=False; pinned so the fixture call keeps the
# production builder's signature byte-identical.
SESSION_FIXTURE_DIMS = 4

write_lock = threading.Lock()


def session_ddl() -> str:
    """Session-schema fixture DDL shared by the agent test suites."""
    return build_session_schema_sql(SESSION_FIXTURE_DIMS, vector_enabled=False)


class FakeSQLiteHelper:
    """Minimal SQLiteHelper drop-in backed by a real in-memory SQLite connection."""

    _initialized_conns: set[int] = set()

    def __init__(self, conn: sqlite3.Connection) -> None:
        self._conn = conn

    def open(
        self, *, write_mode: bool = False, row_factory: bool = False
    ) -> FakeSQLiteHelper:
        self._conn.row_factory = sqlite3.Row if row_factory else None
        return self

    def execute(self, sql: str, params: tuple | dict = ()) -> sqlite3.Cursor:
        conn_id = id(self._conn)
        if conn_id not in FakeSQLiteHelper._initialized_conns:
            with write_lock:
                if conn_id not in FakeSQLiteHelper._initialized_conns:
                    self._conn.executescript(session_ddl())
                    FakeSQLiteHelper._initialized_conns.add(conn_id)
        return self._conn.execute(sql, params)

    @classmethod
    def reset(cls) -> None:
        cls._initialized_conns.clear()

    def executemany(self, sql: str, params_seq: list) -> sqlite3.Cursor:
        return self._conn.executemany(sql, params_seq)

    def fetchall(self, sql: str, params: tuple | dict = ()) -> list:
        return self._conn.execute(sql, params).fetchall()

    def commit(self) -> None:
        self._conn.commit()

    def close(self) -> None:
        pass  # keep alive for the test lifetime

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

    def __enter__(self) -> FakeSQLiteHelper:
        return self

    def __exit__(self, *_: object) -> None:
        pass


class ResettableFakeSQLiteHelper(FakeSQLiteHelper):
    """Core shape plus the ``write_transaction`` contextmanager and the
    commit-under-``write_lock`` body the resettable suites use."""

    def commit(self) -> None:
        with write_lock:
            self._conn.commit()

    @contextmanager
    def write_transaction(
        self, sql: str, params: tuple = ()
    ) -> Generator[sqlite3.Cursor]:
        with write_lock:
            cur = self._conn.execute(sql, params)
            yield cur
            self._conn.commit()


class FaultInjectingFakeSQLiteHelper(FakeSQLiteHelper):
    """Core shape plus the ``_state`` / ``fail_next`` guard copied from
    ``tests/agent/test_turn_persistence.py``."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        super().__init__(conn)
        self._state: dict[str, int] | None = None

    def _guard(self) -> None:
        if self._state is not None and self._state["fail_next"] > 0:
            self._state["fail_next"] -= 1
            raise sqlite3.DatabaseError("injected turn-persistence failure")

    def execute(self, sql: str, params: tuple | dict = ()) -> sqlite3.Cursor:
        conn_id = id(self._conn)
        if conn_id not in FakeSQLiteHelper._initialized_conns:
            with write_lock:
                if conn_id not in FakeSQLiteHelper._initialized_conns:
                    self._conn.executescript(session_ddl())
                    FakeSQLiteHelper._initialized_conns.add(conn_id)
        self._guard()
        return self._conn.execute(sql, params)

    def executemany(self, sql: str, params_seq: list) -> sqlite3.Cursor:
        self._guard()
        return self._conn.executemany(sql, params_seq)

    @contextmanager
    def begin_immediate(self) -> Generator[None]:
        self._guard()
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
