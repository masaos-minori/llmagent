#!/usr/bin/env python3
"""scripts/db/helper.py

SQLite connection manager for the RAG, session, and workflow databases.

Provides open/close lifecycle with optional sqlite-vec extension and WAL setup.
target="rag" (default) loads vec extension by default.
target="session" loads it too; target="workflow" skips it by default.
The typed configuration is supplied by the process that owns the configuration file;
a target with no supplied configuration raises ValueError at construction.
"""

import logging
import pathlib
import sqlite3
import threading
from collections.abc import Generator
from contextlib import contextmanager, suppress
from enum import StrEnum
from typing import Any, Protocol
from urllib.request import pathname2url

from db.config import DEFAULT_SQLITE_BUSY_TIMEOUT_MS, DEFAULT_SQLITE_TIMEOUT, DbConfig
from db.models import DbHealthMetrics, WalCheckpointCounts
from db.write_gate import get_write_gate, is_write_statement

logger = logging.getLogger(__name__)

_DEFAULT_BUSY_TIMEOUT_MS: int = DEFAULT_SQLITE_BUSY_TIMEOUT_MS


def apply_connection_pragmas(
    conn: sqlite3.Connection,
    *,
    busy_timeout_ms: int = _DEFAULT_BUSY_TIMEOUT_MS,
    write_mode: bool = True,
    read_only: bool = False,
) -> None:
    """Apply WAL/synchronous=NORMAL/busy_timeout/foreign_keys pragmas to a connection.

    read_only: probe mode (REQ-001) — applies only busy_timeout and returns before
    the journal_mode/synchronous/foreign_keys statements; those are write-path policy.
    """
    if read_only:
        conn.execute(f"PRAGMA busy_timeout={busy_timeout_ms}")  # nosec B608 — busy_timeout_ms is an int-typed parameter; a PRAGMA value cannot be bound with a ? placeholder
        return
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=NORMAL")
    conn.execute(f"PRAGMA busy_timeout={busy_timeout_ms}")  # nosec B608 — busy_timeout_ms is an int-typed parameter; a PRAGMA value cannot be bound with a ? placeholder
    if write_mode:
        conn.execute("PRAGMA foreign_keys=ON")


class DbTarget(StrEnum):
    """SQLite database target type."""

    RAG = "rag"
    SESSION = "session"
    WORKFLOW = "workflow"


class InterruptibleWriter(Protocol):
    """A writer connection that can be armed and disarmed for shutdown.

    Settling arms a progress-handler interrupt on each tracked writer and
    releases it afterwards, so this is the only capability a registered writer
    has to provide. `SQLiteHelper` satisfies it structurally.
    """

    def interrupt_when(
        self,
        stop: threading.Event | None,
        *,
        check_every: int = 1000,
    ) -> None: ...


class SQLiteHelper:
    """SQLite connection manager with an optional sqlite-vec extension.

    A read-write connection gets WAL, synchronous=NORMAL, and busy_timeout; a
    read-only connection gets only busy_timeout. Leaving the open() context closes
    the connection without committing, so a caller commits its own writes.

    Connections default to sqlite3 check_same_thread=True; False is only for
    sequential cross-thread reuse (see open/_connect).

    Every write entry point consults the process-wide db write gate
    (`db/write_gate.py`): once shutdown begins, a write is refused with
    `WriteGateClosed` unless the shutdown step that performs it authorized the
    write. Read paths are never gated, so the snapshot and checkpoint steps keep
    reading while writes are refused.
    """

    _CHECKPOINT_MODES: frozenset[str] = frozenset(
        {"PASSIVE", "FULL", "RESTART", "TRUNCATE"},
    )

    def __init__(
        self,
        target: DbTarget | str = "rag",
        *,
        db_config: DbConfig | None = None,
        db_path: str | None = None,
        sqlite_vec_so: str = "",
        sqlite_timeout: int = DEFAULT_SQLITE_TIMEOUT,
        sqlite_busy_timeout_ms: int = DEFAULT_SQLITE_BUSY_TIMEOUT_MS,
        check_same_thread: bool = True,
    ) -> None:
        """Accepts DbTarget enum members or string literals ('rag', 'session', 'workflow').

        `db_config` is the typed configuration supplied by the process that owns the
        configuration file; this class resolves no path from a config file. Without
        `db_config`, the connection settings come from the arguments below.

        When db_path is provided, the supplied path and connection settings are used
        directly. This allows callers (e.g. MCP servers) to self-contain their DB
        config without a configuration file.

        check_same_thread: sqlite3 same-thread assertion (default True). Set False only
        for connections reused sequentially across threads (see open/_connect).
        """
        self.conn: sqlite3.Connection | None = None
        self._reuse_connection: bool = False
        self._check_same_thread = check_same_thread
        # Sidecar names that did not exist when the last read-only open began;
        # close() unlinks the ones that open created (REQ-006).
        self._ro_residue: list[str] = []

        if db_path is not None:
            self._target = "explicit"
            self._db_path = db_path
            self._default_load_vec = bool(sqlite_vec_so)
            self._vec_so = sqlite_vec_so
            self._sqlite_timeout = sqlite_timeout
            self._busy_timeout_ms = sqlite_busy_timeout_ms
            return

        if isinstance(target, DbTarget):
            resolved = target.value
        elif target in ("rag", "session", "workflow"):
            resolved = target
        else:
            raise ValueError(
                f"target must be 'rag', 'session', or 'workflow', got: {target!r}"
            )
        self._target = resolved
        self._default_load_vec = resolved in ("rag", "session")
        if db_config is None:
            raise ValueError(
                f"{resolved}_db_path is not configured: db_config must be supplied "
                "by the process that owns the configuration file"
            )
        db_cfg = db_config
        if resolved == "rag":
            self._db_path = db_cfg.rag_db_path
        elif resolved == "session":
            self._db_path = db_cfg.session_db_path
        else:
            self._db_path = db_cfg.workflow_db_path
        self._vec_so = db_cfg.sqlite_vec_so
        if resolved == "session" and not db_cfg.session_vector_enabled:
            # Vector-disabled session mode (ADR-008 DD-09, DD-24): the database has no
            # vec0 table, so sqlite-vec is not loaded into it by default.
            self._default_load_vec = False
        self._sqlite_timeout = db_cfg.sqlite_timeout
        self._busy_timeout_ms = db_cfg.sqlite_busy_timeout_ms

    @property
    def DB_PATH(self) -> str:
        """Return the configured DB path for this instance's target."""
        return self._db_path

    def _require_conn(self) -> sqlite3.Connection:
        """Return self.conn or raise RuntimeError if not open."""
        if self.conn is None:
            raise RuntimeError("DB not open — call open() first")
        return self.conn

    def _ensure_write_allowed(self, operation: str) -> None:
        """Refuse a write the db write gate does not allow (REQ-004, AC-2).

        Raises WriteGateClosed before any statement is prepared, so a refused
        write never allocates a cursor or opens a transaction. The exception is
        not caught here: the caller decides whether a refused write is fatal, and
        the gate has already counted it.
        """
        get_write_gate().check_write(operation)

    def _ensure_statement_allowed(self, operation: str, sql: str) -> None:
        """Gate a statement only when it writes; reads are never gated (REQ-006).

        execute and executemany serve the read paths too, so the gate is
        consulted on the classified statement, not on the method name.
        """
        if is_write_statement(sql):
            self._ensure_write_allowed(operation)

    def interrupt_when(
        self,
        stop: threading.Event | None,
        *,
        check_every: int = 1000,
    ) -> None:
        """Abort the running statement once ``stop`` is set via the progress handler.

        Installs the sqlite3 connection progress handler: while ``stop.is_set()``
        the handler returns non-zero, so SQLite aborts the statement currently
        executing on this connection and Python raises
        ``sqlite3.OperationalError`` (message ``interrupted``). Pass ``None`` to
        remove the hook. Statements shorter than ``check_every`` VM steps may
        finish before the event is observed. Requires an open connection.
        """
        if check_every < 1:
            raise ValueError("check_every must be >= 1")
        conn = self._require_conn()

        if stop is None:
            conn.set_progress_handler(None, 0)
            return

        def _should_stop() -> int:
            return 1 if stop.is_set() else 0

        conn.set_progress_handler(_should_stop, check_every)

    def _connect(self) -> sqlite3.Connection:
        """Open a raw SQLite connection; raise on DB_PATH misconfiguration.

        check_same_thread is passed from the instance default; False connections are
        only legal for sequential cross-thread use, never concurrent.
        """
        if not self._db_path:
            raise ValueError(
                f"{self._target}_db_path is not configured in the supplied DbConfig"
            )
        self._ro_residue = []
        try:
            return sqlite3.connect(
                self._db_path,
                timeout=self._sqlite_timeout,
                check_same_thread=self._check_same_thread,
            )
        except sqlite3.OperationalError as e:
            logger.error("Failed to connect to '%s': %s", self._db_path, e)
            raise

    def _connect_read_only(self) -> sqlite3.Connection:
        """Open a raw read-only SQLite connection via a mode=ro URI.

        A missing path surfaces sqlite3.OperationalError; a read-only connect
        never creates the main file (REQ-001, AC-2). SQLite still creates
        -wal/-shm sidecars when probing a WAL-mode database; close() unlinks
        the sidecars this open created and nothing that already existed or was
        written by another connection (REQ-006). The path is escaped with
        pathname2url so exotic paths stay valid URIs.
        """
        if not self._db_path:
            raise ValueError(
                f"{self._target}_db_path is not configured in the supplied DbConfig"
            )
        self._ro_residue = [
            self._db_path + suffix
            for suffix in ("-wal", "-shm")
            if not pathlib.Path(self._db_path + suffix).exists()
        ]
        uri = f"file:{pathname2url(self._db_path)}?mode=ro"
        try:
            return sqlite3.connect(
                uri,
                uri=True,
                timeout=self._sqlite_timeout,
                check_same_thread=self._check_same_thread,
            )
        except sqlite3.OperationalError as e:
            logger.error("Failed to connect read-only to '%s': %s", self._db_path, e)
            raise

    @staticmethod
    def _wal_is_hot(wal_path: str) -> bool:
        """True when -wal exists with content: another connection owns it.

        A stat failure cannot tell whether the WAL is hot, so it reports hot
        and the caller preserves everything.
        """
        try:
            return (
                pathlib.Path(wal_path).exists()
                and pathlib.Path(wal_path).stat().st_size > 0
            )
        except OSError:
            return True

    def _cleanup_read_only_residue(self) -> None:
        """Unlink the -wal/-shm sidecars a read-only open created (REQ-006).

        Only names absent at the pre-open snapshot are candidates: sidecars
        that already existed belong to another connection's hot WAL and are
        never touched. A candidate -wal that is no longer empty was written
        by someone else after the snapshot, so it and its -shm are preserved;
        empty sidecars this probe created are removed (log-and-continue).
        """
        wal_path = self._db_path + "-wal" if self._db_path else ""
        wal_hot = self._wal_is_hot(wal_path) if wal_path else True
        for path in self._ro_residue:
            if wal_hot or (path == wal_path and self._wal_is_hot(path)):
                continue  # a hot WAL is live, or another connection wrote it
            try:
                if pathlib.Path(path).exists():
                    pathlib.Path(path).unlink()
            except OSError as exc:
                logger.warning(
                    "Failed to remove read-only probe residue %s: %s", path, exc
                )
        self._ro_residue = []

    @property
    def session_vector_enabled(self) -> bool:
        """Whether this helper loads sqlite-vec by default.

        For a `session` helper this is the configured vector schema mode
        (`DbConfig.session_vector_enabled`); for an explicit-path helper it is whether
        `sqlite_vec_so` was supplied, which is how restore verification expresses the
        mode of a candidate database. The value is not meaningful for `workflow`.
        """
        return self._default_load_vec

    def _configure_connection(
        self,
        conn: sqlite3.Connection,
        *,
        use_vec: bool,
        write_mode: bool,
        read_only: bool,
    ) -> None:
        """Load the vec extension (when configured) and apply the pragma set."""
        if use_vec and self._vec_so:
            self._load_vec_extension(conn)
        self._apply_connection_pragmas(conn, write_mode=write_mode, read_only=read_only)

    def _load_vec_extension(self, conn: sqlite3.Connection) -> None:
        """Load the sqlite-vec extension and immediately disable extension loading."""
        if not self._vec_so:
            raise ValueError(
                "sqlite_vec_so is not configured — cannot load vec extension"
            )
        try:
            conn.enable_load_extension(True)
            conn.load_extension(self._vec_so)
            conn.enable_load_extension(False)
        except sqlite3.OperationalError as e:
            # No close here: `open` owns the single teardown path (REQ-002), so the
            # connection is closed once by `_prepare_connection` on this failure.
            logger.error("Failed to load sqlite-vec '%s': %s", self._vec_so, e)
            raise

    def _apply_connection_pragmas(
        self,
        conn: sqlite3.Connection,
        *,
        write_mode: bool,
        read_only: bool = False,
    ) -> None:
        """Apply WAL/synchronous=NORMAL/busy_timeout; foreign_keys enforced only in write_mode.

        read_only forwards probe mode to apply_connection_pragmas (busy_timeout only).
        """
        apply_connection_pragmas(
            conn,
            busy_timeout_ms=self._busy_timeout_ms,
            write_mode=write_mode,
            read_only=read_only,
        )

    def _prepare_connection(
        self,
        conn: sqlite3.Connection,
        *,
        write_mode: bool,
        read_only: bool,
        row_factory: bool,
        use_vec: bool,
    ) -> None:
        """Configure a fresh connection, closing it if any step fails.

        Single teardown owner for every post-connect failure path (REQ-001): the
        handler catches `BaseException`, so a failed open never leaves an unclosed
        connection holding file locks. The read-only branch also drops any sidecar
        the probe open created (REQ-006). The original exception type is re-raised
        unchanged, including `KeyboardInterrupt`/`SystemExit`.
        """
        try:
            self._configure_connection(
                conn, use_vec=use_vec, write_mode=write_mode, read_only=read_only
            )
            if row_factory:
                conn.row_factory = sqlite3.Row
        except BaseException:
            conn.close()
            if read_only:
                # A failed probe must leave no residue behind (REQ-006).
                self._cleanup_read_only_residue()
            raise

    def open(
        self,
        *,
        write_mode: bool = False,
        read_only: bool = False,
        row_factory: bool = False,
        load_vec: bool | None = None,
        reuse_connection: bool = False,
        check_same_thread: bool | None = None,
    ) -> SQLiteHelper:
        """Open a connection with optional vec extension and WAL pragmas.

        load_vec: None = use instance default (True for rag, True for session unless
            DbConfig.session_vector_enabled is False, False for workflow). An explicit
            True must load the extension or raise ValueError before any connection is
            created (sqlite_vec_so must be configured).
        write_mode: enforce FK constraints.
        read_only: open via a mode=ro URI and apply only busy_timeout; a missing
            file raises sqlite3.OperationalError and is never created (REQ-001).
            Any -wal/-shm sidecar the WAL-mode open creates is removed at close
            (REQ-006); pre-existing or hot sidecars are left untouched.
        row_factory: enable column-name access on result rows.
        reuse_connection: skip reconnect if already connected; skip close in __exit__.
            Without reuse_connection, open() closes any connection still open before
            connecting, so the helper holds at most one connection.
            A reused connection keeps the mode it was opened with: read_only cannot
            re-configure an existing connection (mirrors the check_same_thread caveat).
        check_same_thread: None = use instance default (True); an explicit value
            applies to this open and becomes the instance default for subsequent
            opens (mirrors how the override feeds _connect). False is legal only for
            sequential cross-thread use, never concurrent. An override cannot
            re-configure a connection already opened via reuse_connection.
        """
        if write_mode:
            # A write-mode open is a write-path action: refused once the gate closes.
            self._ensure_write_allowed("open")
        self._reuse_connection = reuse_connection
        if reuse_connection and self.conn is not None:
            return self
        if load_vec is True and not self._vec_so:
            # Fail closed before creating a connection that could not be configured
            # (REQ-004): the explicit intent is only known at this boundary.
            raise ValueError(
                "load_vec=True requested but sqlite_vec_so is not configured"
            )
        if self.conn is not None:
            logger.debug("closing previous connection on re-open: %s", self._db_path)
            self.close()
        if check_same_thread is not None:
            self._check_same_thread = check_same_thread
        use_vec = self._default_load_vec if load_vec is None else load_vec
        conn = self._connect_read_only() if read_only else self._connect()
        self._prepare_connection(
            conn,
            write_mode=write_mode,
            read_only=read_only,
            row_factory=row_factory,
            use_vec=use_vec,
        )
        self.conn = conn
        logger.debug(
            "SQLite connection opened: %s (write=%s)", self._db_path, write_mode
        )
        return self

    def __enter__(self) -> SQLiteHelper:
        """Return self for context manager usage."""
        return self

    def __exit__(self, *_: object) -> None:
        """Close the connection when exiting the context if not reusing."""
        if not self._reuse_connection:
            self.close()

    def close(self) -> None:
        """Close self.conn if open and reset it to None.

        A read-only connection cannot checkpoint, so any sidecar its open
        created is unlinked here (REQ-006); write-path opens leave nothing
        recorded and are unaffected.
        """
        if self.conn is None:
            return
        try:
            self.conn.close()
        except sqlite3.Error as e:
            logger.warning("Error while closing SQLite connection: %s", e)
        finally:
            self.conn = None
            self._cleanup_read_only_residue()

    @contextmanager
    def _begin_transaction(self, mode: str) -> Generator[None]:
        """Wrap a block in BEGIN <mode>...COMMIT with rollback on exception.

        Rolls back on any normal exception (not just sqlite3.Error), ensuring
        no dangling transaction remains. Re-raises the original exception.
        Does not catch BaseException (KeyboardInterrupt, SystemExit).
        """
        self._ensure_write_allowed(f"begin {mode.lower()}")
        conn = self._require_conn()
        conn.execute(f"BEGIN {mode}")
        try:
            yield
            conn.execute("COMMIT")
        except Exception:
            with suppress(sqlite3.OperationalError):
                conn.execute("ROLLBACK")
            raise

    @contextmanager
    def begin_immediate(self) -> Generator[None]:
        """Wrap a block in BEGIN IMMEDIATE...COMMIT; serializes concurrent writers."""
        with self._begin_transaction("IMMEDIATE"):
            yield

    def health_check(self) -> DbHealthMetrics:
        """Return DB health metrics (journal mode, quick_check, page stats)."""
        conn = self._require_conn()
        journal_mode = conn.execute("PRAGMA journal_mode").fetchone()[0]
        integrity = conn.execute("PRAGMA quick_check").fetchone()[0]
        page_count = conn.execute("PRAGMA page_count").fetchone()[0]
        page_size = conn.execute("PRAGMA page_size").fetchone()[0]
        freelist = conn.execute("PRAGMA freelist_count").fetchone()[0]
        return DbHealthMetrics(
            journal_mode=str(journal_mode),
            integrity=str(integrity),
            page_count=int(page_count),
            page_size=int(page_size),
            freelist_count=int(freelist),
            db_size_bytes=int(page_count) * int(page_size),
        )

    def checkpoint(self, mode: str = "TRUNCATE") -> WalCheckpointCounts:
        """Run WAL checkpoint; return WalCheckpointCounts.

        Gated as a write: the shutdown sequence runs it inside an authorized step.
        """
        if mode not in self._CHECKPOINT_MODES:
            raise ValueError(
                f"checkpoint mode must be one of {sorted(self._CHECKPOINT_MODES)}",
            )
        self._ensure_write_allowed("checkpoint")
        conn = self._require_conn()
        row = conn.execute(f"PRAGMA wal_checkpoint({mode})").fetchone()  # nosec B608 — mode is checked against _CHECKPOINT_MODES above; a PRAGMA argument cannot be bound with a ? placeholder
        result = WalCheckpointCounts(
            busy=int(row[0]),
            log_size=int(row[1]),
            pages_checkpointed=int(row[2]),
        )
        logger.info("WAL checkpoint (%s): %s", mode, result)
        return result

    def vacuum(self) -> None:
        """Rebuild the DB file in place to reclaim free pages."""
        self._ensure_write_allowed("vacuum")
        conn = self._require_conn()
        conn.execute("VACUUM")
        logger.info("VACUUM completed: %s", self._db_path)

    def execute(
        self,
        sql: str,
        params: dict[str, Any] | tuple[Any, ...] = (),
    ) -> sqlite3.Cursor:
        """Execute a SQL statement with positional (tuple) or named (dict) params.

        A write statement is gated; a read statement is never gated, so the
        snapshot and checkpoint steps keep reading after writes stop.
        """
        self._ensure_statement_allowed("execute", sql)
        conn = self._require_conn()
        return conn.execute(sql, params)

    def executescript(self, sql_script: str) -> None:
        """Execute multiple SQL statements; commits any pending transaction first.

        Always gated: a script commits its own statements, so they cannot be
        classified one by one.
        """
        self._ensure_write_allowed("executescript")
        conn = self._require_conn()
        conn.executescript(sql_script)

    def executemany(
        self,
        sql: str,
        params_seq: list[tuple[Any, ...]],
    ) -> sqlite3.Cursor:
        """Execute a SQL statement once per row in params_seq; a write is gated."""
        self._ensure_statement_allowed("executemany", sql)
        conn = self._require_conn()
        return conn.executemany(sql, params_seq)

    def fetchall(
        self,
        sql: str,
        params: dict[str, Any] | tuple[Any, ...] = (),
    ) -> list[Any]:
        """Execute a SQL statement and return all result rows as a list.

        The `list[Any]` result is a documented boundary: this helper does not know the
        table's row shape, so a consumer that needs typed rows narrows each element
        itself, as the agent workflow mappers do with `dict(r)`.
        """
        self._ensure_statement_allowed("fetchall", sql)
        conn = self._require_conn()
        return conn.execute(sql, params).fetchall()

    def commit(self) -> None:
        """Commit the current transaction on self.conn.

        Gated only when a transaction is actually open: conn.in_transaction is
        SQLite's own answer to whether this call makes a write durable, so a
        commit with nothing to commit is not refused.
        """
        conn = self._require_conn()
        if conn.in_transaction:
            self._ensure_write_allowed("commit")
        try:
            conn.commit()
        except sqlite3.OperationalError as e:
            logger.error("Commit failed: %s", e)
            raise


def count_table(db: SQLiteHelper, table: str) -> int:
    """Return row count for a single table.

    Args:
        db: Database connection (SQLiteHelper context manager result).
        table: Table name (must be a hardcoded identifier, never user input).

    Returns:
        Number of rows in the table.
    """
    return int(db.fetchall(f"SELECT COUNT(*) AS n FROM {table}")[0]["n"])  # nosec B608 — table is always a hardcoded name, never user input
