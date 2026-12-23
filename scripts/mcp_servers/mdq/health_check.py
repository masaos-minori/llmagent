#!/usr/bin/env python3
"""scripts/mcp_servers/mdq/health_check.py — Health check logic for mdq-mcp server.

check_health() reads the shared startup-configuration result instead of loading configuration
itself, and publishes the Security Posture mdq_security_validation builds. The ordinary health
body carries only non-sensitive state: the service name, the size of the authorized-root list,
and the deny-all flag. Dependency values are reason codes from the closed health vocabulary, so
a health response holds no absolute database path, no database-wide count, no database-wide
timestamp, and no configuration path (REQ-003). The two readiness entries the details map adds
are the canonical schema identity (a hash of canonical text) and the readiness condition name,
so a consumer can see which condition the probe observed. The capability state composed here also
carries the store's capacity level when a caller supplies the revalidation tracker (REQ-007).

Dependency direction: health_check → models, security_validation, startup_config
Import from here:  from mcp_servers.mdq.health_check import check_health
"""

from __future__ import annotations

import sqlite3
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from db.helper import apply_connection_pragmas
from fastapi.responses import JSONResponse
from shared.capacity_metrics import RevalidationTracker
from shared.mcp_health_contract import (
    CAPABILITY_STATE_DEGRADED,
    CAPABILITY_STATE_OK,
    CAPABILITY_STATE_UNAVAILABLE,
    HEALTH_REASON_SERVER_UNAVAILABLE,
    CapabilityState,
    CapabilityStateName,
)
from shared.mdq_schema import MDQ_CANONICAL_DDL, MDQ_CREATE_STATEMENTS
from shared.schema_fingerprint import assert_matches
from shared.security.posture_contract import SecurityPosture

from mcp_servers.health_response import capability_state_for_level, make_health_response
from mcp_servers.mdq.db_schema import mdq_schema_id
from mcp_servers.mdq.mdq_models import (
    ORPHAN_CHUNK_SQL_CONDITION,
    STALE_STATE_SQL_CASE,
    STALE_STATES,
)
from mcp_servers.mdq.mdq_security_validation import (
    build_mdq_posture,
    configured_allowed_dirs,
)
from mcp_servers.mdq.startup_config import StartupConfig

# The capability the tool catalog names for mdq (`config/tool_catalog.toml`), so the state the
# server reports is the state the Agent reads.
MDQ_CAPABILITY = "mdq.corpus"

# The store key `db.config.CAPACITY_STORE_PATH_KEYS` uses for the mdq store, the same key the
# admission guard in `mdq_service.py` reads.
MDQ_STORE_KEY = "mdq"

# The readiness conditions REQ-006 names. These are internal condition labels published as a
# `details` entry, not capability states or reason codes, so the closed vocabularies stay as the
# contract owner defines them; the mapping below is the one documented in
# docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md.
READY_CONDITION_HEALTHY = "healthy"
READY_CONDITION_REBUILD_IN_PROGRESS = "rebuild_in_progress"
READY_CONDITION_DEGRADED = "degraded"
READY_CONDITION_INCONSISTENT = "inconsistent"
READY_CONDITION_FAILED = "failed"

# Condition name to the closed capability state it maps onto. A reason code is carried only when
# the condition blocks readiness, because no member of the closed reason vocabulary names the
# stale-document or orphan-chunk case; a condition that does not block readiness reports a state
# with no reason code.
CAPABILITY_STATE_BY_CONDITION: dict[str, CapabilityStateName] = {
    READY_CONDITION_HEALTHY: CAPABILITY_STATE_OK,
    READY_CONDITION_REBUILD_IN_PROGRESS: CAPABILITY_STATE_DEGRADED,
    READY_CONDITION_DEGRADED: CAPABILITY_STATE_DEGRADED,
    READY_CONDITION_INCONSISTENT: CAPABILITY_STATE_DEGRADED,
    READY_CONDITION_FAILED: CAPABILITY_STATE_UNAVAILABLE,
}


@dataclass(frozen=True)
class HealthProbe:
    """The probe facts the /health body and the security posture share.

    `deps` holds reason codes, `details` the non-sensitive details the caller may extend (the
    mapping itself is mutable; freezing prevents only reassignment), `startup` the shared startup
    result, and the last four fields are the facts `build_mdq_posture()` judges.
    """

    deps: dict[str, str]
    details: dict[str, object]
    startup: StartupConfig
    db_file_present: bool
    schema_error: tuple[str, str] | None
    schema_checked: bool
    index_stats: Mapping[str, object] | None


def _corpus_capability(
    deps: Mapping[str, str],
    condition: str,
    capacity: RevalidationTracker | None = None,
) -> dict[str, CapabilityState]:
    """The corpus capability state, read from the condition the probe observed.

    The condition name maps onto the closed capability vocabulary above. A dependency failure means
    the corpus cannot be served, so the state is `unavailable` with the availability reason code; a
    condition that does not block readiness reports its state with no reason code, and a healthy
    condition reports `ok`. Only the closed state and reason vocabularies are used, and no path or
    count is carried.

    `capacity` is the revalidation tracker for this process's store, or None when a caller
    supplies none; the mdq server supplies its capacity sampler's tracker (REQ-011). When one
    is supplied, its level is mapped through the shared producer mapping (Plan row 37): a critical
    level cannot read as normally available, so an `ok` condition reports `degraded` with the
    capacity reason code. The observed condition stays authoritative for the state when it already
    reports more than `ok`, and the level contributes only its reason code, because the store stays
    serviceable at critical while the safe reads remain available (AC-4).
    """
    if HEALTH_REASON_SERVER_UNAVAILABLE in set(deps.values()):
        return {
            MDQ_CAPABILITY: CapabilityState(
                CAPABILITY_STATE_UNAVAILABLE, HEALTH_REASON_SERVER_UNAVAILABLE
            )
        }
    state = CAPABILITY_STATE_BY_CONDITION.get(condition, CAPABILITY_STATE_OK)
    level = capacity.level(MDQ_STORE_KEY) if capacity is not None else None
    mapped = capability_state_for_level(level)
    if state is CAPABILITY_STATE_OK:
        return {MDQ_CAPABILITY: mapped}
    return {MDQ_CAPABILITY: CapabilityState(state, mapped.reason_code)}


def _health_response(
    deps: Mapping[str, str],
    details: Mapping[str, object],
    posture: SecurityPosture,
    condition: str,
    capacity: RevalidationTracker | None = None,
) -> JSONResponse:
    """Build the health body from the dependency result, the non-sensitive details, and the posture."""
    capabilities = _corpus_capability(deps, condition, capacity)
    reasons = [
        state.reason_code
        for state in capabilities.values()
        if state.reason_code is not None
    ]
    result: JSONResponse = make_health_response(
        dict(deps),
        dict(details),
        security=posture,
        capabilities=capabilities,
        degraded_reasons=reasons,
    )
    return result


def _check_stale_documents(conn: sqlite3.Connection) -> dict[str, int] | None:
    """Count documents per state in the shared stale vocabulary (REQ-004).

    The counts come from `STALE_STATE_SQL_CASE`, the SQL view of `classify_stale_state()`, so the
    health read and the outline read use the same definition. `inconsistent` is the state the
    `documents` table cannot show on its own, so it is counted from the orphan-chunk condition.
    Returns `None` when the `documents` table is missing, which keeps the schema-error path and the
    key-presence behavior unchanged.
    """
    try:
        rows = conn.execute(
            f"SELECT {STALE_STATE_SQL_CASE} AS state, COUNT(*) AS cnt FROM documents GROUP BY state"  # nosec B608 — STALE_STATE_SQL_CASE is a fixed string constant
        ).fetchall()
        counts: dict[str, int] = {state: 0 for state in STALE_STATES}
        for row in rows:
            counts[str(row["state"])] = int(row["cnt"])
        counts["inconsistent"] = int(
            conn.execute(
                f"SELECT COUNT(*) AS cnt FROM chunks WHERE {ORPHAN_CHUNK_SQL_CONDITION}"  # nosec B608 — ORPHAN_CHUNK_SQL_CONDITION is a fixed string constant
            ).fetchone()["cnt"]
        )
        return counts
    except sqlite3.OperationalError:
        return None


# The scratch probe writes only to its own connection, so the live store stays inspect-only.
# The columns the probe row must carry are the NOT NULL ones of the canonical `chunks` statement.
_PROBE_INSERT = (
    "INSERT INTO chunks (chunk_id, doc_id, source_path, heading, content, "
    "normalized_content, start_line, end_line, section_content_hash, content_hash, "
    "indexed_at) "
    "VALUES ('probe', 'probe', 'probe', 'probe', 'probe', 'probe', 1, 1, 'h', 'h', 0.0)"
)


def _scratch_apply() -> sqlite3.Connection:
    """Open a scratch in-memory connection holding the full canonical DDL.

    The statements are applied as written, including the FTS5 statement, because the probe needs the
    virtual table itself. `apply_ddl_in_memory` strips virtual statements so no extension is loaded,
    which would leave the probe with nothing to synchronize against.
    """
    scratch = sqlite3.connect(":memory:")
    for statement in MDQ_CREATE_STATEMENTS:
        scratch.execute(statement)
    return scratch


def _functional_sync_probe() -> tuple[str, str] | None:
    """Probe the canonical definitions through insert, update, and delete (REQ-002).

    The probe runs on a scratch apply of the canonical DDL: it is the only part of readiness that
    writes, and it writes to its own connection, never to the live store. A no-op trigger body
    cannot pass it, because the row has to reach the FTS index on insert, be replaced on update, and
    disappear on delete. Returns a `(dependency_key, reason_code)` pair when a probe step does not
    synchronize, else `None`.
    """
    scratch = _scratch_apply()
    try:
        # The probe row is a `chunks` child row, so its parent has to exist for the insert to apply.
        scratch.execute(
            "INSERT INTO documents (doc_id, source_path, mtime_ns, size_bytes, "
            "path_mtime_fingerprint, source_content_hash, indexed_at) "
            "VALUES ('probe', 'probe', 0, 0, 'probe', 'h', 0.0)"
        )
        scratch.execute(_PROBE_INSERT)
        if scratch.execute("SELECT COUNT(*) FROM chunks_fts").fetchone()[0] != 1:
            return "fts5", HEALTH_REASON_SERVER_UNAVAILABLE
        rowid = scratch.execute(
            "SELECT rowid FROM chunks WHERE chunk_id = 'probe'"
        ).fetchone()[0]
        scratch.execute("UPDATE chunks SET content = 'probe2' WHERE chunk_id = 'probe'")
        row = scratch.execute(
            "SELECT content FROM chunks_fts WHERE rowid = ?", (rowid,)
        ).fetchone()
        if row is None or row[0] != "probe2":
            return "fts5", HEALTH_REASON_SERVER_UNAVAILABLE
        scratch.execute("DELETE FROM chunks WHERE chunk_id = 'probe'")
        if scratch.execute("SELECT COUNT(*) FROM chunks_fts").fetchone()[0] != 0:
            return "fts5", HEALTH_REASON_SERVER_UNAVAILABLE
    except sqlite3.Error:
        return "fts5", HEALTH_REASON_SERVER_UNAVAILABLE
    finally:
        scratch.close()
    return None


def _check_schema_health(conn: sqlite3.Connection) -> tuple[str, str] | None:
    """Verify the stored shape against the canonical definitions and the FTS5 query path.

    The stored FTS5 statement text and the normalized trigger SQL are compared through the shared
    fingerprint comparison instead of by name sets, so a plain table named `chunks_fts` or a no-op
    trigger body is refused (AC-1), and a shape deviation is reported on the `db_schema` key the name
    checks used. The read-only query probe then runs against the live store, so an FTS5 table whose
    index cannot answer a query keeps its own `fts5` key, and the functional synchronization probe on
    a scratch apply reports a trigger that does not synchronize on the same key. The live database is
    never written to.

    Returns a `(dependency_key, reason_code)` pair describing the failure, or `None` when the
    schema and the FTS5 index are healthy. The reason code replaces the message that carried the
    database path (REQ-003); the dependency key stays so the posture names which part failed.
    """
    try:
        assert_matches(conn, MDQ_CANONICAL_DDL, label="mdq.sqlite")
    except RuntimeError:
        return "db_schema", HEALTH_REASON_SERVER_UNAVAILABLE

    try:
        conn.execute(
            "SELECT COUNT(*) FROM chunks_fts WHERE chunks_fts = 'delete' LIMIT 1"
        ).fetchone()
    except sqlite3.DatabaseError:
        # `no such table` is an OperationalError and an FTS5 index corruption is a DatabaseError, so
        # the wider type is what keeps a broken index a reported condition rather than an exception.
        return "fts5", HEALTH_REASON_SERVER_UNAVAILABLE

    return _functional_sync_probe()


def _collect_index_stats(conn: sqlite3.Connection) -> dict[str, object]:
    """Gather the index state the posture judges.

    The counts are the input to the posture's index check only. They are not written to the
    health body, because the ordinary health body reports state codes rather than database-wide
    counts (REQ-003).
    """
    chunk_count = conn.execute("SELECT COUNT(*) FROM chunks").fetchone()[0]
    doc_count = conn.execute(
        "SELECT COUNT(DISTINCT source_path) FROM documents"
    ).fetchone()[0]
    fts_count = conn.execute(
        "SELECT COUNT(*) FROM chunks_fts WHERE chunks_fts != 'delete'"
    ).fetchone()[0]

    state_counts = _check_stale_documents(conn)
    return {
        "document_count": doc_count,
        "chunk_count": chunk_count,
        "fts_row_count": fts_count,
        # `stale_document_count` keeps its current meaning: the count of documents in the `stale`
        # state. `stale_state_counts` is the additive per-state block (REQ-004).
        "stale_document_count": state_counts["stale"]
        if state_counts is not None
        else None,
        "stale_state_counts": state_counts,
    }


def _stat_count(index_stats: Mapping[str, object], key: str) -> int:
    """Read one count from the index stats as an int, treating a non-number as zero."""
    value = index_stats.get(key)
    return int(value) if isinstance(value, int) else 0


def _readiness_condition(
    schema_error: tuple[str, str] | None, index_stats: Mapping[str, object] | None
) -> str:
    """Name the readiness condition the observed facts show (REQ-006).

    `failed` is the definition or probe refusal, `rebuild_in_progress` is the FTS index holding no
    rows while documents or chunks exist, `inconsistent` is an FTS row count that does not match the
    chunks rows or an orphan chunk, `degraded` is documents in the stale or missing state, and
    `healthy` is none of these. The name is a label for the condition the probe observed; `ready` is
    still derived from the dependency map plus the posture's validated flag, so this function does
    not decide readiness by itself.
    """
    if schema_error is not None:
        return READY_CONDITION_FAILED
    if index_stats is None:
        return READY_CONDITION_HEALTHY

    fts_rows = _stat_count(index_stats, "fts_row_count")
    chunk_rows = _stat_count(index_stats, "chunk_count")
    doc_rows = _stat_count(index_stats, "document_count")
    if fts_rows == 0 and (doc_rows > 0 or chunk_rows > 0):
        return READY_CONDITION_REBUILD_IN_PROGRESS

    state_counts = index_stats.get("stale_state_counts")
    counts = state_counts if isinstance(state_counts, Mapping) else {}
    if fts_rows != chunk_rows or _stat_count(counts, "inconsistent") > 0:
        return READY_CONDITION_INCONSISTENT
    if _stat_count(counts, "stale") > 0 or _stat_count(counts, "missing") > 0:
        return READY_CONDITION_DEGRADED
    return READY_CONDITION_HEALTHY


def probe_dependencies(startup: StartupConfig) -> HealthProbe:
    """Probe the database against the shared startup result for health and the posture.

    Shared by `check_health()` (the /health endpoint) and the import-time security-posture build
    in `mdq_server.py`. Returns a `HealthProbe`. Its trailing four fields plus `startup` are the
    contract `build_mdq_posture()` consumes; `deps` and `details` are carried alongside so the
    /health body can be composed by the caller.

    No configuration is read here: a missing production configuration is a pre-bind failure
    (AC-6), so no configuration dependency remains for a health request to report. `deps` values
    are reason codes, and `details` carries only non-sensitive state: the canonical identity hash and
    the readiness condition name are hashes and names, not paths, counts, or timestamps (REQ-003).
    """
    deps: dict[str, str] = {}
    details: dict[str, object] = {
        "service": "mdq-mcp",
        "mdq_schema_id": mdq_schema_id,
    }

    allowed_dirs = configured_allowed_dirs(startup)
    details["allowed_dirs_count"] = len(allowed_dirs)
    details["deny_all"] = len(allowed_dirs) == 0

    db_file_present = Path(startup.db_path).is_file()
    if not db_file_present:
        deps["db_file"] = HEALTH_REASON_SERVER_UNAVAILABLE
        details["readiness_condition"] = READY_CONDITION_FAILED
        return HealthProbe(
            deps=deps,
            details=details,
            startup=startup,
            db_file_present=False,
            schema_error=None,
            schema_checked=False,
            index_stats=None,
        )

    schema_error: tuple[str, str] | None = None
    schema_checked = False
    index_stats: Mapping[str, object] | None = None
    conn = sqlite3.connect(startup.db_path)
    conn.row_factory = sqlite3.Row
    apply_connection_pragmas(conn, write_mode=False)
    try:
        schema_error = _check_schema_health(conn)
        schema_checked = True
        if schema_error is not None:
            deps[schema_error[0]] = schema_error[1]
        else:
            index_stats = _collect_index_stats(conn)
    finally:
        conn.close()

    details["readiness_condition"] = _readiness_condition(schema_error, index_stats)

    return HealthProbe(
        deps=deps,
        details=details,
        startup=startup,
        db_file_present=db_file_present,
        schema_error=schema_error,
        schema_checked=schema_checked,
        index_stats=index_stats,
    )


def build_posture_from_probe(probe: HealthProbe) -> SecurityPosture:
    """Build the mdq security posture from one probe result."""
    return build_mdq_posture(
        probe.startup,
        probe.db_file_present,
        probe.schema_error,
        probe.schema_checked,
        probe.index_stats,
    )


def check_health(
    startup: StartupConfig,
    extra_details: Mapping[str, object] | None = None,
    *,
    capacity: RevalidationTracker | None = None,
) -> JSONResponse:
    """Check mdq-mcp health and return the response for the shared result it is given.

    `extra_details` is the caller's non-sensitive addition to the details block, such as the
    read-only dedup metrics the server merges in, so the body stays composed in one place.
    `capacity` is the revalidation tracker for this process's store; the mdq server supplies its
    capacity sampler's tracker (REQ-011), so the body carries the recorded `mdq` level through
    the corpus-capability mapping.
    """
    probe = probe_dependencies(startup)
    details = probe.details
    if extra_details:
        details.update(dict(extra_details))
    condition = str(details.get("readiness_condition", READY_CONDITION_FAILED))
    posture = build_posture_from_probe(probe)
    return _health_response(probe.deps, details, posture, condition, capacity)
