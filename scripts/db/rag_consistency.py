#!/usr/bin/env python3
"""scripts/db/rag_consistency.py — RAG index consistency verification."""

import dataclasses
import sqlite3
from collections.abc import Callable, Iterable, Sequence

from shared.vector_validation import get_embedding_dims

from db.helper import SQLiteHelper
from db.models import (
    OVERALL_INCONSISTENT,
    OVERALL_UNAVAILABLE,
    OVERALL_VERIFIED,
    ConsistencyFinding,
    FindingSeverity,
    RagConsistencyReport,
)
from db.rag_consistency_queries import (
    SCHEMA_DRIFT,
    SCHEMA_UNKNOWN,
    AffectedIdentifiers,
    BasicCounts,
    _check_embedding_dimension,
    _check_fk_consistency,
    _check_read_smoke_test,
    _check_schema_recognition,
    _check_stored_vector_elements,
    _collect_affected_identifiers,
    _collect_basic_counts,
    _collect_document_checks,
    _collect_url_counts_and_mismatches,
    _observed_dimensions,
)


@dataclasses.dataclass
class _FatalClasses:
    """Fatal-class counters (doc 04) and which of them could not be verified."""

    fk_inconsistency_count: int = 0
    dimension_mismatch: int = 0
    affected_dimension_chunk_ids: tuple[int, ...] | None = None
    affected_dimension_observed: tuple[int | None, ...] | None = None
    invalid_vector_element_count: int = 0
    affected_invalid_vector_chunk_ids: tuple[int, ...] | None = None
    unknown_schema: int = 0
    schema_mismatch: bool = False
    fk_unverified: bool = False
    embedding_unverified: bool = False
    schema_unverified: bool = False


def _probe[T](label: str, errors: list[str], default: T, probe: Callable[[], T]) -> T:
    """Run one probe; on a database error record a diagnostic and return `default`."""
    try:
        return probe()
    except sqlite3.Error as e:
        errors.append(f"{label} failed: {e}")
        return default


def _probe_fatal_classes(db: SQLiteHelper, errors: list[str]) -> _FatalClasses:
    """Probe the fatal classes, each under its own guard.

    A raise records a diagnostic and marks that dimension unverified, and never cancels
    the other probes. An unverified dimension is never reported as a healthy zero.
    """
    fatal = _FatalClasses()
    try:
        fatal.fk_inconsistency_count = _check_fk_consistency(db)
    except sqlite3.Error as e:
        fatal.fk_unverified = True
        errors.append(f"FK consistency probe failed: {e}")
    try:
        fatal.dimension_mismatch, dimension_sample = _check_embedding_dimension(
            db, get_embedding_dims()
        )
        fatal.affected_dimension_chunk_ids = dimension_sample or None
        fatal.affected_dimension_observed = (
            _observed_dimensions(db, dimension_sample) or None
        )
        fatal.invalid_vector_element_count, invalid_sample = (
            _check_stored_vector_elements(db, get_embedding_dims())
        )
        fatal.affected_invalid_vector_chunk_ids = invalid_sample or None
    except sqlite3.Error as e:
        fatal.embedding_unverified = True
        errors.append(f"Embedding dimension probe failed: {e}")
    try:
        schema_state = _check_schema_recognition(db)
        fatal.unknown_schema = 1 if schema_state == SCHEMA_UNKNOWN else 0
        fatal.schema_mismatch = schema_state == SCHEMA_DRIFT
    except sqlite3.Error as e:
        fatal.schema_unverified = True
        errors.append(f"Schema recognition probe failed: {e}")
    return fatal


def _with_findings(report: RagConsistencyReport) -> RagConsistencyReport:
    """Return the report with its findings, issues, and overall state filled in."""
    findings = tuple(
        check.issue(report) for check in _CHECKS if not check.clean(report)
    )
    return dataclasses.replace(
        report,
        issues=tuple(summarize_issues(report)),
        findings=findings,
        overall_state=_derive_overall_state(report, findings),
        fatal_count=sum(
            1 for finding in findings if finding.severity == FindingSeverity.FATAL
        ),
        degraded_count=sum(
            1 for finding in findings if finding.severity == FindingSeverity.DEGRADED
        ),
    )


def check_rag_consistency(
    db: SQLiteHelper, embed_failed: int = 0
) -> RagConsistencyReport:
    """Return row counts from chunks, chunks_fts, and chunks_vec for consistency verification.

    All queries are read-only. Orphan vec rows are chunk_id values in chunks_vec
    with no matching row in chunks (possible when the chunks_vec_ad trigger fails).
    """
    diagnostic_errors: list[str] = []

    counts = _probe(
        "Basic counts collection",
        diagnostic_errors,
        BasicCounts(),
        lambda: _collect_basic_counts(db),
    )
    docs_without_chunks, chunks_without_vec, duplicate_chunk_index_count = _probe(
        "Document checks collection",
        diagnostic_errors,
        (0, 0, 0),
        lambda: _collect_document_checks(db),
    )

    # Each URL-count probe reports whether it ran; one that could not run is recorded by
    # name (typed unverified outcome) and never reads as a clean empty result.
    url_level_mismatches, unverified_url_probes = _collect_url_counts_and_mismatches(db)

    affected = _probe(
        "Affected identifiers collection",
        diagnostic_errors,
        AffectedIdentifiers(),
        lambda: _collect_affected_identifiers(
            db,
            docs_without_chunks=docs_without_chunks,
            chunks_without_vec=chunks_without_vec,
            duplicate_chunk_index_count=duplicate_chunk_index_count,
            url_level_mismatches=url_level_mismatches,
        ),
    )

    fatal = _probe_fatal_classes(db, diagnostic_errors)
    report = RagConsistencyReport(
        chunks=counts.chunks,
        fts=counts.fts,
        vec=counts.vec,
        orphan_vec_count=counts.orphan_vec_count,
        fts_gap=counts.fts_gap,
        fts_orphan_count=counts.fts_orphan_count,
        embed_failed=embed_failed,
        read_smoke_test_ok=_check_read_smoke_test(db),
        affected_chunk_ids=affected.affected_chunk_ids,
        affected_doc_ids=affected.affected_doc_ids,
        affected_orphan_chunk_ids=affected.affected_orphan_chunk_ids,
        affected_orphan_urls=affected.affected_orphan_urls,
        documents_without_chunks_count=docs_without_chunks,
        chunks_without_vec_count=chunks_without_vec,
        duplicate_chunk_index_count=duplicate_chunk_index_count,
        url_level_mismatches=url_level_mismatches if url_level_mismatches else None,
        affected_docs_without_chunks=affected.affected_docs_without_chunks,
        affected_chunks_without_vec=affected.affected_chunks_without_vec,
        affected_duplicate_chunk_indices=affected.affected_duplicate_chunk_indices,
        affected_url_mismatches=affected.affected_url_mismatches,
        fk_inconsistency_count=fatal.fk_inconsistency_count,
        dimension_mismatch=fatal.dimension_mismatch,
        unknown_schema=fatal.unknown_schema,
        fk_unverified=fatal.fk_unverified,
        embedding_unverified=fatal.embedding_unverified,
        schema_unverified=fatal.schema_unverified,
        schema_mismatch=fatal.schema_mismatch,
        unverified_url_probes=unverified_url_probes,
        affected_dimension_chunk_ids=fatal.affected_dimension_chunk_ids,
        affected_dimension_observed=fatal.affected_dimension_observed,
        invalid_vector_element_count=fatal.invalid_vector_element_count,
        affected_invalid_vector_chunk_ids=fatal.affected_invalid_vector_chunk_ids,
        diagnostic_errors=tuple(diagnostic_errors) if diagnostic_errors else None,
    )
    return _with_findings(report)


def _derive_overall_state(
    report: RagConsistencyReport, findings: Sequence[ConsistencyFinding]
) -> str:
    """Return the overall verification state of a report.

    `inconsistent` when a confirmed finding exists, `unavailable` when the only findings
    are checks that could not run (repair action `rerun_check`) or a diagnostic error
    occurred, else `verified`. `timed_out` is never derived here: it is assigned by the
    startup policy point when the wait times out and no report exists.
    """
    if any(finding.repair_action != "rerun_check" for finding in findings):
        return OVERALL_INCONSISTENT
    if findings or report.diagnostic_errors:
        return OVERALL_UNAVAILABLE
    return OVERALL_VERIFIED


def is_consistent(report: RagConsistencyReport) -> bool:
    """Return True when every rule in the `_CHECKS` group is clean.

    `_CHECKS` is defined below with the issue builders: it is the one place each
    consistency condition is stated, and `summarize_issues()` reads the same rules.
    """
    return all(check.clean(report) for check in _CHECKS)


_FTS_ORPHAN_NO_IDS_CLAUSE = (
    " Chunk-level identifiers unavailable (FTS orphans have no parent chunk rows)."
)


def _ids_clause(
    values: Sequence[int] | None,
    label: str,
    *,
    limit: int,
    mark_at: int | None,
) -> str:
    """Render " Affected <label>: [1, 2 ...]." for an identifier tuple, or "" when empty.

    mark_at is the length that earns the trailing " ..." marker; None never marks.
    The callers do not agree on either value, so each one states both explicitly.
    """
    if not values:
        return ""
    rendered = ", ".join(str(value) for value in values[:limit])
    marker = " ..." if mark_at is not None and len(values) == mark_at else ""
    return f" Affected {label}: [{rendered}{marker}]."


def _urls_clause(
    values: Iterable[str] | None, *, limit: int, mark_at: int | None
) -> str:
    """Render " Affected URLs: [...]." for a URL sequence or mapping, or "" when empty.

    A mapping contributes its keys, which is how url_level_mismatches is reported.
    """
    urls = tuple(values or ())
    if not urls:
        return ""
    rendered = ", ".join(urls[:limit])
    marker = " ..." if mark_at is not None and len(urls) == mark_at else ""
    return f" Affected URLs: [{rendered}{marker}]."


def _fts_gap_issue(report: RagConsistencyReport) -> ConsistencyFinding:
    """FTS rows are missing for chunks that are in the chunk table."""
    detail = _ids_clause(
        report.affected_doc_ids, "doc_ids", limit=10, mark_at=10
    ) or _ids_clause(report.affected_chunk_ids, "chunk_ids", limit=10, mark_at=10)
    return ConsistencyFinding(
        severity=FindingSeverity.DEGRADED,
        message=(
            f"[WARNING] FTS gap detected (chunks={report.chunks}, fts={report.fts},"
            f" gap={report.fts_gap}).{detail} Run '/session rag-rebuild-fts' to repair."
        ),
        repair_action="rebuild_fts",
    )


def _fts_orphan_issue(report: RagConsistencyReport) -> ConsistencyFinding:
    """The FTS index holds more entries than the chunk table, which indicates data loss."""
    detail = (
        _ids_clause(report.affected_orphan_chunk_ids, "chunk_ids", limit=10, mark_at=10)
        or _urls_clause(report.affected_orphan_urls, limit=5, mark_at=10)
        or ("" if report.affected_chunk_ids else _FTS_ORPHAN_NO_IDS_CLAUSE)
    )
    return ConsistencyFinding(
        severity=FindingSeverity.DEGRADED,
        message=(
            f"[WARNING] FTS index has more entries than chunks"
            f" (fts={report.fts}, chunks={report.chunks}).{detail}"
            f" Run '/session rag-rebuild-fts' immediately; orphan FTS entries indicate data loss risk."
        ),
        repair_action="rebuild_fts",
    )


def _orphan_vec_issue(report: RagConsistencyReport) -> ConsistencyFinding:
    """chunks_vec holds rows whose chunk_id has no chunk row."""
    detail = _urls_clause(
        report.affected_orphan_urls, limit=5, mark_at=10
    ) or _ids_clause(
        report.affected_orphan_chunk_ids, "chunk_ids", limit=10, mark_at=None
    )
    return ConsistencyFinding(
        severity=FindingSeverity.DEGRADED,
        message=(
            f"[WARNING] Orphan vec rows detected (count={report.orphan_vec_count}).{detail}"
            f" Run '/session rag-prune-vec' to remove the orphan rows;"
            f" check the outcome with '/jobs status <id>'."
        ),
        repair_action="prune_orphan_vectors",
    )


def _vector_mismatch_issue(report: RagConsistencyReport) -> ConsistencyFinding:
    """chunks_vec and chunks hold a different number of rows."""
    detail = _urls_clause(
        report.affected_orphan_urls, limit=5, mark_at=10
    ) or _ids_clause(
        report.affected_orphan_chunk_ids, "chunk_ids", limit=10, mark_at=None
    )
    return ConsistencyFinding(
        severity=FindingSeverity.DEGRADED,
        message=(
            f"[WARNING] Vector count mismatch (chunks={report.chunks}, vec={report.vec}).{detail}"
            f" Re-run ingestion with 'ingester.py --force' for affected URLs."
        ),
        repair_action="reingest",
    )


def _documents_without_chunks_issue(report: RagConsistencyReport) -> ConsistencyFinding:
    """A document row has no chunk rows."""
    detail = _ids_clause(
        report.affected_docs_without_chunks, "doc_ids", limit=10, mark_at=None
    )
    return ConsistencyFinding(
        severity=FindingSeverity.DEGRADED,
        message=(
            f"[WARNING] Documents without chunks detected (count={report.documents_without_chunks_count}).{detail}"
            f" Re-run ingestion with 'ingester.py --force' for affected documents."
        ),
        repair_action="reingest",
    )


def _chunks_without_vec_issue(report: RagConsistencyReport) -> ConsistencyFinding:
    """A chunk row has no vector row."""
    detail = _ids_clause(
        report.affected_chunks_without_vec, "chunk_ids", limit=10, mark_at=None
    )
    return ConsistencyFinding(
        severity=FindingSeverity.DEGRADED,
        message=(
            f"[WARNING] Chunks without vector rows detected (count={report.chunks_without_vec_count}).{detail}"
            f" Re-run ingestion with 'ingester.py --force' for affected chunks."
        ),
        repair_action="reingest",
    )


def _duplicate_chunk_index_issue(report: RagConsistencyReport) -> ConsistencyFinding:
    """The same (doc_id, chunk_index) pair appears more than once."""
    pairs = report.affected_duplicate_chunk_indices
    detail = (
        f" Affected (doc_id, chunk_index): [{', '.join(f'({d},{c})' for d, c in pairs[:10])}]."
        if pairs
        else ""
    )
    return ConsistencyFinding(
        severity=FindingSeverity.FATAL,
        message=(
            f"[CRITICAL] Duplicate chunk_index values detected (count={report.duplicate_chunk_index_count}).{detail}"
            f" Restore from a verified backup or re-ingest; duplicate chunk indices indicate data corruption."
        ),
        repair_action="restore_from_backup",
    )


def _url_mismatch_issue(report: RagConsistencyReport) -> ConsistencyFinding:
    """At least one URL has a different number of chunk, vec, and fts rows."""
    mismatches = report.url_level_mismatches or {}
    detail = _urls_clause(mismatches, limit=5, mark_at=5)
    return ConsistencyFinding(
        severity=FindingSeverity.DEGRADED,
        message=(
            f"[WARNING] URL-level inconsistency detected (mismatched URLs={len(mismatches)}).{detail}"
            f" Re-run ingestion with 'ingester.py --force' for affected URLs."
        ),
        repair_action="reingest",
    )


def _fk_inconsistency_issue(report: RagConsistencyReport) -> ConsistencyFinding:
    """A chunk row references a doc_id with no matching documents row."""
    return ConsistencyFinding(
        severity=FindingSeverity.FATAL,
        message=(
            f"[CRITICAL] FK inconsistency detected"
            f" (chunks referencing missing documents={report.fk_inconsistency_count})."
            f" Restore from a verified backup."
        ),
        repair_action="restore_from_backup",
    )


def _ids_sample(ids: tuple[int, ...] | None) -> str:
    """Return ", chunk_ids=[...]" for a bounded id sample, or an empty string."""
    return f", chunk_ids={list(ids)}" if ids else ""


def _embedding_dimension_issue(report: RagConsistencyReport) -> ConsistencyFinding:
    """Stored embedding vectors do not match the configured dimension."""
    return ConsistencyFinding(
        severity=FindingSeverity.FATAL,
        message=(
            f"[CRITICAL] Embedding dimension mismatch detected"
            f" (expected={get_embedding_dims()}, rows={report.dimension_mismatch}"
            f"{_ids_sample(report.affected_dimension_chunk_ids)}"
            f"{_observed_sample(report.affected_dimension_observed)})."
            f" Restore from a verified backup."
        ),
        repair_action="restore_from_backup",
    )


def _observed_sample(observed: tuple[int | None, ...] | None) -> str:
    """Return ", observed_dims=[...]" for the sampled rows, or an empty string."""
    return f", observed_dims={list(observed)}" if observed else ""


def _invalid_vector_elements_issue(report: RagConsistencyReport) -> ConsistencyFinding:
    """Stored embedding vectors of the right length hold non-finite elements."""
    return ConsistencyFinding(
        severity=FindingSeverity.FATAL,
        message=(
            "[CRITICAL] Stored embedding vectors contain non-finite elements"
            f" (expected={get_embedding_dims()},"
            f" rows={report.invalid_vector_element_count}"
            f"{_ids_sample(report.affected_invalid_vector_chunk_ids)})."
            f" Restore from a verified backup."
        ),
        repair_action="restore_from_backup",
    )


def _unknown_schema_issue(report: RagConsistencyReport) -> ConsistencyFinding:
    """The RAG schema shape is unrecognised (a required table is missing)."""
    return ConsistencyFinding(
        severity=FindingSeverity.FATAL,
        message=(
            f"[CRITICAL] Unknown RAG schema shape detected"
            f" (missing tables={report.unknown_schema})."
            f" Restore from a verified backup."
        ),
        repair_action="restore_from_backup",
    )


_RERUN_SENTENCE = " Re-run the consistency check after the cause is resolved."


def _diagnostic_errors_issue(report: RagConsistencyReport) -> ConsistencyFinding:
    """A consistency stage raised, so part of the report could not be collected."""
    errors = report.diagnostic_errors or ()
    first = errors[0] if errors else "unknown"
    return ConsistencyFinding(
        severity=FindingSeverity.DEGRADED,
        message=(
            f"[WARNING] Consistency diagnostics failed (count={len(errors)})."
            f" First: {first}.{_RERUN_SENTENCE}"
        ),
        repair_action="rerun_check",
    )


def _read_smoke_test_issue(report: RagConsistencyReport) -> ConsistencyFinding:
    """A required RAG table could not be read."""
    return ConsistencyFinding(
        severity=FindingSeverity.DEGRADED,
        message=(
            "[WARNING] Read smoke test failed: a required RAG table could not be read."
            f"{_RERUN_SENTENCE}"
        ),
        repair_action="rerun_check",
    )


def _fk_unverified_issue(report: RagConsistencyReport) -> ConsistencyFinding:
    """The FK consistency probe could not run."""
    return ConsistencyFinding(
        severity=FindingSeverity.DEGRADED,
        message=(
            "[WARNING] FK consistency could not be verified (the probe failed)."
            f"{_RERUN_SENTENCE}"
        ),
        repair_action="rerun_check",
    )


def _embedding_unverified_issue(report: RagConsistencyReport) -> ConsistencyFinding:
    """The embedding-dimension probe could not run."""
    return ConsistencyFinding(
        severity=FindingSeverity.DEGRADED,
        message=(
            "[WARNING] Embedding dimension could not be verified (the probe failed)."
            f"{_RERUN_SENTENCE}"
        ),
        repair_action="rerun_check",
    )


def _schema_unverified_issue(report: RagConsistencyReport) -> ConsistencyFinding:
    """The schema-recognition probe could not run."""
    return ConsistencyFinding(
        severity=FindingSeverity.DEGRADED,
        message=(
            "[WARNING] RAG schema shape could not be verified (the probe failed)."
            f"{_RERUN_SENTENCE}"
        ),
        repair_action="rerun_check",
    )


def _url_count_unverified_issue(report: RagConsistencyReport) -> ConsistencyFinding:
    """A URL-count probe could not run, so URL-level consistency is not verified."""
    names = ", ".join(report.unverified_url_probes)
    return ConsistencyFinding(
        severity=FindingSeverity.DEGRADED,
        message=(
            f"[WARNING] URL-level counts could not be verified (probes: {names})."
            f"{_RERUN_SENTENCE}"
        ),
        repair_action="rerun_check",
    )


def _schema_mismatch_issue(report: RagConsistencyReport) -> ConsistencyFinding:
    """The RAG schema deviates from the canonical shape (fingerprint drift)."""
    return ConsistencyFinding(
        severity=FindingSeverity.DEGRADED,
        message=(
            "[WARNING] RAG schema shape deviates from the canonical definition"
            " (schema_mismatch). Archive the database and recreate it, then re-ingest."
        ),
        repair_action="archive_and_recreate",
    )


@dataclasses.dataclass(frozen=True)
class _ConsistencyCheck:
    """One consistency rule: the predicate that says it is clean, and its message.

    `is_consistent()` and `summarize_issues()` both iterate `_CHECKS`, so each rule is
    stated once. An issue builder runs only when its own predicate reports the rule
    unclean, which is why the builders no longer guard their own conditions. Every
    rule has a builder, so an unclean report always carries a finding.
    """

    clean: Callable[[RagConsistencyReport], bool]
    issue: Callable[[RagConsistencyReport], ConsistencyFinding]


_CHECKS: tuple[_ConsistencyCheck, ...] = (
    _ConsistencyCheck(lambda report: report.fts_gap == 0, _fts_gap_issue),
    _ConsistencyCheck(lambda report: report.fts_orphan_count == 0, _fts_orphan_issue),
    _ConsistencyCheck(lambda report: report.orphan_vec_count == 0, _orphan_vec_issue),
    _ConsistencyCheck(
        lambda report: report.vec == report.chunks, _vector_mismatch_issue
    ),
    _ConsistencyCheck(
        lambda report: report.documents_without_chunks_count == 0,
        _documents_without_chunks_issue,
    ),
    _ConsistencyCheck(
        lambda report: report.chunks_without_vec_count == 0,
        _chunks_without_vec_issue,
    ),
    _ConsistencyCheck(
        lambda report: report.duplicate_chunk_index_count == 0,
        _duplicate_chunk_index_issue,
    ),
    _ConsistencyCheck(
        lambda report: not report.url_level_mismatches, _url_mismatch_issue
    ),
    _ConsistencyCheck(
        lambda report: report.fk_inconsistency_count == 0, _fk_inconsistency_issue
    ),
    _ConsistencyCheck(
        lambda report: report.dimension_mismatch == 0, _embedding_dimension_issue
    ),
    _ConsistencyCheck(lambda report: report.unknown_schema == 0, _unknown_schema_issue),
    _ConsistencyCheck(
        lambda report: not report.diagnostic_errors, _diagnostic_errors_issue
    ),
    _ConsistencyCheck(lambda report: report.read_smoke_test_ok, _read_smoke_test_issue),
    # Fail closed: a probe that could not run marks its dimension unverified, and an
    # unverified dimension is never aggregated as healthy even at all-zero counts.
    _ConsistencyCheck(lambda report: not report.fk_unverified, _fk_unverified_issue),
    _ConsistencyCheck(
        lambda report: not report.embedding_unverified, _embedding_unverified_issue
    ),
    _ConsistencyCheck(
        lambda report: not report.schema_unverified, _schema_unverified_issue
    ),
    # Typed outcomes added by ragrem003, appended after the existing probe-class entries so
    # the summary order of recovery verification is preserved.
    _ConsistencyCheck(
        lambda report: not report.unverified_url_probes, _url_count_unverified_issue
    ),
    _ConsistencyCheck(
        lambda report: not report.schema_mismatch, _schema_mismatch_issue
    ),
    _ConsistencyCheck(
        lambda report: report.invalid_vector_element_count == 0,
        _invalid_vector_elements_issue,
    ),
)


def summarize_issues(report: RagConsistencyReport) -> list[str]:
    """Return severity-prefixed descriptions of the `_CHECKS` rules that are not clean.

    The tuple order is the order the repair guidance assumes: FTS first, then vector
    rows, then the document-level checks, then the URL-level check. Each finding keeps
    its `[WARNING]`/`[CRITICAL]` prefix inside the message for human output.
    """
    issues: list[str] = []
    for check in _CHECKS:
        if check.clean(report):
            continue
        issues.append(check.issue(report).message)
    return issues
