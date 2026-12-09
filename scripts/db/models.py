"""scripts/db/models.py

Typed DTOs for db-layer operation results.

Defined here (not in agent/services/models.py) so that db-layer code can import
them without violating the agent→db import-linter contract.
agent/services/models.py re-exports these for agent-layer callers.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


@dataclass(frozen=True)
class WalCheckpointCounts:
    """Result of a WAL checkpoint (busy, log_size=pages_in_wal, pages_checkpointed).

    `interrupted` marks a run stopped by the job's cancellation event; its counters
    are then zero because nothing completed, and the run is never reported as success.
    """

    busy: int
    log_size: int
    pages_checkpointed: int
    interrupted: bool = False


@dataclass(frozen=True)
class PurgeCounts:
    """Result of a session retention purge (age_deleted, count_deleted)."""

    age_deleted: int
    count_deleted: int


@dataclass(frozen=True)
class DbHealthMetrics:
    """DB health metrics returned by SQLiteHelper.health_check()."""

    journal_mode: str
    integrity: str
    page_count: int
    page_size: int
    freelist_count: int
    db_size_bytes: int


@dataclass(frozen=True)
class DocumentRow:
    """One row from the documents table (doc_list query result)."""

    doc_id: int
    url: str
    title: str | None
    lang: str
    fetched_at: str


@dataclass(frozen=True)
class SessionRow:
    """One row from the sessions table (session_list query result)."""

    session_id: int
    created_at: str
    title: str | None


@dataclass(frozen=True)
class MessageRow:
    """One row from the messages table (message_list query result)."""

    role: str
    content: str
    tool_calls: str | None
    tool_call_id: str | None = None


class FindingSeverity(StrEnum):
    """Severity classification for a consistency finding.

    DEGRADED findings are repairable without data loss; FATAL findings are
    un-downgradable and must never be silently downgraded to DEGRADED.
    """

    DEGRADED = "degraded"
    FATAL = "fatal"


@dataclass(frozen=True)
class ConsistencyFinding:
    """A single structured consistency finding with its severity and repair action."""

    severity: FindingSeverity
    message: str
    repair_action: str


OVERALL_VERIFIED = "verified"
OVERALL_INCONSISTENT = "inconsistent"
OVERALL_UNAVAILABLE = "unavailable"
OVERALL_TIMED_OUT = "timed_out"


@dataclass(frozen=True)
class RagConsistencyReport:
    """Counts, typed probe outcomes and an overall state for RAG consistency verification."""

    chunks: int
    fts: int
    vec: int
    orphan_vec_count: int
    fts_gap: int  # chunks - fts; positive = missing FTS entries
    fts_orphan_count: int  # fts - chunks; positive = extra FTS entries (data loss risk)
    embed_failed: int = 0  # embedding failures during ingestion
    read_smoke_test_ok: bool = (
        False  # RAG read-smoke-test result, mirrors SessionConsistencyReport
    )
    issues: tuple[str, ...] = ()  # human-readable consistency issues
    # Structured severity (see FindingSeverity / ConsistencyFinding)
    findings: tuple[ConsistencyFinding, ...] = ()  # structured findings w/ severity
    fatal_count: int = 0  # number of FATAL findings
    degraded_count: int = 0  # number of DEGRADED findings
    # Per-check fatal-count slots (populated by doc 03 from doc 04 query results)
    fk_inconsistency_count: int = 0
    dimension_mismatch: int = 0
    unknown_schema: int = 0
    # Verification-status flags: set by check_rag_consistency (db/rag_consistency.py) when the
    # corresponding probe raises sqlite3.Error. An unverified dimension is never a healthy zero.
    fk_unverified: bool = False  # FK probe raised sqlite3.Error
    embedding_unverified: bool = False  # embedding-dimension probe raised sqlite3.Error
    schema_unverified: bool = False  # schema-recognition probe raised sqlite3.Error
    # Typed probe outcomes (ragrem003): a probe is a success, a mismatch or unverified,
    # and an unverified probe is never an empty clean result.
    schema_mismatch: bool = (
        False  # fingerprint drift detected (probe ran; deviation found)
    )
    unverified_url_probes: tuple[str, ...] = ()  # URL-count probes that could not run
    # Up to 10 chunk_ids whose vector length breaks the dimension rule; dimension_mismatch
    # holds the total number of mismatching rows.
    affected_dimension_chunk_ids: tuple[int, ...] | None = None
    # Observed element count of each sampled row, aligned with the ids above (None for a
    # NULL embedding). Counts only: no vector content is stored.
    affected_dimension_observed: tuple[int | None, ...] | None = None
    # Stored vectors of the right length that hold a non-finite element: the total, and
    # up to 10 chunk_ids. Rows already counted by dimension_mismatch are not repeated.
    invalid_vector_element_count: int = 0
    affected_invalid_vector_chunk_ids: tuple[int, ...] | None = None
    # Overall verification state. The report derivation yields verified, inconsistent or
    # unavailable; timed_out is assigned by the startup policy point when the wait times
    # out, because no report exists in that case.
    overall_state: str = OVERALL_VERIFIED
    # Document-level checks
    documents_without_chunks_count: int = 0  # documents with no chunks
    chunks_without_vec_count: int = 0  # chunks without vector rows
    duplicate_chunk_index_count: int = 0  # duplicate chunk_index within same doc_id
    # URL-level checks
    url_level_mismatches: dict[str, dict[str, int]] | None = (
        None  # URL → {chunk_count, vec_count, fts_count}
    )
    # Affected identifiers (up to 10 each; None when not applicable)
    affected_chunk_ids: tuple[int, ...] | None = None  # chunk_ids missing from FTS
    affected_doc_ids: tuple[int, ...] | None = (
        None  # doc_ids for chunks missing from FTS
    )
    affected_orphan_chunk_ids: tuple[int, ...] | None = (
        None  # chunk_ids in vec but not chunks
    )
    affected_orphan_urls: tuple[str, ...] | None = (
        None  # URLs of docs with orphan vec rows
    )
    affected_docs_without_chunks: tuple[int, ...] | None = (
        None  # doc_ids with no chunks
    )
    affected_chunks_without_vec: tuple[int, ...] | None = (
        None  # chunk_ids without vectors
    )
    affected_duplicate_chunk_indices: tuple[tuple[int, int], ...] | None = (
        None  # (doc_id, chunk_index) pairs
    )
    affected_url_mismatches: tuple[str, ...] | None = (
        None  # URLs with mismatched counts
    )
    diagnostic_errors: tuple[str, ...] | None = (
        None  # Errors during diagnostic execution
    )


@dataclass(frozen=True)
class RecoveryResult:
    """Structured result of a corruption recovery attempt.

    active_db_state names the database state that is actually active after the
    attempt: "restored" (candidate verified and activated), "preserved_original"
    (verification failed; the live database is the untouched original), or
    "non_serviceable" (post-activation failure and the rollback also failed).
    """

    success: bool
    action: str  # e.g. "no_backup", "bad_backup", "backup_wrong_domain", "logical_verify_failed", "verification_unavailable", ...
    detail: str | None = None
    dry_run: bool = False
    logical_ok: bool | None = None
    active_db_state: str | None = (
        None  # "restored" | "preserved_original" | "non_serviceable"
    )


@dataclass(frozen=True)
class SessionConsistencyReport:
    """Counts and validity flags for session-domain consistency verification."""

    sessions: int
    messages: int
    memories: int
    orphaned_message_count: int = 0
    orphaned_memory_link_count: int = 0
    session_diagnostics_readable: bool = False
    read_smoke_test_ok: bool = False
    affected_orphaned_message_ids: tuple[int, ...] | None = None
    affected_orphaned_memory_link_pairs: tuple[tuple[str, str], ...] | None = None
    diagnostic_errors: tuple[str, ...] | None = None
    # Canonical Episodic counts (amem003 REQ-011). Additive with defaults, so the existing
    # construction sites and the report shape stay. Counts only: no row content is carried.
    canonical_events: int = 0
    canonical_fts: int = 0
    canonical_vec: int = 0
    canonical_relations: int = 0
    canonical_fts_gap: int = 0
    canonical_fts_orphan_count: int = 0
    canonical_vec_orphan_count: int = 0
    canonical_relation_orphan_count: int = 0
    invalid_event_type_count: int = 0
    invalid_resolution_state_count: int = 0
    invalid_relation_type_count: int = 0
    importance_out_of_range_count: int = 0
    embedding_dimension_mismatch_count: int = 0
    non_finite_embedding_count: int = 0
