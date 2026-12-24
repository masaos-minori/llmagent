#!/usr/bin/env python3
"""scripts/rag/ingestion/ingester.py

Thin orchestrator delegating to 7 concern-specific classes:
   EmbeddingService, ChunkGroupingStrategy and FileRouter are built for the
   whole RagIngester lifetime; DocumentManager and DocumentStore are built
   per run in ingest_all; ChunkFactory is built per URL group in
   ingest_url_group; TransactionManager is built per commit in
   commit_url_group.
   A per-run chunk read cache is built with the RagIngester as a helper;
   it is not one of the seven concern classes.

Pipeline position: crawler -> chunk_splitter -> ingester
"""

import argparse
import sqlite3
import sys
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

import httpx
from db.capacity import CapacityCollector
from db.config import DbConfig, build_capacity_thresholds
from db.helper import SQLiteHelper
from db.models import RagConsistencyReport
from db.rag_consistency import is_consistent
from shared.capacity_metrics import CapacityLevel, RevalidationTracker
from shared.config_loader import ConfigLoader
from shared.llm_client import build_embed_url
from shared.logger import Logger

from rag.config_resolution import resolve_capacity_values
from rag.enums import IngestionFailureReason
from rag.exceptions import ChunkFormatError
from rag.ingestion.chunk_grouping import ChunkGeneration, ChunkGroupingStrategy
from rag.ingestion.document_manager import DocumentManager, DocumentStore
from rag.ingestion.embedding import ChunkFactory, EmbeddingService
from rag.ingestion.file_routing import FileRouter, RoutingResult, RoutingStatus
from rag.ingestion.pipeline_utils import (
    ChunkReadCache,
    FailedEntry,
    select_active_chunk_files,
)
from rag.ingestion.transaction_commit import CommitResult, TransactionManager
from rag.models_data import ChunkDocument, PreparedChunk
from rag.utils import is_local_file_url

logger = Logger(__name__, "/opt/llm/logs/ingest.log", structured_log=True)

# Tracker key for the RAG store, the `rag` key of `db.config.CAPACITY_STORE_PATH_KEYS`.
# Only the write entry points are guarded, so reads from a consistent index stay available and
# the store stays recoverable without a write (AC-4).
RAG_STORE_KEY = "rag"

# ──────────────────────────────────────────────────────────────────────────────
# Type definitions
# ──────────────────────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class IngestUrlResult:
    """Per-URL ingestion outcome returned by ingest_url_group()."""

    url: str
    n_success: int
    n_failed: int
    skipped: bool
    n_embed_failed: int = 0
    failure_reason: IngestionFailureReason | None = None
    stale: bool = False
    embedded_chunks: int = 0

    @staticmethod
    def skip(
        url: str, stale: bool = False, embedded_chunks: int = 0
    ) -> IngestUrlResult:
        """Return a skipped result; `stale` marks a stale-generation skip."""
        return IngestUrlResult(
            url=url,
            n_success=0,
            n_failed=0,
            skipped=True,
            stale=stale,
            embedded_chunks=embedded_chunks,
        )

    @staticmethod
    def validation_failure(url: str, chunk_files: list[Path]) -> IngestUrlResult:
        """Return a failure result when artifact validation fails."""
        return IngestUrlResult(
            url=url,
            n_success=0,
            n_failed=len(chunk_files),
            skipped=False,
            failure_reason=IngestionFailureReason.PARSE_FAILED,
        )

    @staticmethod
    def unexpected_failure(url: str) -> IngestUrlResult:
        """Return a failure result for unexpected errors."""
        return IngestUrlResult(
            url=url,
            n_success=0,
            n_failed=0,
            skipped=False,
            failure_reason=IngestionFailureReason.UNEXPECTED_FAILURE,
        )

    @staticmethod
    def log_ingestion_result(
        doc_id: int,
        url: str,
        inserted: int,
        total: int,
        failed: int,
        embed_failed: int,
    ) -> None:
        """Log the chunk ingestion result."""
        src_type = "file" if is_local_file_url(url) else "http"
        logger.info(
            "inserted %s/%s chunks (%s failed, %s embed-failed): %s",
            inserted,
            total,
            failed,
            embed_failed,
            url,
            extra={"doc_id": doc_id, "source_type": src_type, "stage_name": "ingester"},
        )


class VerificationState(StrEnum):
    """Run-level consistency verification state the exit code is derived from."""

    VERIFIED = "verified"
    INCONSISTENT = "inconsistent"
    UNAVAILABLE = "unavailable"


@dataclass(frozen=True)
class RejectedFileEntry:
    """One grouping rejection: the rejected file and its original failure reason."""

    file: str
    reason: str


@dataclass(frozen=True)
class IngestionRunSummary:
    """Run-level ingestion outcome; the stale counters split chunks_skipped."""

    groups_processed: int
    groups_succeeded: int
    groups_failed: int
    chunks_succeeded: int
    chunks_failed: int
    chunks_embed_failed: int
    chunks_skipped: int
    chunks_skipped_stale_prechecked: int
    chunks_skipped_stale_embedded: int
    chunks_embed_discarded: int
    chunks_rolled_back: int
    routing_failures: int
    rejected_files: tuple[RejectedFileEntry, ...]
    verification_state: VerificationState
    consistency_report: RagConsistencyReport | None

    def exit_code(self) -> int:
        """Return 0 only when every group succeeded, verification is verified, and no move failed.

        Grouping rejections, unavailable or inconsistent verification, and a failed move each
        return 1; `skipped_conflict` is the documented conflict rule, not a failed move.
        """
        if self.groups_failed or self.rejected_files or self.routing_failures:
            return 1
        if self.verification_state is not VerificationState.VERIFIED:
            return 1
        return 0


# ──────────────────────────────────────────────────────────────────────────────
# RagIngester class
# ──────────────────────────────────────────────────────────────────────────────
class RagIngester:
    """Embeds chunk files produced by ChunkSplitter and inserts them into SQLite; chunks are grouped by URL and moved to registered/ after ingestion."""

    def __init__(self, config: dict | None = None) -> None:
        cfg: dict = config or ConfigLoader().load("ingester.toml")
        rag_src_dir = Path(cfg["rag_src_dir"])
        self._chunk_dir: Path = rag_src_dir / "chunk"
        self._registered_dir: Path = rag_src_dir / "registered"
        self._embed_url: str = build_embed_url(cfg["embed_url"])
        self._embed_retry: int = int(cfg["embed_retry"])
        self._embed_workers: int = int(cfg.get("embed_workers", 8))
        # DB settings loaded from ingester.toml
        self._rag_db_path: str = str(cfg.get("rag_db_path", ""))
        self._sqlite_vec_so: str = str(cfg.get("sqlite_vec_so", ""))
        self._sqlite_timeout: int = int(cfg.get("sqlite_timeout", 30))
        self._sqlite_busy_timeout_ms: int = int(
            cfg.get("sqlite_busy_timeout_ms", 30000)
        )
        self._client = httpx.Client(timeout=60)
        # One run-scoped chunk-read memo shared by every collaborator (REQ-003).
        self._chunk_read_cache = ChunkReadCache()
        # Extracted classes
        self._embedding_service = EmbeddingService(
            self._embed_url,
            self._embed_retry,
            self._client,
            read_chunk=self._chunk_read_cache,
        )
        self._chunk_grouping_strategy = ChunkGroupingStrategy(
            read_chunk=self._chunk_read_cache
        )
        self._file_router = FileRouter(
            self._registered_dir, self._chunk_dir, read_chunk=self._chunk_read_cache
        )
        # Run-level counters read by the run summary: routing outcomes come from FileRouter.route(),
        # rolled-back chunks from the commit boundary's failure branch.
        self._routing_results: list[RoutingResult] = []
        self._rolled_back_chunks: int = 0
        # Note: DocumentStore and DocumentManager are created per-ingest
        # because they depend on the SQLite connection context.

    def close(self) -> None:
        """Close the underlying HTTP client."""
        self._client.close()

    # ── Private guard ─────────────────────────────────────────────────────────

    def _capacity_refuses_write(
        self, operation: str, capacity: RevalidationTracker | None
    ) -> bool:
        """Return True (and report) when the RAG store reports `critical` capacity (REQ-005).

        The level is read from the tracker, so a store that has not revalidated stays critical
        here. A tracker that is not supplied, or a store with no recorded level, refuses nothing.
        The deployed entry point `main()` supplies a tracker whose `rag` level was sampled once
        at startup from the resolved capacity block (REQ-009), so a deployed run consults a
        recorded level. A supplied tracker is honored unchanged.
        The refusal is reported through the shape this path already reports, so a caller cannot
        count a refused URL as ingested, and no new exception type or failure reason is introduced.
        """
        if capacity is None:
            return False
        level = capacity.level(RAG_STORE_KEY)
        if level is not CapacityLevel.CRITICAL:
            return False
        logger.warning(
            "%s refused: the RAG store reports %s capacity",
            operation,
            CapacityLevel.CRITICAL,
            extra={"stage_name": "ingester"},
        )
        return True

    # ── Public interface ──────────────────────────────────────────────────────

    def ingest_all(
        self,
        force: bool = False,
        on_ingest_complete: Callable[[], None] | None = None,
        *,
        capacity: RevalidationTracker | None = None,
    ) -> IngestionRunSummary:
        """Process all chunk files in chunk_dir grouped by URL; force=True deletes existing document records before re-inserting.

        Returns the run summary with the counters, the grouping rejections, the verification
        state, and the post-ingestion consistency report.
        Callers that do not inspect the return value are unaffected.

        `capacity` is the revalidation tracker. The whole batch is refused at the entry when the
        RAG store reports `critical` (REQ-005): no group is processed and no connection is opened,
        so the summary reports zero counters and an unavailable verification state, and no URL can
        be counted as ingested. `force=True` re-ingestion, the re-insert path this entry point
        provides, is refused by the same guard before any delete runs. A deployed run reaches this
        method from `main()`, which passes a tracker sampled once at startup (REQ-009), so a fresh
        ingest starts guarded and the refusal fires when that sample recorded `critical`.

        A run that processes nothing (empty `chunk/`) is the same no-op path: no verification runs,
        so its verification state is unavailable and `main()` exits 1 for it.
        """
        self._chunk_read_cache.clear()
        try:
            self._routing_results = []
            self._rolled_back_chunks = 0
            self._file_router.begin_run()
            if self._capacity_refuses_write("ingest_all", capacity):
                return self._build_summary([], (), None)
            chunk_files = select_active_chunk_files(self._chunk_dir)
            if not chunk_files:
                logger.info("No chunk files to process")
                return self._build_summary([], (), None)
            url_groups, rejected_files = self._chunk_grouping_strategy.group(
                chunk_files
            )
            self._route_group_failed(rejected_files)

            consistency_report: RagConsistencyReport | None = None
            with SQLiteHelper(
                db_path=self._rag_db_path,
                sqlite_vec_so=self._sqlite_vec_so,
                sqlite_timeout=self._sqlite_timeout,
                sqlite_busy_timeout_ms=self._sqlite_busy_timeout_ms,
            ).open(write_mode=True, row_factory=True) as db:
                doc_manager = DocumentManager(db)
                doc_store = DocumentStore(db, doc_manager)
                results = self._process_url_groups(
                    doc_manager, db, doc_store, url_groups, force, capacity=capacity
                )
                consistency_report = doc_manager.check_consistency(
                    embed_failed=sum(
                        r.n_embed_failed for r in results if r.n_embed_failed > 0
                    ),
                    on_ingest_complete=on_ingest_complete,
                )
            summary = self._build_summary(results, rejected_files, consistency_report)
            logger.info(
                "=== done: %s URLs processed (%d success, %d failed, %d embed-failed, %d skipped, %d rejected, %d routing-failed) ===",
                len(results),
                summary.chunks_succeeded,
                summary.chunks_failed,
                summary.chunks_embed_failed,
                summary.chunks_skipped,
                len(summary.rejected_files),
                summary.routing_failures,
                extra={"stage_name": "ingester"},
            )
            if consistency_report is None:
                logger.warning("Consistency check failed after ingestion")
            elif consistency_report.issues:
                logger.warning(
                    "Ingestion completed with %d inconsistency issue(s): %s",
                    len(consistency_report.issues),
                    "; ".join(consistency_report.issues),
                )
            return summary
        finally:
            # A raised run clears the memo too (REQ-003: the cache never outlives a run).
            self._chunk_read_cache.clear()

    def ingest_url_group(
        self,
        doc_mgr: DocumentManager,
        db: SQLiteHelper,
        doc_store: DocumentStore,
        url: str,
        chunk_files: list[Path],
        force: bool,
        *,
        capacity: RevalidationTracker | None = None,
    ) -> IngestUrlResult:
        """Ingest all chunk files for one URL into SQLite in ascending chunk_index order; routes files based on success/failure.

        `capacity` is the revalidation tracker. A group is refused at the entry when the RAG store
        reports `critical` (REQ-005), reported as the failure result this method already returns,
        so a caller cannot count the URL as ingested. The reason recorded is the existing
        `STORAGE_FAILED`: `IngestionFailureReason` has no capacity member and
        `scripts/rag/exceptions.py` is not this row's target, so no member is added; the capacity
        refusal itself is named in the warning log. The artifacts are not routed, so the group can
        be ingested after revalidation. An empty group is still a skip, because nothing was written.
        `_process_url_groups` forwards the batch tracker (REQ-009); the batch entry in `ingest_all`
        stays the first gate and both consult the same recorded level.

        Chunk-index contiguity is enforced here on the ingestion side:
        `validate_generation` checks it writer-side, and grouping alone is not
        enough because this method is callable with groups built by other callers.
        """
        if not chunk_files:
            return IngestUrlResult.skip(url)
        if self._capacity_refuses_write("ingest_url_group", capacity):
            return IngestUrlResult(
                url=url,
                n_success=0,
                n_failed=len(chunk_files),
                skipped=False,
                failure_reason=IngestionFailureReason.STORAGE_FAILED,
            )

        chunk_files = sorted(chunk_files, key=lambda p: p.stem)
        first_data = self._validate_url_group(url, chunk_files)
        if isinstance(first_data, IngestUrlResult):
            return first_data

        title = first_data.title
        lang = first_data.lang
        etag = first_data.etag
        last_modified = first_data.last_modified
        chunking_strategy = first_data.chunking_strategy

        doc_id, skip, replace, stale_candidate = doc_store.decide_existing_document(
            url,
            lang,
            force,
            etag=etag,
            last_modified=last_modified,
            new_fetched_at=first_data.fetched_at,
        )
        if skip:
            logger.info("already registered, skipping", extra={"url": url})
            self._record_routing(self._file_router.route(chunk_files, []))
            return IngestUrlResult.skip(url)

        if replace and stale_candidate:
            logger.warning(
                "stale generation skipped before embedding: %s",
                url,
                extra={"url": url, "stage_name": "ingester"},
            )
            self._record_routing(self._file_router.route(chunk_files, []))
            return IngestUrlResult.skip(url, stale=True)

        effective_doc_id = doc_id if doc_id is not None else -1
        # The id the result log reports: the decision's id until a commit writes a row.
        logged_doc_id = doc_id

        factory = ChunkFactory(self._embedding_service, self._embed_workers)
        prepared_chunks, prepared_paths, failed_paths, embed_failed = factory.prepare(
            effective_doc_id, chunk_files
        )

        if len(prepared_chunks) > 0 and len(failed_paths) == 0:
            commit_result = self.commit_url_group(
                db,
                doc_mgr,
                doc_store,
                url,
                doc_id,
                prepared_chunks,
                prepared_paths,
                force,
                replace,
                title,
                lang,
                etag=etag,
                last_modified=last_modified,
                chunking_strategy=chunking_strategy,
                fetched_at=first_data.fetched_at,
            )
            if commit_result is None or commit_result.aborted_stale:
                return self._uncommitted_result(
                    url,
                    commit_result,
                    len(chunk_files),
                    len(prepared_chunks),
                    embed_failed,
                )
            logged_doc_id = commit_result.doc_id
        else:
            failed_all: list[FailedEntry] = [
                (p, IngestionFailureReason.EMBEDDING_PARTIAL_FAILURE.value, None)
                for p in prepared_paths
            ] + failed_paths
            self._record_routing(self._file_router.route([], failed_all))

        n_success = len(prepared_chunks) if len(failed_paths) == 0 else 0
        IngestUrlResult.log_ingestion_result(
            logged_doc_id if logged_doc_id is not None else -1,
            url,
            n_success,
            len(chunk_files),
            len(failed_paths),
            embed_failed,
        )
        return IngestUrlResult(
            url=url,
            n_success=n_success,
            n_failed=len(failed_paths),
            skipped=False,
            n_embed_failed=embed_failed,
        )

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _validate_url_group(
        self, url: str, chunk_files: list[Path]
    ) -> ChunkDocument | IngestUrlResult:
        """Return the first document of a consistent group, or the rejecting result.

        A rejected group is routed to failed/ before the result is returned.
        """
        try:
            first_data = self._chunk_read_cache(chunk_files[0])
            first_key = ChunkGeneration.from_document(first_data)
            chunk_indices: set[int] = set()
            for cp in chunk_files:
                cd = self._chunk_read_cache(cp)
                if ChunkGeneration.from_document(cd) != first_key:
                    return self._reject_url_group(url, chunk_files)
                chunk_indices.add(cd.chunk_index)
        except ChunkFormatError:
            self._route_group_failed(
                [(p, IngestionFailureReason.PARSE_FAILED) for p in chunk_files]
            )
            return IngestUrlResult.validation_failure(url, chunk_files)
        if chunk_indices != set(range(len(chunk_files))):
            return self._reject_url_group(url, chunk_files)
        return first_data

    def _reject_url_group(self, url: str, chunk_files: list[Path]) -> IngestUrlResult:
        """Route a group that failed group validation to failed/."""
        self._route_group_failed(
            [(p, IngestionFailureReason.GROUP_VALIDATION_FAILED) for p in chunk_files]
        )
        return IngestUrlResult(
            url=url,
            n_success=0,
            n_failed=len(chunk_files),
            skipped=False,
            failure_reason=IngestionFailureReason.GROUP_VALIDATION_FAILED,
        )

    def _uncommitted_result(
        self,
        url: str,
        commit_result: CommitResult | None,
        n_files: int,
        n_prepared: int,
        embed_failed: int,
    ) -> IngestUrlResult:
        """Report a commit that failed (None) or was aborted as stale."""
        if commit_result is None:
            return IngestUrlResult(
                url=url,
                n_success=0,
                n_failed=n_files,
                skipped=False,
                failure_reason=IngestionFailureReason.STORAGE_FAILED,
            )
        logger.warning(
            "stale generation skipped: keeping stored content for %s",
            url,
            extra={
                "url": url,
                "stage_name": "ingester",
                "embedded_discarded": n_prepared,
            },
        )
        IngestUrlResult.log_ingestion_result(
            commit_result.doc_id, url, 0, n_files, 0, embed_failed
        )
        return IngestUrlResult.skip(url, stale=True, embedded_chunks=n_prepared)

    def commit_url_group(
        self,
        db: SQLiteHelper,
        doc_mgr: DocumentManager,
        doc_store: DocumentStore,
        url: str,
        doc_id: int | None,
        prepared_chunks: list[PreparedChunk],
        prepared_paths: list[Path],
        force: bool,
        replace: bool,
        title: str,
        lang: str,
        *,
        etag: str | None,
        last_modified: str | None,
        chunking_strategy: str,
        fetched_at: str,
    ) -> CommitResult | None:
        """Commit one URL group, route its files; return the commit result or None on IntegrityError.

        Returns the CommitResult from TransactionManager.commit on success.
        sqlite3.IntegrityError is deterministic (schema/constraint violation): the whole
        group is routed to failed/ with STORAGE_FAILED and None is returned instead of
        being retried forever. Any other sqlite3.Error propagates unchanged, keeping the
        existing retryable behavior (files stay in chunk/ for the next run).
        """
        tx_mgr = TransactionManager(db, doc_mgr, doc_store)
        try:
            result: CommitResult = tx_mgr.commit(
                url,
                doc_id,
                prepared_chunks,
                force,
                replace,
                title,
                lang,
                etag=etag,
                last_modified=last_modified,
                chunking_strategy=chunking_strategy,
                fetched_at=fetched_at,
            )
        except sqlite3.IntegrityError as e:
            logger.warning("commit IntegrityError for %s: %s", url, e)
            # The transaction rolled back: these chunks are counted as rolled-back.
            self._rolled_back_chunks += len(prepared_chunks)
            self._route_group_failed(
                [(p, IngestionFailureReason.STORAGE_FAILED) for p in prepared_paths]
            )
            return None
        self._record_routing(self._file_router.route(prepared_paths, []))
        return result

    def _route_group_failed(
        self, failed_paths: Sequence[tuple[Path, str] | FailedEntry]
    ) -> None:
        """Move every file of a rejected group to failed/ with .error.json metadata."""
        if not failed_paths:
            return
        entries: list[FailedEntry] = []
        for path, reason, *detail_part in failed_paths:
            entries.append((path, reason, detail_part[0] if detail_part else None))
        self._record_routing(self._file_router.route([], entries))

    def _record_routing(self, results: list[RoutingResult]) -> None:
        """Record one route() result list into the run counters the summary reads."""
        self._routing_results.extend(results)

    def _build_summary(
        self,
        results: Sequence[IngestUrlResult],
        rejected_files: Sequence[tuple[Path, str]],
        consistency_report: RagConsistencyReport | None,
    ) -> IngestionRunSummary:
        """Build the run summary from the per-URL results, grouping rejections, and routing outcomes.

        The verification state is read only through `DocumentManager.check_consistency`: a `None`
        report means unavailable, and a report with findings is inconsistent.
        """
        if consistency_report is None:
            state = VerificationState.UNAVAILABLE
        elif is_consistent(consistency_report):
            state = VerificationState.VERIFIED
        else:
            state = VerificationState.INCONSISTENT
        return IngestionRunSummary(
            groups_processed=len(results),
            groups_succeeded=sum(
                1
                for r in results
                if not r.skipped and r.failure_reason is None and r.n_failed == 0
            ),
            groups_failed=sum(
                1
                for r in results
                if not r.skipped and (r.n_failed > 0 or r.failure_reason is not None)
            ),
            chunks_succeeded=sum(r.n_success for r in results),
            chunks_failed=sum(r.n_failed for r in results),
            chunks_embed_failed=sum(r.n_embed_failed for r in results),
            chunks_skipped=sum(1 for r in results if r.skipped),
            chunks_skipped_stale_prechecked=sum(
                1 for r in results if r.skipped and r.stale and r.embedded_chunks == 0
            ),
            chunks_skipped_stale_embedded=sum(
                1 for r in results if r.skipped and r.stale and r.embedded_chunks > 0
            ),
            chunks_embed_discarded=sum(
                r.embedded_chunks for r in results if r.skipped and r.stale
            ),
            chunks_rolled_back=self._rolled_back_chunks,
            routing_failures=sum(
                1
                for r in self._routing_results
                if r.status
                in (RoutingStatus.FAILED, RoutingStatus.DB_COMMITTED_ROUTING_PENDING)
            ),
            rejected_files=tuple(
                RejectedFileEntry(file=str(path), reason=str(reason))
                for path, reason in rejected_files
            ),
            verification_state=state,
            consistency_report=consistency_report,
        )

    def _process_url_groups(
        self,
        doc_mgr: DocumentManager,
        db: SQLiteHelper,
        doc_store: DocumentStore,
        url_groups: dict[ChunkGeneration, list[Path]],
        force: bool,
        *,
        capacity: RevalidationTracker | None = None,
    ) -> list[IngestUrlResult]:
        """Iterate over URL groups oldest-generation-first and ingest each; log exceptions without stopping.

        `capacity` is forwarded to every group entry (REQ-009): the batch entry in `ingest_all`
        is the first gate, and each group consults the same recorded level.
        """
        results: list[IngestUrlResult] = []
        for key, paths in sorted(
            url_groups.items(), key=lambda item: (item[0].url, item[0].fetched_at)
        ):
            url = key.url
            try:
                results.append(
                    self.ingest_url_group(
                        doc_mgr, db, doc_store, url, paths, force, capacity=capacity
                    )
                )
            except OSError, RuntimeError, ValueError, sqlite3.Error:
                logger.exception("ingest_url_group failed: %s", url)
                results.append(IngestUrlResult.unexpected_failure(url))
        return results


# ──────────────────────────────────────────────────────────────────────────────
# Entry point
# ──────────────────────────────────────────────────────────────────────────────
def _capacity_tracker(cfg: dict) -> RevalidationTracker:
    """Return the run's tracker, sampled once at startup from the resolved config (REQ-009).

    Decision D1 for a one-shot CLI process: measure `rag` once and record the level; the run
    ends before staleness matters, so there is no freshness loop. The thresholds come from the
    resolved capacity block (`resolve_capacity_values` -> `build_capacity_thresholds`) and the
    measured path is the config's own `rag_db_path` (Decision D2). Construction and measurement
    failures propagate: a run must not silently skip the guard.
    """
    thresholds = build_capacity_thresholds(resolve_capacity_values(cfg))
    rag_path = str(cfg.get("rag_db_path", ""))
    # DbConfig requires the platform store paths, but this process measures only `rag`
    # through `measure_store`, which reads only its `db_path` argument (Decision D3; the
    # collector's `collect()` is never called here). The required fields carry the ingester's
    # own store path so validation passes and no foreign store path is ever read.
    db_cfg = DbConfig(
        rag_db_path=rag_path,
        session_db_path=rag_path,
        workflow_db_path=rag_path,
        sqlite_vec_so=str(cfg.get("sqlite_vec_so", "")),
    )
    collector = CapacityCollector(db_cfg, thresholds)
    measurement = collector.measure_store(RAG_STORE_KEY, Path(db_cfg.rag_db_path))
    collector.tracker.record(
        RAG_STORE_KEY,
        measurement.worst_level(thresholds),
        measurement.integrity_ok,
    )
    return collector.tracker


def main() -> int:
    """CLI entry point for embedding generation and database ingestion.

    Returns the run summary's exit code: 0 only when every group succeeded, verification is
    verified, and no move failed; 1 otherwise. The run consults the tracker sampled once by
    `_capacity_tracker` from the resolved config (REQ-009).
    """
    parser = argparse.ArgumentParser(
        description=(
            "Embedding generation and DB ingestion: rag-src/chunk/*.json -> SQLite -> rag-src/registered/"
        ),
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Force delete and re-ingest already registered URLs",
    )
    args = parser.parse_args()

    cfg: dict = ConfigLoader().load("ingester.toml")
    capacity = _capacity_tracker(cfg)
    ingester = RagIngester(cfg)
    try:
        summary = ingester.ingest_all(args.force, capacity=capacity)
    finally:
        ingester.close()
    return summary.exit_code()


if __name__ == "__main__":
    ConfigLoader.restrict_to("ingester.toml")
    sys.exit(main())
