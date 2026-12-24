"""scripts/eventbus/db_conn.py — Connection layer: SQLite connection lifecycle, locking, pragma application, and schema initialization."""

from __future__ import annotations

import logging
import sqlite3
import threading
from pathlib import Path

from shared.schema_fingerprint import assert_matches

logger = logging.getLogger(__name__)

_DEFAULT_BUSY_TIMEOUT_MS = 30_000

# The canonical DDL, next to this module.
_SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"

_db_lock = threading.Lock()

_shutting_down = False


def get_db_lock() -> threading.Lock:
    """Return the lock that must be held for all DB operations.

    All asyncio.to_thread callables in app.py must acquire this lock before
    executing any sqlite3 operation on the shared connection.
    """
    return _db_lock


def set_shutdown_flag() -> None:
    """Mark shutdown as begun.

    Called by the shared cleanup helper (app.py) before closing the shared
    connection. Makes run_with_db_lock() refuse new work for any thread still queued
    on the lock. Idempotent.

    run_with_db_lock() refuses twice: before queueing, and again after a queued
    worker acquires the lock. Shutdown serializes behind any running worker by
    acquiring the same lock before it closes the connection.
    """
    global _shutting_down
    _shutting_down = True


def is_shutting_down() -> bool:
    """Return True once shutdown has begun."""
    return _shutting_down


def clear_shutdown_flag() -> None:
    """Reset the shutdown flag at the start of a fresh app lifecycle.

    Called by lifespan() startup so a restarted app (or a second TestClient
    context in tests) does not inherit a previous shutdown's flag.
    """
    global _shutting_down
    _shutting_down = False


def _apply_eventbus_pragmas(
    conn: sqlite3.Connection,
    *,
    busy_timeout_ms: int = _DEFAULT_BUSY_TIMEOUT_MS,
) -> None:
    """Apply WAL/synchronous=NORMAL/busy_timeout/foreign_keys pragmas to a connection."""
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=NORMAL")
    conn.execute(f"PRAGMA busy_timeout={busy_timeout_ms}")  # nosec B608 — busy_timeout_ms is a configurable integer, not user input
    conn.execute("PRAGMA foreign_keys=ON")


def _init_schema(conn: sqlite3.Connection) -> None:
    """Initialize eventbus database schema, enforcing an exact fingerprint match.

    A newly created database is created from schema.sql; an existing database is
    accepted only when its whole schema matches the shared fingerprint of that
    DDL. A mismatch raises before any write or DDL executes. Automatic migration
    and version stamping are not supported, the operator
    archives and recreates a mismatching database.
    """
    sql = _SCHEMA_PATH.read_text()
    cur = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name='events'"
    )
    if not cur.fetchone():
        conn.executescript(sql)
        return
    assert_matches(conn, sql, label="eventbus.sqlite")


def open_db(db_path: str) -> sqlite3.Connection:
    """Return a shared SQLite connection for the Event Bus.

    Uses check_same_thread=False. Concurrent access from asyncio.to_thread()
    calls is serialized by the module-level _db_lock (retrieve via get_db_lock()).
    WAL mode additionally serializes concurrent writers at the SQLite level.
    A single shared connection avoids per-request connection churn.
    """
    try:
        conn = sqlite3.connect(db_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        _apply_eventbus_pragmas(conn)
        _init_schema(conn)
        return conn
    except sqlite3.Error as exc:
        logger.error(
            "eventbus: failed to open SQLite connection: path=%s err=%s", db_path, exc
        )
        raise


def check_db(conn: sqlite3.Connection) -> bool:
    """Return True if the DB connection is usable."""
    try:
        conn.execute("SELECT 1")
        return True
    except sqlite3.Error:
        return False
