#!/usr/bin/env python3
"""scripts/db/recovery_verification.py — Logical verification of a recovered database.

Owns the logical half of recovery verification: dispatch a target to the consistency
contract defined for its domain, and summarize an inconsistent report as
counts/identifiers only (AC-7). Condition classification, the physical
integrity check, and the RecoveryResult policy stay in db.recovery, which calls
these helpers.
"""

import logging
import sqlite3
from collections.abc import Callable
from pathlib import Path

from db.config import DbConfig
from db.helper import SQLiteHelper
from db.models import (
    RagConsistencyReport,
    SessionConsistencyReport,
)
from db.rag_consistency import check_rag_consistency
from db.rag_consistency import is_consistent as rag_is_consistent
from db.session_consistency import (
    check_session_consistency,
)
from db.session_consistency import (
    is_consistent as session_is_consistent,
)

logger = logging.getLogger(__name__)


def _rag_inconsistency_detail(report: RagConsistencyReport) -> str:
    """Summarize a rag report's inconsistencies as counts/identifiers only (AC-7).

    Entries are listed in the order `check_rag_consistency` computes them: the
    unverified-dimension names come first (probe-class failures), then the count-based
    entries. An empty string means the inconsistency came from a check this summary does
    not name (read smoke test, query-stage diagnostic errors).
    """
    mismatches = report.url_level_mismatches or {}
    entries: list[tuple[bool, str]] = [
        (report.fk_unverified, "fk_unverified"),
        (report.embedding_unverified, "embedding_unverified"),
        (report.schema_unverified, "schema_unverified"),
        (report.fts_gap > 0, f"fts_gap={report.fts_gap}"),
        (report.fts_orphan_count > 0, f"fts_orphan={report.fts_orphan_count}"),
        (report.orphan_vec_count > 0, f"orphan_vec={report.orphan_vec_count}"),
        (report.vec != report.chunks, f"vec={report.vec}/chunks={report.chunks}"),
        (report.dimension_mismatch > 0, f"dim_mismatch={report.dimension_mismatch}"),
        (
            report.invalid_vector_element_count > 0,
            f"invalid_vec_elements={report.invalid_vector_element_count}",
        ),
        (
            report.documents_without_chunks_count > 0,
            f"docs_no_chunks={report.documents_without_chunks_count}",
        ),
        (
            report.chunks_without_vec_count > 0,
            f"chunks_no_vec={report.chunks_without_vec_count}",
        ),
        (
            report.duplicate_chunk_index_count > 0,
            f"dup_chunk_idx={report.duplicate_chunk_index_count}",
        ),
        (bool(mismatches), f"url_mismatches={len(mismatches)}"),
    ]
    return "; ".join(text for include, text in entries if include)


def _canonical_inconsistency_entries(
    report: SessionConsistencyReport,
) -> list[tuple[bool, str]]:
    """Summarize the canonical findings of a session report as counts only (AC-7).

    Labels name the fields `_CANONICAL_FINDING_FIELDS` in db.session_consistency lists,
    so the predicate and this summary cover the same findings. An entry is included only
    when its count is above zero, so a consistent canonical database adds no output.
    """
    return [
        (report.canonical_fts_gap > 0, f"canon_fts_gap={report.canonical_fts_gap}"),
        (
            report.canonical_fts_orphan_count > 0,
            f"canon_fts_orphan={report.canonical_fts_orphan_count}",
        ),
        (
            report.canonical_vec_orphan_count > 0,
            f"canon_vec_orphan={report.canonical_vec_orphan_count}",
        ),
        (
            report.canonical_relation_orphan_count > 0,
            f"canon_rel_orphan={report.canonical_relation_orphan_count}",
        ),
        (
            report.invalid_event_type_count > 0,
            f"bad_event_type={report.invalid_event_type_count}",
        ),
        (
            report.invalid_resolution_state_count > 0,
            f"bad_resolution_state={report.invalid_resolution_state_count}",
        ),
        (
            report.invalid_relation_type_count > 0,
            f"bad_relation_type={report.invalid_relation_type_count}",
        ),
        (
            report.importance_out_of_range_count > 0,
            f"importance_out_of_range={report.importance_out_of_range_count}",
        ),
        (
            report.embedding_dimension_mismatch_count > 0,
            f"dim_mismatch={report.embedding_dimension_mismatch_count}",
        ),
        (
            report.non_finite_embedding_count > 0,
            f"non_finite_embedding={report.non_finite_embedding_count}",
        ),
    ]


def _session_inconsistency_detail(report: SessionConsistencyReport) -> str:
    """Summarize a session report's inconsistencies as counts/identifiers only (AC-7).

    Entries are included only when they indicate an inconsistency: orphan counts above
    zero, an unreadable diagnostics table, a failed read smoke test, or non-empty
    diagnostic_errors. The canonical findings are appended after the legacy entries, so
    the existing summary text stays the same for a report with no canonical findings.
    """
    errors = report.diagnostic_errors or ()
    entries: list[tuple[bool, str]] = [
        (
            report.orphaned_message_count > 0,
            f"orphan_msgs={report.orphaned_message_count}",
        ),
        (
            report.orphaned_memory_link_count > 0,
            f"orphan_mem_links={report.orphaned_memory_link_count}",
        ),
        (not report.session_diagnostics_readable, "diag_not_readable"),
        (not report.read_smoke_test_ok, "read_smoke_fail"),
        (bool(errors), f"errors={len(errors)}"),
    ]
    entries.extend(_canonical_inconsistency_entries(report))
    return "; ".join(text for include, text in entries if include)


def _verify_rag_logic(db: SQLiteHelper) -> tuple[bool, str | None]:
    """Return (consistent, count-only detail) for the rag domain.

    An unverified dimension is a verification failure even when the surviving
    numeric checks align (fail-closed contract, seq 03/05).
    """
    report = check_rag_consistency(db)
    if report.fk_unverified or report.embedding_unverified or report.schema_unverified:
        return False, _rag_inconsistency_detail(report)
    if rag_is_consistent(report):
        return True, None
    return False, _rag_inconsistency_detail(report)


def _verify_session_logic(
    db: SQLiteHelper, vector_enabled: bool | None = None
) -> tuple[bool, str | None]:
    """Return (consistent, count-only detail) for the session domain.

    `None` takes the vector mode from the helper.
    """
    if vector_enabled is None:
        vector_enabled = db.session_vector_enabled
    report = check_session_consistency(db, vector_enabled=vector_enabled)
    if session_is_consistent(report):
        return True, None
    return False, _session_inconsistency_detail(report)


# Logical verifiers by target. A target missing from this table skips logical
# verification entirely: no consistency contract is defined for it.
_LOGICAL_VERIFIERS: dict[str, Callable[[SQLiteHelper], tuple[bool, str | None]]] = {
    "rag": _verify_rag_logic,
    "session": _verify_session_logic,
}


def verify_logical(
    db: SQLiteHelper, domain: str, *, session_vector_enabled: bool | None = None
) -> tuple[bool, str | None]:
    """Apply the logical pass rule of `domain` (rag or session) to an open database.

    `session_vector_enabled` selects the session schema mode; `None` takes it
    from the helper. Exceptions propagate to the caller.
    """
    if domain == "session":
        return _verify_session_logic(db, session_vector_enabled)
    return _LOGICAL_VERIFIERS[domain](db)


_MANDATORY_LOGICAL_TARGETS = frozenset({"rag", "session"})


def _run_logical_verification(
    db_config: DbConfig, db_path: Path, target: str
) -> tuple[bool, str | None]:
    """Run logical consistency verification on the restored database.

    `db_config` is the typed configuration supplied by the caller that owns the
    configuration file.

    Returns (consistent, detail_string) — detail contains a short summary
    of counts/identifiers only (no row content), matching AC-7.

    An unknown mandatory target, or a database this stage cannot open, fails
    closed as (False, "verification_unavailable"): a verification gap must never
    be reported as success for a mandatory check. Non-mandatory targets
    (workflow) keep the skip result.

    The sqlite-vec extension path comes from the typed configuration supplied by
    the caller (and is withheld for a vector-disabled session database); this module
    reads no configuration file. A configuration that
    cannot supply sqlite_vec_so is rejected by the caller that builds the typed
    configuration, so it fails closed before this stage is reached.

    The open is read-only (REQ-005): verify(db) callbacks are pure reads, and
    the candidate flow's read-write guarantee lives in the integrity stage,
    which runs read-write before this one (Plan 003 flow preserved).
    """
    verify = _LOGICAL_VERIFIERS.get(target)
    if verify is None:
        if target in _MANDATORY_LOGICAL_TARGETS:
            return False, "verification_unavailable"
        return True, None
    try:
        # The candidate path is supplied explicitly, so the helper's explicit-path route
        # is used: the extension path comes from the typed configuration as an argument.
        # A vector-disabled session database has no vec0 table, so the extension is
        # not loaded for it (ADR-008 DD-09, DD-24); the rag target always loads it.
        vec_so = (
            ""
            if target == "session" and not db_config.session_vector_enabled
            else db_config.sqlite_vec_so
        )
        with SQLiteHelper(
            target,
            db_path=str(db_path),
            sqlite_vec_so=vec_so,
        ).open(read_only=True) as db:
            return verify(db)
    except sqlite3.Error as e:
        logger.error("Logical verification could not open DB: %s", e)
        return False, "verification_unavailable"
    except RuntimeError as e:
        # Fingerprint refusal from the consistency layer (session):
        # a fail-closed verification failure, quoted verbatim for the operator.
        logger.error("Logical verification refused DB schema: %s", e)
        return False, str(e)
