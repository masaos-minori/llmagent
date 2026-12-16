"""scripts/rag/db_connection.py — Provides RagDatabaseConnection context manager wrapping the SQLiteHelper
open/close lifecycle currently inline in augment(), reducing pipeline.py
complexity and isolating database connection handling.
"""

import logging
import sqlite3

from db.config import DbConfig
from db.helper import SQLiteHelper

logger = logging.getLogger(__name__)


class RagDatabaseConnection:
    """Context manager for RAG pipeline database connections.

    Wraps SQLiteHelper(...).open(row_factory=True) construction and ensures
    deterministic resource cleanup via __enter__/__exit__.
    """

    def __init__(
        self,
        rag_db_path: str | None = None,
        *,
        sqlite_vec_so: str | None = None,
        sqlite_timeout: int | None = None,
        sqlite_busy_timeout_ms: int | None = None,
        db_config: DbConfig | None = None,
    ) -> None:
        """Accept the four values the owning process supplies, or its typed configuration.

        On the ``rag_db_path`` route the owning process supplies all four values -
        the path plus ``sqlite_vec_so``, ``sqlite_timeout`` and
        ``sqlite_busy_timeout_ms`` - because this class carries no defaults of its
        own. The RAG Pipeline MCP owns its own configuration file and only its own
        database, so it supplies the path and connection settings directly; the
        full `DbConfig` (which requires the Session and Workflow paths) is only
        available to the process that owns all three. When neither is given this
        class resolves no configuration file and raises.
        """
        self._db_config = db_config
        self._rag_db_path = rag_db_path
        self._sqlite_vec_so = sqlite_vec_so
        self._sqlite_timeout = sqlite_timeout
        self._sqlite_busy_timeout_ms = sqlite_busy_timeout_ms
        self._db: SQLiteHelper | None = None

    def __enter__(self) -> SQLiteHelper:
        """Open the database connection."""
        if not self._rag_db_path and self._db_config is None:
            raise ValueError(
                "rag_db_path is not configured: supply an explicit path or the typed "
                "configuration; this class reads no configuration file"
            )
        try:
            if self._rag_db_path:
                if (
                    self._sqlite_vec_so is None
                    or self._sqlite_timeout is None
                    or self._sqlite_busy_timeout_ms is None
                    or self._sqlite_vec_so == ""
                ):
                    missing_knobs: list[str] = []
                    if self._sqlite_vec_so is None or self._sqlite_vec_so == "":
                        missing_knobs.append("sqlite_vec_so")
                    if self._sqlite_timeout is None:
                        missing_knobs.append("sqlite_timeout")
                    if self._sqlite_busy_timeout_ms is None:
                        missing_knobs.append("sqlite_busy_timeout_ms")
                    raise ValueError(
                        f"rag_db_path requires sqlite_vec_so, sqlite_timeout and "
                        f"sqlite_busy_timeout_ms; missing: {', '.join(missing_knobs)}"
                    )
                self._db = SQLiteHelper(
                    db_path=self._rag_db_path,
                    sqlite_vec_so=self._sqlite_vec_so,
                    sqlite_timeout=self._sqlite_timeout,
                    sqlite_busy_timeout_ms=self._sqlite_busy_timeout_ms,
                ).open(row_factory=True)
            else:
                self._db = SQLiteHelper(db_config=self._db_config).open(
                    row_factory=True
                )
        except (sqlite3.OperationalError, sqlite3.DatabaseError) as e:
            raise RuntimeError(f"DB open failed (RAG unavailable): {e}") from e
        return self._db

    def __exit__(
        self,
        exc_type: object,
        exc_val: object,
        exc_tb: object,
    ) -> None:
        """Close the database connection."""
        if self._db is not None:
            self._db.close()
            self._db = None
