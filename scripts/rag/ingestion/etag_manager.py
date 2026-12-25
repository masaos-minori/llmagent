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


def parse_fetched_at(value: str, error: type[ValueError], label: str) -> datetime:
    """Parse a fetched_at string, reading a naive value as UTC.

    Raises `error` with "Invalid {label} timestamp: {value}" when it does not parse.
    """
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=UTC)
    except ValueError as exc:
        raise error(f"Invalid {label} timestamp: {value}") from exc
    return parsed


def is_older_than_stored(new_dt: datetime, stored_fetched_at: str) -> bool:
    """Return True when new_dt is strictly older than the stored fetched_at.

    An empty stored value yields False. An unparseable one raises
    InvalidStoredTimestampError.
    """
    if not stored_fetched_at:
        return False
    return new_dt < parse_fetched_at(
        stored_fetched_at, InvalidStoredTimestampError, "stored"
    )


class ETagManager:
    """Decides document freshness for existing documents; never writes.

    The production caller is is_stale_incoming, from TransactionManager.commit
    (scripts/rag/ingestion/transaction_commit.py); a replacement that passes it
    persists the incoming freshness values. Every decision reads the stored row
    at most once through read_stored_freshness and decides from that value.
    """

    def __init__(self, db: SQLiteHelper, doc_id: int) -> None:
        """Initialize with database helper and document ID."""
        self._db = db
        self._doc_id = doc_id

    def is_stale_incoming(
        self,
        etag: str | None,
        last_modified: str | None,
        new_fetched_at: str,
    ) -> bool:
        """Return True only when the incoming payload is stale versus the stored row.

        Incoming-wins and both-None both return False, so the caller skips only
        when the stored row is fresher. Empty new_fetched_at raises ValueError and
        unparseable timestamps raise InvalidIncomingTimestampError /
        InvalidStoredTimestampError before any skip decision. Both-None performs
        no read; otherwise the stored row is read exactly once.
        """
        if not new_fetched_at:
            raise ValueError("new_fetched_at must be a non-empty string")
        if etag is None and last_modified is None:
            return False
        new_dt = parse_fetched_at(
            new_fetched_at, InvalidIncomingTimestampError, "incoming"
        )
        stored = read_stored_freshness(self._db, self._doc_id)
        return stored is not None and is_older_than_stored(new_dt, stored.fetched_at)
