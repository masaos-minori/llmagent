#!/usr/bin/env python3
"""scripts/rag/ingestion/document_manager.py

Isolate document lifecycle handling from ingester.py into DocumentManager and
DocumentStore.

DocumentManager owns the skip/replace decision for an already-ingested
document, document deletion and the post-ingestion consistency report.
DocumentStore owns the documents rows those decisions write (create, lookup
and replace) and the lang validation the documents.lang CHECK constraint
enforces.
"""

from __future__ import annotations

import sqlite3
from collections.abc import Callable
from datetime import UTC, datetime

from db.helper import SQLiteHelper
from db.models import RagConsistencyReport
from db.rag_consistency import check_rag_consistency, is_consistent
from shared.logger import Logger

from rag.ingestion.etag_manager import (
    InvalidIncomingTimestampError,
    InvalidStoredTimestampError,
    StoredFreshness,
    read_stored_freshness,
)
from rag.utils import is_local_file_url

logger = Logger(__name__, "/opt/llm/logs/ingest.log")


def delete_document_chain(db: SQLiteHelper, doc_id: int) -> None:
    """Delete chunks_vec, then documents; ON DELETE CASCADE removes chunks.

    chunks_vec has no FK to chunks (sqlite-vec limitation), so it is deleted
    explicitly first. Deleting documents cascades to chunks (requires the
    write-mode connection's PRAGMA foreign_keys=ON), which in turn fires the
    chunks_ad (FTS5 sync) and chunks_vec_ad (defensive vec cleanup) triggers
    automatically. chunks_vec_ad is a backstop for direct chunks deletes that
    bypass this helper -- it is not the primary mechanism here.
    """
    # 1. delete chunks_vec rows for this doc's chunks (no FK, must be explicit)
    db.execute(
        "DELETE FROM chunks_vec WHERE chunk_id IN (SELECT chunk_id FROM chunks WHERE doc_id = ?)",
        (doc_id,),
    )
    # 2. delete documents row (CASCADE removes chunks automatically)
    db.execute("DELETE FROM documents WHERE doc_id = ?", (doc_id,))


class DocumentManager:
    """Manage document lifecycle for RagIngester: existing-document skip/replace
    decisions, document deletion, and post-ingestion consistency reports.

    Never writes freshness values: freshness lands in the document re-insert
    inside TransactionManager.commit's transaction.
    """

    def __init__(self, db: SQLiteHelper) -> None:
        """Initialize with a database helper instance."""
        self._db = db

    def handle_existing_document(
        self,
        url: str,
        existing_doc_id: int,
        force: bool,
        etag: str | None,
        last_modified: str | None,
        *,
        new_fetched_at: str | None = None,
    ) -> tuple[int, bool, bool, bool]:
        """Handle an existing document case.

        Returns:
            Tuple of (existing_doc_id, skip_flag, replace_chunks_flag, stale_candidate)
            - When force=True: (existing_doc_id, False, True, False) — caller should delete then proceed
            - When force=False and validators present and equal: (existing_doc_id, True, False, False) — skip
            - When force=False and file changed: (existing_doc_id, False, True, False) — caller should delete then proceed
            - stale_candidate is True only on the HTTP replace route: the incoming
              generation is older than the stored row (pre-check hint computed from
              this call's single freshness read; the in-transaction guard stays the
              authority). None new_fetched_at means no verdict information: False.
        """
        if force:
            return existing_doc_id, False, True, False
        stored: StoredFreshness | None = read_stored_freshness(
            self._db, existing_doc_id
        )
        if stored is None:
            return existing_doc_id, False, False, False
        if is_local_file_url(url):
            if self._is_file_unchanged(
                stored.etag, stored.last_modified, etag, last_modified
            ):
                logger.info(
                    "file:// unchanged (sha256 match): %s",
                    url,
                    extra={"stage_name": "ingester"},
                )
                return existing_doc_id, True, False, False
            logger.info(
                "file:// changed — auto re-ingesting: %s",
                url,
                extra={"stage_name": "ingester"},
            )
            return existing_doc_id, False, True, False

        if (
            self._has_validator(stored.etag, stored.last_modified)
            and self._has_validator(etag, last_modified)
            and stored.etag == etag
            and stored.last_modified == last_modified
        ):
            return existing_doc_id, True, False, False

        # No freshness write here: freshness lands atomically in
        # TransactionManager.commit's replace branch (raging002).
        return (
            existing_doc_id,
            False,
            True,
            self._stale_candidate(stored, new_fetched_at),
        )

    @staticmethod
    def _has_validator(*validators: str | None) -> bool:
        """Return True when at least one validator in the pair is present."""
        return any(v is not None for v in validators)

    @staticmethod
    def _is_file_unchanged(
        existing_etag: str | None,
        existing_last_modified: str | None,
        new_etag: str | None,
        new_last_modified: str | None,
    ) -> bool:
        """Return True when the file SHA-256 hash is unchanged."""
        if not DocumentManager._has_validator(existing_etag, new_etag):
            return False
        return existing_etag == new_etag

    @staticmethod
    def _stale_candidate(stored: StoredFreshness, new_fetched_at: str | None) -> bool:
        """Return True when the incoming generation is older than the stored row.

        Mirrors the guard contract in etag_manager without a second read: None
        new_fetched_at yields False (no verdict information); an empty string
        raises ValueError; unparseable timestamps raise
        InvalidIncomingTimestampError / InvalidStoredTimestampError; the compare
        is strict new_dt < stored_dt; an empty stored fetched_at yields False.
        """
        if new_fetched_at is None:
            return False
        if not new_fetched_at:
            raise ValueError("new_fetched_at must be a non-empty string")
        try:
            new_dt = datetime.fromisoformat(new_fetched_at.replace("Z", "+00:00"))
            if new_dt.tzinfo is None:
                new_dt = new_dt.replace(tzinfo=UTC)
        except ValueError as exc:
            raise InvalidIncomingTimestampError(
                f"Invalid incoming timestamp: {new_fetched_at}"
            ) from exc
        stored_fetched_at = stored.fetched_at
        if not stored_fetched_at:
            return False
        try:
            stored_dt = datetime.fromisoformat(stored_fetched_at.replace("Z", "+00:00"))
            if stored_dt.tzinfo is None:
                stored_dt = stored_dt.replace(tzinfo=UTC)
        except ValueError as exc:
            raise InvalidStoredTimestampError(
                f"Invalid stored timestamp: {stored_fetched_at}"
            ) from exc
        return new_dt < stored_dt

    def delete_existing_document(self, doc_id: int) -> None:
        """Delete a document and its chunks_vec rows; documents delete cascades to chunks."""
        delete_document_chain(self._db, doc_id)

    def check_consistency(
        self, embed_failed: int, on_ingest_complete: Callable[[], None] | None = None
    ) -> RagConsistencyReport | None:
        """Run post-ingestion consistency check and callback."""
        try:
            report = check_rag_consistency(self._db, embed_failed=embed_failed)
        except sqlite3.OperationalError, sqlite3.DatabaseError, ValueError:
            logger.exception("Post-ingest consistency check failed")
            return None
        self._log_consistency_issues(report)
        self._invoke_callback(on_ingest_complete)
        return report

    def _log_consistency_issues(self, report: RagConsistencyReport) -> None:
        """Log each issue when the report indicates inconsistency."""
        if not is_consistent(report):
            for issue in report.issues:
                logger.warning(
                    "Post-ingest consistency: %s",
                    issue,
                    extra={"stage_name": "ingester"},
                )

    @staticmethod
    def _invoke_callback(callback: Callable[[], None] | None) -> None:
        """Invoke the callback, logging any exception without re-raising."""
        if callback is not None:
            try:
                callback()
            except Exception:
                logger.exception("on_ingest_complete callback failed")


# Accepted lang values enforced by the documents.lang CHECK constraint
_VALID_LANGS: frozenset[str] = frozenset({"en", "ja"})


class DocumentStore:
    """Manage document rows in SQLite: create, lookup, and replace."""

    def __init__(
        self,
        db: SQLiteHelper,
        doc_mgr: DocumentManager,
    ) -> None:
        """Initialize with DocumentManager and DB settings."""
        self._db = db
        self._doc_mgr = doc_mgr

    def validate_lang(self, lang: str) -> bool:
        """Return True when lang is a valid value."""
        return lang in _VALID_LANGS

    def decide_existing_document(
        self,
        url: str,
        lang: str,
        force: bool,
        *,
        etag: str | None = None,
        last_modified: str | None = None,
        new_fetched_at: str | None = None,
    ) -> tuple[int | None, bool, bool, bool]:
        """Decide how the caller should handle the documents row for this URL.

        Returns a ``(doc_id, skip, replace, stale_candidate)`` tuple: ``(None, False,
        False, False)`` when the URL is not registered yet (the caller inserts it),
        ``(None, True, False, False)`` when it is registered and no re-ingestion is
        needed, ``(doc_id, False, True, stale_candidate)`` when the existing document
        must be replaced, and ``(doc_id, False, False, False)`` when the existing
        document is reused as-is. ``stale_candidate`` is True only on a replace route
        whose incoming generation is older than the stored row (a pre-check hint from
        the decision's single freshness read; the in-transaction guard stays the
        authority). The row itself is written by the caller (insert or
        TransactionManager.commit), never here.
        """
        if not self.validate_lang(lang):
            raise ValueError(
                f"unsupported lang value: {lang!r} (must be one of {sorted(_VALID_LANGS)})",
            )
        existing_row = self._db.execute(
            "SELECT doc_id FROM documents WHERE url = ?",
            (url,),
        ).fetchone()
        if existing_row:
            existing_doc_id: int = existing_row[0]
            doc_id, skip, replace, stale_candidate = (
                self._doc_mgr.handle_existing_document(
                    url,
                    existing_doc_id,
                    force,
                    etag,
                    last_modified,
                    new_fetched_at=new_fetched_at,
                )
            )
            if skip:
                return None, True, False, False
            if replace:
                return existing_doc_id, False, True, stale_candidate
            return existing_doc_id, False, False, False
        return None, False, False, False

    def insert(
        self,
        url: str,
        title: str,
        lang: str,
        etag: str | None,
        last_modified: str | None,
        chunking_strategy: str,
        fetched_at: str,
    ) -> sqlite3.Cursor:
        """Insert a document row and return the cursor."""
        cursor: sqlite3.Cursor = self._db.execute(
            "INSERT INTO documents"
            " (url, title, lang, etag, last_modified, chunking_strategy, fetched_at)"
            " VALUES (?, ?, ?, ?, ?, ?, ?)",
            (url, title, lang, etag, last_modified, chunking_strategy, fetched_at),
        )
        return cursor
