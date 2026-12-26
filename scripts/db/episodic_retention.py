#!/usr/bin/env python3
"""scripts/db/episodic_retention.py — State-aware retention for Episodic events.

Owns the eligibility decision and the bounded single-transaction delete for the
canonical `episodic_events` rows and their derived FTS and Vector state (REQ-003 to
REQ-010). Protection precedence is resolution state (only for the event types that have
one), then importance, then `evidence_of` reference, then age; an `event_type` with no
approved period is never deletable. `delete_event_rows` is the one delete path of an
event's canonical, FTS, and Vector rows, shared with the operator delete.

Plan amem005 Episodic retention policy. ADR-008 Decision Detail 27.
"""

from __future__ import annotations

import threading
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from shared.episodic_values import (
    EXPIRING_RESOLUTION_STATES,
    STATEFUL_EVENT_TYPES,
)

from db.helper import SQLiteHelper

# Resolution states the state rule does not protect, taken from `shared.episodic_values`,
# the contract home; the pin lives in `tests/db/test_episodic_retention.py`. An unresolved
# row of a stateful type is non-expiring by age, so the state rule decides it before the
# age rule is reached. The other types have no resolution state and skip the state rule.
_EXPIRING_STATES = EXPIRING_RESOLUTION_STATES

# The protection checks are one statement (REQ-003 to REQ-008). Only `evidence_of` relations
# protect; `duplicate_of` and `resolution_of` record history. The rows of
# `episodic_relations` follow the canonical delete through ON DELETE CASCADE
# (`scripts/db/schema_sql.py:168-169`); the period CASE yields NULL for a type with no
# approved entry, so that row is never selected (fail-closed).
_PROTECTION_SQL = """
    (event_type NOT IN ({stateful_placeholders})
        OR resolution_state IN ({state_placeholders}))
    AND importance < ?
    AND NOT EXISTS (
        SELECT 1 FROM episodic_relations
        WHERE relation_type = 'evidence_of'
          AND (source_event_id = episodic_events.event_id
               OR target_event_id = episodic_events.event_id)
    )
    AND julianday('now') - julianday(event_time) >= (
        CASE event_type {period_case} END
        + CASE WHEN resolution_state = 'resolved' THEN ? * recurrence ELSE 0 END
    )
"""


@dataclass(frozen=True)
class EpisodicRetentionPolicy:
    """Typed retention policy the caller supplies.

    The engine receives plain typed values, never the agent config dataclass, because
    `db` may import only `shared` and its own modules (`db-only-uses-shared`). Value
    rules are checked once by `agent.services.config_validators` and are not repeated
    here. An empty `periods` mapping means no event type has an approved period, so
    nothing is deletable.
    """

    periods: Mapping[str, int]
    batch_size: int
    max_rows_per_cycle: int
    importance_threshold: float
    recurrence_step: int


@dataclass(frozen=True)
class EpisodicRetentionResult:
    """Result of one bounded retention run.

    `blocked` counts the rows the protection rules or the fail-closed type rule kept,
    so a run reports protection decisions rather than only deletions; `blocked_types`
    lists the event types the store holds with no approved period. A run that reached
    `max_rows_per_cycle` reports it and does not continue past the bound.
    """

    deleted: int
    deleted_ids: tuple[str, ...] = ()
    blocked: int = 0
    blocked_types: tuple[str, ...] = ()
    hit_cycle_bound: bool = False
    interrupted: bool = False


def _protection_predicate(
    policy: EpisodicRetentionPolicy,
    *,
    extra: tuple[Any, ...] = (),
) -> tuple[str, tuple[Any, ...]]:
    """Return the protection predicate and its params in the mapping's order.

    The age rule is `period(event_type) + recurrence x step`, and the extension term is
    added only for a resolved row (REQ-006).
    """
    cases = " ".join("WHEN ? THEN ?" for _ in policy.periods)
    params: list[Any] = [
        *STATEFUL_EVENT_TYPES,
        *_EXPIRING_STATES,
        policy.importance_threshold,
    ]
    for event_type, period in policy.periods.items():
        params.extend([event_type, period])
    params.append(policy.recurrence_step)
    params.extend(extra)
    return _PROTECTION_SQL.format(
        stateful_placeholders=", ".join("?" for _ in STATEFUL_EVENT_TYPES),
        state_placeholders=", ".join("?" for _ in _EXPIRING_STATES),
        period_case=cases,
    ), tuple(params)


def select_deletable_events(
    db: SQLiteHelper,
    policy: EpisodicRetentionPolicy,
    *,
    limit: int | None = None,
) -> list[str]:
    """Return the candidate ids in protection order.

    Only rows that every protection rule fails to protect are returned, at most
    `batch_size` per statement (REQ-009). An empty mapping approves no period, so the
    run is fail-closed and returns nothing.
    """
    if not policy.periods:
        return []
    batch = policy.batch_size if limit is None else min(limit, policy.batch_size)
    sql, params = _protection_predicate(policy, extra=(batch,))
    rows = db.fetchall(
        f"SELECT event_id FROM episodic_events WHERE {sql} ORDER BY event_time LIMIT ?",  # nosec B608 — {sql} is the constant-derived predicate from _protection_predicate() with generated ? placeholders; values bind via params
        params,
    )
    return [row[0] for row in rows]


def count_blocked_events(
    db: SQLiteHelper,
    policy: EpisodicRetentionPolicy,
) -> tuple[int, tuple[str, ...]]:
    """Return the protected row count and the unmapped event types the store holds.

    The count is the complement of the eligibility predicate, so a blocked row is one
    kept by the state, importance, relation, or fail-closed type rule (REQ-008). A row
    whose type has no period makes the predicate NULL, so the counting statement reports
    it as blocked rather than as eligible. With an empty mapping every row is protected
    by the type rule, so the whole store is blocked.
    """
    if not policy.periods:
        blocked = db.execute("SELECT COUNT(*) FROM episodic_events").fetchone()[0]
        unmapped = db.fetchall(
            "SELECT DISTINCT event_type FROM episodic_events ORDER BY event_type"
        )
        return int(blocked), tuple(row[0] for row in unmapped)
    sql, params = _protection_predicate(policy)
    total = db.execute("SELECT COUNT(*) FROM episodic_events").fetchone()[0]
    eligible = db.execute(
        f"SELECT COUNT(*) FROM episodic_events WHERE {sql}",  # nosec B608 — {sql} is the constant-derived predicate from _protection_predicate(); values bind via ? placeholders
        params,
    ).fetchone()[0]
    blocked = int(total) - int(eligible)
    unmapped = db.fetchall(
        "SELECT DISTINCT event_type FROM episodic_events WHERE event_type NOT IN "  # nosec B608 — the interpolated fragment is a ? placeholder list generated from len(policy.periods); values bind via params
        f"({', '.join('?' for _ in policy.periods)}) ORDER BY event_type",
        tuple(policy.periods),
    )
    return int(blocked), tuple(row[0] for row in unmapped)


def _vector_table_exists(db: SQLiteHelper) -> bool:
    """Return whether the database has the Episodic Vector table.

    The table exists exactly when the session was created in the vector-enabled mode
    (the shape gate refuses any other shape), so the engine needs no mode argument.
    """
    rows = db.fetchall(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?",
        ("episodic_events_vec",),
    )
    return bool(rows)


def delete_event_rows(db: SQLiteHelper, event_ids: Sequence[str]) -> list[str]:
    """Delete the events and their derived rows; return the ids actually removed.

    The caller owns the transaction. Canonical rows are deleted first and `RETURNING` is
    the authoritative record of what was removed; the FTS rows and, in the vector-enabled
    mode, the Vector rows are deleted for those ids. Relation rows follow through
    ON DELETE CASCADE (REQ-010). No protection rule is applied here.
    """
    if not event_ids:
        return []
    cursor = db.execute(
        f"DELETE FROM episodic_events WHERE event_id IN "  # nosec B608 — the interpolated fragment is a ? placeholder list generated from len(event_ids); values bind via params
        f"({', '.join('?' for _ in event_ids)}) RETURNING event_id",
        tuple(event_ids),
    )
    removed = [row[0] for row in cursor.fetchall()]
    has_vector_table = _vector_table_exists(db)
    for event_id in removed:
        db.execute("DELETE FROM episodic_events_fts WHERE event_id = ?", (event_id,))
        if has_vector_table:
            db.execute(
                "DELETE FROM episodic_events_vec WHERE event_id = ?", (event_id,)
            )
    return removed


def run_retention(
    db: SQLiteHelper,
    policy: EpisodicRetentionPolicy,
    *,
    stop: threading.Event | None = None,
) -> EpisodicRetentionResult:
    """Delete the eligible rows in bounded batches, one transaction per batch.

    Each batch is removed through `delete_event_rows`. The run stops at
    `max_rows_per_cycle`, `stop` is checked between batches, and an interrupted run
    reports the partial counts without a verification claim (REQ-004).
    """
    deleted_ids: list[str] = []
    hit_cycle_bound = False
    while True:
        if stop is not None and stop.is_set():
            blocked, blocked_types = count_blocked_events(db, policy)
            return EpisodicRetentionResult(
                deleted=len(deleted_ids),
                deleted_ids=tuple(deleted_ids),
                blocked=blocked,
                blocked_types=blocked_types,
                interrupted=True,
            )
        remaining = policy.max_rows_per_cycle - len(deleted_ids)
        if remaining <= 0:
            hit_cycle_bound = True
            break
        candidates = select_deletable_events(db, policy, limit=remaining)
        if not candidates:
            break
        with db.begin_immediate():
            removed = delete_event_rows(db, candidates)
        deleted_ids.extend(removed)
        if len(deleted_ids) >= policy.max_rows_per_cycle:
            hit_cycle_bound = True
            break

    blocked, blocked_types = count_blocked_events(db, policy)
    return EpisodicRetentionResult(
        deleted=len(deleted_ids),
        deleted_ids=tuple(deleted_ids),
        blocked=blocked,
        blocked_types=blocked_types,
        hit_cycle_bound=hit_cycle_bound,
    )


__all__ = [
    "EpisodicRetentionPolicy",
    "EpisodicRetentionResult",
    "count_blocked_events",
    "delete_event_rows",
    "run_retention",
    "select_deletable_events",
]
