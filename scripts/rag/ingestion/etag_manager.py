#!/usr/bin/env python3
"""scripts/rag/ingestion/etag_manager.py

ETag manager for document freshness tracking."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime

from db.helper import SQLiteHelper


class InvalidIncomingTimestampError(ValueError):
    """Raised when the incoming fetched_at timestamp fails to parse."""


class InvalidStoredTimestampError(ValueError):
    """Raised when a stored fetched_at timestamp fails to parse."""


@dataclass(frozen=True)
class StoredFreshness:
    """The stored freshness row as one value: the module's single representation of what is stored.

    fetched_at is normalized to "" when the stored column is NULL.
    """

    etag: str | None
    last_modified: str | None
    fetched_at: str


def read_stored_freshness(db: SQLiteHelper, doc_id: int) -> StoredFreshness | None:
    """Read a document's stored freshness row through the module's single freshness SELECT.

    Returns None when no documents row exists for doc_id. This is the only
    freshness read: decision callers issue at most one read per decision call.
    """
    rows = db.fetchall(
        "SELECT etag, last_modified, fetched_at FROM documents WHERE doc_id = ?",
        (doc_id,),
    )
    if not rows:
        return None
    etag, last_modified, fetched_at = rows[0]
    return StoredFreshness(etag, last_modified, str(fetched_at or ""))


class ETagManager:
    """Decides document freshness for existing documents; never writes.

    Production callers are is_stale_incoming and resolve_incoming, both from
    TransactionManager.commit (scripts/rag/ingestion/transaction_commit.py);
    the returned freshness values persist through DocumentStore.insert inside
    that transaction. Every decision reads the stored row at most once through
    read_stored_freshness and decides from that value.
    """

    def __init__(self, db: SQLiteHelper, doc_id: int) -> None:
        """Initialize with database helper and document ID."""
        self._db = db
        self._doc_id = doc_id

    def resolve_incoming(
        self,
        etag: str | None,
        last_modified: str | None,
        new_fetched_at: str,
    ) -> tuple[str | None, str | None, str]:
        """Decide incoming-vs-stored freshness values without writing.

        Validation contract: empty new_fetched_at raises ValueError;
        unparseable timestamps raise InvalidIncomingTimestampError /
        InvalidStoredTimestampError. No write occurs: the caller persists the
        returned values.
        Returns the (etag, last_modified, fetched_at) the caller should persist:
        incoming values when they win, stored row values when incoming is stale
        or both-None with a stored row; both-None without a stored row keeps the
        incoming values. Issues one read through read_stored_freshness; a
        malformed incoming timestamp raises before that read.
        """
        if not new_fetched_at:
            raise ValueError("new_fetched_at must be a non-empty string")
        if etag is not None or last_modified is not None:
            new_dt = self._parse_incoming(new_fetched_at)
            stored = read_stored_freshness(self._db, self._doc_id)
            if stored is None or self._incoming_decision(new_dt, stored):
                return (etag, last_modified, new_fetched_at)
            return (stored.etag, stored.last_modified, stored.fetched_at)
        # Both validators absent: nothing to compare, so no incoming or stored
        # timestamp is parsed; one read decides which values persist.
        stored = read_stored_freshness(self._db, self._doc_id)
        if stored is not None:
            return (stored.etag, stored.last_modified, stored.fetched_at)
        return (etag, last_modified, new_fetched_at)

    def is_stale_incoming(
        self,
        etag: str | None,
        last_modified: str | None,
        new_fetched_at: str,
    ) -> bool:
        """Return True only when the incoming payload is stale versus the stored row.

        Collapses the decision to bool: incoming-wins and both-None both return
        False, so the caller skips only when the stored row is fresher. Same
        validation contract as resolve_incoming: empty new_fetched_at raises
        ValueError and unparseable timestamps raise InvalidIncomingTimestampError /
        InvalidStoredTimestampError before any skip decision. Both-None performs
        no read; otherwise the stored row is read exactly once.
        """
        if not new_fetched_at:
            raise ValueError("new_fetched_at must be a non-empty string")
        if etag is None and last_modified is None:
            return False
        new_dt = self._parse_incoming(new_fetched_at)
        stored = read_stored_freshness(self._db, self._doc_id)
        return self._is_stale_update(new_dt, stored) is not None

    @staticmethod
    def _parse_incoming(new_fetched_at: str) -> datetime:
        """Parse the incoming timestamp, raising before the caller's any read."""
        try:
            new_dt = datetime.fromisoformat(new_fetched_at.replace("Z", "+00:00"))
            if new_dt.tzinfo is None:
                new_dt = new_dt.replace(tzinfo=UTC)
        except ValueError:
            raise InvalidIncomingTimestampError(
                f"Invalid incoming timestamp: {new_fetched_at}"
            )
        return new_dt

    def _incoming_decision(self, new_dt: datetime, stored: StoredFreshness) -> bool:
        """Decide from the already-read value: True = incoming wins, False = stale.

        Validation order is preserved by the callers: the empty-value check and
        the incoming parse happen before any read.
        """
        return self._is_stale_update(new_dt, stored) is None

    def _is_stale_update(
        self, new_dt: datetime, stored: StoredFreshness | None
    ) -> str | None:
        """Return the stored fetched_at string when the incoming data is older than stored fetched_at, else None."""
        stored_fetched_at = stored.fetched_at if stored is not None else ""
        if not stored_fetched_at:
            return None

        # Parse stored timestamp
        try:
            stored_dt = datetime.fromisoformat(stored_fetched_at.replace("Z", "+00:00"))
            if stored_dt.tzinfo is None:
                stored_dt = stored_dt.replace(tzinfo=UTC)
        except ValueError:
            raise InvalidStoredTimestampError(
                f"Invalid stored timestamp: {stored_fetched_at}"
            )

        if new_dt < stored_dt:
            return stored_fetched_at
        return None
