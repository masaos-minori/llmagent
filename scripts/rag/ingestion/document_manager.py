#!/usr/bin/env python3
"""scripts/rag/ingestion/document_manager.py

Isolate existing-document handling from ingester.py into DocumentManager class.

DocumentManager owns the skip/replace decision for an already-ingested
document, document deletion and the post-ingestion consistency report.
"""

from __future__ import annotations

import sqlite3
from collections.abc import Callable

from db.helper import SQLiteHelper
from db.models import RagConsistencyReport
from db.rag_consistency import check_rag_consistency, is_consistent
from shared.logger import Logger

from rag.ingestion.etag_manager import StoredFreshness, read_stored_freshness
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
    ) -> tuple[int, bool, bool]:
        """Handle an existing document case.

        Returns:
            Tuple of (existing_doc_id, skip_flag, replace_chunks_flag)
            - When force=True: (existing_doc_id, False, True) — caller should delete then proceed
            - When force=False and validators present and equal: (existing_doc_id, True, False) — skip
            - When force=False and file changed: (existing_doc_id, False, True) — caller should delete then proceed
        """
        if force:
            return existing_doc_id, False, True
        stored: StoredFreshness | None = read_stored_freshness(
            self._db, existing_doc_id
        )
        if stored is None:
            return existing_doc_id, False, False
        if is_local_file_url(url):
            if self._is_file_unchanged(
                stored.etag, stored.last_modified, etag, last_modified
            ):
                logger.info(
                    "file:// unchanged (sha256 match): %s",
                    url,
                    extra={"stage_name": "ingester"},
                )
                return existing_doc_id, True, False
            logger.info(
                "file:// changed — auto re-ingesting: %s",
                url,
                extra={"stage_name": "ingester"},
            )
            return existing_doc_id, False, True

        if (
            self._has_validator(stored.etag, stored.last_modified)
            and self._has_validator(etag, last_modified)
            and stored.etag == etag
            and stored.last_modified == last_modified
        ):
            return existing_doc_id, True, False

        # No freshness write here: freshness lands atomically in
        # TransactionManager.commit's replace branch (raging002).
        return existing_doc_id, False, True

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

    def delete_existing_document(self, doc_id: int) -> None:
        """Delete a document and its chunks_vec rows; documents delete cascades to chunks."""
        delete_document_chain(self._db, doc_id)

    def check_consistency(
        self, embed_failed: int, on_ingest_complete: Callable[[], None] | None = None
    ) -> RagConsistencyReport | None:
        """Run post-ingestion consistency check and callback."""
        try:
            report = check_rag_consistency(self._db, embed_failed=embed_failed)
        except (sqlite3.OperationalError, sqlite3.DatabaseError, ValueError):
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
