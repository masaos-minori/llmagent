#!/usr/bin/env python3
"""scripts/db/maintenance.py

SQLite operational maintenance: WAL checkpoint, VACUUM, DB rotation,
and session retention.

All functions take an open SQLiteHelper instance or operate on the DB file path
from the typed configuration supplied by the owning process.  None of them modify
the SQLiteHelper class — they encode policy decisions that sit above the
connection layer. This module reads no configuration file.

Typical maintenance schedule:
  After large ingestion : checkpoint_wal(db, "TRUNCATE")
  Weekly                : vacuum_db(db)
  Weekly                : purge_old_sessions(db, cfg)
  Operator-scheduled    : purge_corrupt_archives(cfg, db_cfg)
  Operator-scheduled    : purge_archive_artifacts()
  Before schema change  : rotate_all_dbs(db_cfg, maintenance)  # rag, session, workflow
"""

import logging
import sqlite3
import threading
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path
from typing import Any

from shared.config_utils import get_str, get_typed
from shared.session_lock import SessionLock

from db.config import (
    DbConfig,
)
from db.helper import SQLiteHelper
from db.models import WalCheckpointCounts

logger = logging.getLogger(__name__)


# ── Retention rules ────────────────────────────────────────────────────────────


def retention_guard(value: int, key: str) -> bool:
    """Retention-limit guard shared by the delete helpers.

    Returns True when the rule is disabled (``value == 0``); a negative value
    raises a key-naming ValueError.
    """
    if value < 0:
        raise ValueError(f"'{key}' must be >= 0, got {value}")
    return value == 0


def delete_by_age(
    candidates: Sequence[Path],
    max_age_days: int,
    key: str,
    min_keep: int,
    delete: Callable[[Path], None],
) -> int:
    """Delete candidates older than max_age_days, newest-first order, never the
    newest `min_keep` ones; returns count deleted (0 if disabled).

    `max_age_days == 0` disables the rule; a negative value raises ValueError.
    """
    if retention_guard(max_age_days, key):
        return 0
    threshold = time.time() - max_age_days * 86400
    ordered = sorted(candidates, key=lambda p: p.stat().st_mtime, reverse=True)
    deleted = 0
    for path in ordered[min_keep:]:
        if path.stat().st_mtime < threshold:
            delete(path)
            deleted += 1
    return deleted


def delete_beyond_limit(
    candidates: Sequence[Path],
    max_files: int,
    key: str,
    delete: Callable[[Path], None],
) -> int:
    """Delete candidates beyond the max_files most-recent limit; returns count
    deleted.

    `max_files == 0` disables the rule; a negative value raises ValueError.
    """
    if retention_guard(max_files, key):
        return 0
    ordered = sorted(candidates, key=lambda p: p.stat().st_mtime, reverse=True)
    if len(ordered) <= max_files:
        return 0
    deleted = 0
    for path in ordered[max_files:]:
        delete(path)
        deleted += 1
    return deleted


# ── Maintenance mode and result ────────────────────────────────────────────────


class MaintenanceMode(StrEnum):
    """Mode controlling how database maintenance operations handle errors."""

    STRICT = "strict"
    BEST_EFFORT = "best_effort"


@dataclass(frozen=True)
class MaintenanceResult:
    """Structured result of a maintenance operation.

    In STRICT mode (default), errors raise directly and this is only returned on success.
    In BEST_EFFORT mode, errors are caught and returned as success=False with detail.
    """

    success: bool
    action: str
    mode: MaintenanceMode
    detail: str | None = None
    data: dict | None = None
    # Set when the run was stopped by the cancellation event rather than by a DB
    # error. A stopped run is never reported as success (REQ-004).
    interrupted: bool = False


# ── Error handling helper ──────────────────────────────────────────────────────


def handle_maintenance_error(
    exc: Exception,
    action: str,
    mode: MaintenanceMode,
    *,
    extra_data: dict | None = None,
) -> MaintenanceResult:
    """Handle an error from a maintenance operation.

    Returns a MaintenanceResult(success=False) in BEST_EFFORT mode,
    or re-raises the exception in STRICT mode.
    """
    logger.error("%s failed: %s", action, exc)
    if mode == MaintenanceMode.STRICT:
        raise exc
    return MaintenanceResult(
        success=False,
        action=f"{action}_failed",
        mode=mode,
        detail=str(exc),
        data=extra_data,
    )


def _stopped_result(
    action: str,
    mode: MaintenanceMode,
    data: dict | None = None,
) -> MaintenanceResult:
    """Report a run stopped by the cancellation event.

    A stopped run is not an error and is never reported as success.
    """
    logger.info("%s interrupted by cancellation", action)
    return MaintenanceResult(
        success=False,
        action=action,
        mode=mode,
        detail="interrupted",
        data=data,
        interrupted=True,
    )


def _stopped_or_error(
    action: str,
    mode: MaintenanceMode,
    exc: Exception,
    *,
    data: dict | None = None,
) -> MaintenanceResult:
    """Report a run stopped by the cancellation event, or handle the error.

    An interrupt is reported as a stopped run; every other failure follows the
    existing mode policy in `handle_maintenance_error`.
    """
    if str(exc) == "interrupted":
        return _stopped_result(action, mode, data)
    return handle_maintenance_error(exc, action, mode, extra_data=data)


def _install_stop(db: SQLiteHelper, stop: threading.Event | None) -> None:
    """Install the cancellation handler only when the job supplied an event.

    A call with `stop=None` keeps the existing behavior: no progress handler is
    installed, so the run cannot be interrupted.
    """
    if stop is None:
        return
    db.interrupt_when(stop)


# ── Config helpers ─────────────────────────────────────────────────────────────


def _non_negative_int(cfg: dict[str, Any], key: str, default: int) -> int:
    """Read an int config key via get_typed; negative values raise a key-naming ValueError."""
    value: int = get_typed(cfg, key, int, "an integer", default=default)
    retention_guard(value, key)
    return value


# ── Typed maintenance configuration ────────────────────────────────────────────


@dataclass(frozen=True)
class DbMaintenanceConfig:
    """Typed maintenance configuration supplied by the process that owns the config file.

    Groups the checkpoint, session-retention, rotation-archive, corrupt-archive,
    drill-artifact and quarantine settings that config/agent.toml exposes as
    separate top-level keys. This module never reads a configuration file: the
    owning process supplies the mapping, which `from_mapping()` validates
    (REQ-004).

    Semantics: 0 disables the corresponding rule; negative values are rejected
    with a key-naming ValueError at construction. `archive_dir` stays empty when
    the key is absent, and `db.rotation.resolve_archive_dir()` then applies the
    documented hardcoded fallback.
    """

    wal_checkpoint_mode: str = "TRUNCATE"
    archive_dir: str = ""
    retention_max_sessions: int = 100
    retention_max_age_days: int = 90
    archive_max_files: int = 14
    archive_max_age_days: int = 30
    corrupt_archive_max_files: int = 10
    corrupt_archive_max_age_days: int = 30
    drill_artifact_max_files: int = 14
    drill_artifact_max_age_days: int = 30
    quarantine_max_files: int = 10
    quarantine_max_age_days: int = 90

    @classmethod
    def from_mapping(cls, cfg: Mapping[str, Any]) -> DbMaintenanceConfig:
        """Build the typed configuration from the mapping supplied by the owning process.

        Wrong-typed or negative values raise a key-naming ValueError; an absent
        key falls back to the documented default.
        """
        cfg_dict = dict(cfg)
        raw_mode = cfg_dict.get("sqlite_wal_checkpoint_mode")
        if raw_mode is None or not isinstance(raw_mode, str):
            raw_mode = cls.wal_checkpoint_mode
        return cls(
            wal_checkpoint_mode=raw_mode.upper(),
            archive_dir=get_str(cfg_dict, "sqlite_archive_dir", cls.archive_dir),
            retention_max_sessions=_non_negative_int(
                cfg_dict, "sqlite_retention_max_sessions", cls.retention_max_sessions
            ),
            retention_max_age_days=_non_negative_int(
                cfg_dict, "sqlite_retention_max_age_days", cls.retention_max_age_days
            ),
            archive_max_files=_non_negative_int(
                cfg_dict, "sqlite_archive_max_files", cls.archive_max_files
            ),
            archive_max_age_days=_non_negative_int(
                cfg_dict, "sqlite_archive_max_age_days", cls.archive_max_age_days
            ),
            corrupt_archive_max_files=_non_negative_int(
                cfg_dict,
                "sqlite_corrupt_archive_max_files",
                cls.corrupt_archive_max_files,
            ),
            corrupt_archive_max_age_days=_non_negative_int(
                cfg_dict,
                "sqlite_corrupt_archive_max_age_days",
                cls.corrupt_archive_max_age_days,
            ),
            drill_artifact_max_files=_non_negative_int(
                cfg_dict,
                "sqlite_drill_artifact_max_files",
                cls.drill_artifact_max_files,
            ),
            drill_artifact_max_age_days=_non_negative_int(
                cfg_dict,
                "sqlite_drill_artifact_max_age_days",
                cls.drill_artifact_max_age_days,
            ),
            quarantine_max_files=_non_negative_int(
                cfg_dict, "sqlite_quarantine_max_files", cls.quarantine_max_files
            ),
            quarantine_max_age_days=_non_negative_int(
                cfg_dict, "sqlite_quarantine_max_age_days", cls.quarantine_max_age_days
            ),
        )


# ── Policy dataclasses ─────────────────────────────────────────────────────────


@dataclass(frozen=True)
class RetentionConfig:
    """Session retention policy, by last activity (the newest message, else the creation time).

    max_sessions keeps the N most recently active sessions that hold a message;
    max_age_days deletes sessions inactive for more than N days.

    Semantics: 0 disables the corresponding rule (deletes nothing); negative
    values are rejected with ValueError when the typed configuration is built and
    in the purge helpers.
    """

    max_sessions: int = DbMaintenanceConfig.retention_max_sessions
    max_age_days: int = DbMaintenanceConfig.retention_max_age_days

    @classmethod
    def from_typed(cls, m: DbMaintenanceConfig) -> RetentionConfig:
        """Project the session-retention fields of the injected typed configuration."""
        return cls(
            max_sessions=m.retention_max_sessions,
            max_age_days=m.retention_max_age_days,
        )


@dataclass(frozen=True)
class CorruptArchiveRetentionConfig:
    """Retention policy for timestamped *_corrupt_* archive files created by
    db.recovery._restore_from_backup() before restoring; max_files keeps the
    most-recent N archives per source database; max_age_days deletes archives
    older than N days.

    Semantics: 0 disables the corresponding rule (deletes nothing); negative
    values are rejected with ValueError when the typed configuration is built and
    in the purge helpers.
    """

    max_files: int = DbMaintenanceConfig.corrupt_archive_max_files
    max_age_days: int = DbMaintenanceConfig.corrupt_archive_max_age_days

    @classmethod
    def from_typed(cls, m: DbMaintenanceConfig) -> CorruptArchiveRetentionConfig:
        """Project the corrupt-archive fields of the injected typed configuration."""
        return cls(
            max_files=m.corrupt_archive_max_files,
            max_age_days=m.corrupt_archive_max_age_days,
        )


# ── Maintenance operations ─────────────────────────────────────────────────────


def checkpoint_wal(
    db: SQLiteHelper,
    maintenance: DbMaintenanceConfig,
    mode: str | None = None,
    *,
    stop: threading.Event | None = None,
) -> WalCheckpointCounts:
    """Run a WAL checkpoint and return the counters with the interrupted flag.

    `mode` overrides the default; when it is absent the mode comes from the
    injected typed configuration. Raises ValueError for an unknown mode.

    `stop` is the job's cancellation event: a set event aborts the statement at the
    next progress callback, and the run is reported as interrupted with zero counters
    rather than as a completed checkpoint (REQ-002).
    """
    if mode is None:
        mode = maintenance.wal_checkpoint_mode
    _install_stop(db, stop)
    try:
        return db.checkpoint(mode)
    except sqlite3.OperationalError as exc:
        if str(exc) == "interrupted":
            logger.info("checkpoint_wal interrupted by cancellation")
            return WalCheckpointCounts(0, 0, 0, interrupted=True)
        raise


def vacuum_db(
    db: SQLiteHelper,
    mode: MaintenanceMode = MaintenanceMode.STRICT,
    *,
    stop: threading.Event | None = None,
) -> MaintenanceResult:
    """Run VACUUM to rebuild the DB file and reclaim freed pages.

    In STRICT mode (default), raises on failure.
    In BEST_EFFORT mode, returns MaintenanceResult(success=False, detail=str(exc)).
    Catches any sqlite3.Error (not only OperationalError) plus RuntimeError.
    This function performs no config loading; elsewhere in this module
    config-load failures propagate in both modes.
    Cannot run inside a transaction; requires ~2× DB size in free disk space.

    `stop` is the job's cancellation event; a VACUUM past its last progress
    callback cannot be interrupted, so the operation is recorded `not_cancelable`
    at registration rather than here (REQ-002).
    """
    _install_stop(db, stop)
    try:
        db.vacuum()
        return MaintenanceResult(success=True, action="vacuum", mode=mode)
    except (sqlite3.Error, RuntimeError) as e:
        return _stopped_or_error("vacuum", mode, e)


# Session ids whose last activity is older than the cutoff. Activity is the newest
# message, or the creation time for a session without one.
_EXPIRED_SESSION_IDS_SQL = (
    "SELECT s.session_id FROM sessions s LEFT JOIN ("
    "SELECT session_id, MAX(created_at) AS last_at FROM messages GROUP BY session_id"
    ") a ON a.session_id = s.session_id "
    "WHERE COALESCE(a.last_at, s.created_at) < strftime('%Y-%m-%dT%H:%M:%SZ', 'now', ?)"
)


type TryLock = Callable[[int], SessionLock | None]


def _claim_deletable(
    session_ids: list[int], try_lock: TryLock | None, held: list[SessionLock]
) -> list[int]:
    """Return the ids no other holder has locked; their locks are added to ``held``."""
    if try_lock is None:
        return session_ids
    deletable: list[int] = []
    for session_id in session_ids:
        lock = try_lock(session_id)
        if lock is None:
            logger.info("Retention: skipped session %s in use", session_id)
            continue
        held.append(lock)
        deletable.append(session_id)
    return deletable


def _delete_session_rows(db: SQLiteHelper, session_ids: list[int]) -> int:
    """Delete the given sessions; returns the number of rows deleted."""
    if not session_ids:
        return 0  # IN () must not be built
    placeholders = ",".join("?" * len(session_ids))
    cur = db.execute(
        f"DELETE FROM sessions WHERE session_id IN ({placeholders})",  # nosec B608 — placeholders is "?" * n, not user input
        tuple(session_ids),
    )
    return int(cur.rowcount)


def _delete_sessions_by_age(
    db: SQLiteHelper,
    max_age_days: int,
    keep_session_id: int | None = None,
    try_lock: TryLock | None = None,
    held: list[SessionLock] | None = None,
) -> tuple[int, bool]:
    """Delete sessions inactive for more than max_age_days; returns (rows deleted, exempted).

    When `keep_session_id` is given and that session is itself an age-rule delete
    candidate, it is exempted from deletion and `exempted` is True (0 if disabled).

    `max_age_days == 0` disables the rule; a negative value raises ValueError.
    """
    if retention_guard(max_age_days, "sqlite_retention_max_age_days"):
        return 0, False
    cutoff = f"-{max_age_days} days"
    expired = [
        row[0] for row in db.execute(_EXPIRED_SESSION_IDS_SQL, (cutoff,)).fetchall()
    ]
    exempted = keep_session_id is not None and keep_session_id in expired
    candidates = [sid for sid in expired if sid != keep_session_id]
    deleted = _delete_session_rows(
        db, _claim_deletable(candidates, try_lock, [] if held is None else held)
    )
    if deleted:
        logger.info(
            "Retention: removed %s sessions inactive for over %s days",
            deleted,
            max_age_days,
        )
    return deleted, exempted


def _delete_sessions_beyond_limit(
    db: SQLiteHelper,
    max_sessions: int,
    keep_session_id: int | None = None,
    try_lock: TryLock | None = None,
    held: list[SessionLock] | None = None,
) -> tuple[int, bool]:
    """Delete sessions beyond the max_sessions most-recently-active limit; returns (rows deleted, exempted).

    Only sessions that hold a message are ranked, so empty sessions neither take a
    keep slot nor are deleted by this rule. The exempted `keep_session_id` does not
    consume a keep slot (kept count may exceed max_sessions by one). Equal activity
    resolves deterministically: the lowest `session_id` is deleted first.

    `max_sessions == 0` disables the rule; a negative value raises ValueError.
    """
    if retention_guard(max_sessions, "sqlite_retention_max_sessions"):
        return 0, False
    rows = db.fetchall(
        "SELECT session_id FROM messages GROUP BY session_id"
        " ORDER BY MAX(created_at) DESC, session_id DESC"
    )
    if len(rows) <= max_sessions:
        return 0, False
    candidates = [row[0] for row in rows[max_sessions:]]
    if keep_session_id is None:
        exempted = False
        to_delete = candidates
    else:
        exempted = keep_session_id in candidates
        to_delete = [sid for sid in candidates if sid != keep_session_id]
    to_delete = _claim_deletable(to_delete, try_lock, [] if held is None else held)
    if not to_delete:
        return 0, exempted
    deleted = _delete_session_rows(db, to_delete)
    logger.info(
        "Retention: removed %s sessions beyond limit of %s",
        deleted,
        max_sessions,
    )
    return deleted, exempted


def purge_old_sessions(
    db: SQLiteHelper,
    cfg: RetentionConfig,
    mode: MaintenanceMode = MaintenanceMode.STRICT,
    *,
    keep_session_id: int | None = None,
    stop: threading.Event | None = None,
    try_lock: TryLock | None = None,
) -> MaintenanceResult:
    """Delete sessions exceeding the retention policy (age-based then count-based).

    Both delete rules run inside one BEGIN IMMEDIATE transaction: on any DB error
    the whole purge is rolled back and no partial deletions survive.

    CASCADE removes messages. In STRICT mode (default), raises on DB errors.
    In BEST_EFFORT mode, returns MaintenanceResult with zeroed counts
    (the transaction was rolled back; attempted counts are not reported).

    Negative-retention `ValueError`s raised by the delete helpers propagate in
    both modes (the transaction rolls back, so no partial deletions survive).
    `cfg` is supplied by the caller that owns the configuration; this module does
    not read a config file.

    When `keep_session_id` is given and that session was a delete candidate under at
    least one rule, it is exempted and surfaced as `data["kept_active_session"]`
    (None when nothing was exempted).

    With `try_lock`, a candidate it returns None for is in use and is left in
    place; the locks of the deleted ones are held until the transaction ends.

    `stop` is the job's cancellation event: an interrupt rolls the transaction back,
    so a stopped run leaves the previous state and is reported as stopped (REQ-002).
    """
    zeroed = {"age_deleted": 0, "count_deleted": 0, "kept_active_session": None}
    _install_stop(db, stop)
    held: list[SessionLock] = []
    try:
        with db.begin_immediate():
            age_deleted, age_exempted = _delete_sessions_by_age(
                db, cfg.max_age_days, keep_session_id, try_lock, held
            )
            count_deleted, count_exempted = _delete_sessions_beyond_limit(
                db, cfg.max_sessions, keep_session_id, try_lock, held
            )
        kept = keep_session_id if (age_exempted or count_exempted) else None
        if kept is not None:
            logger.info("Retention: kept active session %s beyond retention", kept)

        return MaintenanceResult(
            success=True,
            action="purge",
            mode=mode,
            data={
                "age_deleted": age_deleted,
                "count_deleted": count_deleted,
                "kept_active_session": kept,
            },
        )
    except sqlite3.Error as e:
        return _stopped_or_error("purge", mode, e, data=zeroed)
    finally:
        for lock in held:
            lock.close()


def purge_corrupt_archives(
    cfg: CorruptArchiveRetentionConfig,
    db_cfg: DbConfig,
    mode: MaintenanceMode = MaintenanceMode.STRICT,
    *,
    stop: threading.Event | None = None,
) -> MaintenanceResult:
    """Delete timestamped *_corrupt_* archive files (created by
    db.recovery._restore_from_backup()) exceeding the retention policy
    (age-based then count-based), applied independently per source database.

    In STRICT mode (default), raises on filesystem errors.
    In BEST_EFFORT mode, returns MaintenanceResult with partial counts on error.
    Negative-retention `ValueError`s raised by the delete helpers propagate in
    both modes. The typed configuration and the database paths are supplied by the
    caller that owns the configuration; this module reads no config file.

    `stop` is the job's cancellation event. File deletion has no SQLite progress
    callback, so the event is honored at the per-database boundary: the archives
    already deleted stay deleted and the run is reported as stopped (REQ-002).
    """
    age_deleted = 0
    count_deleted = 0

    try:
        for raw_path in (db_cfg.rag_db_path, db_cfg.session_db_path):
            if stop is not None and stop.is_set():
                return _stopped_result(
                    "purge_corrupt_archives",
                    mode,
                    data={"age_deleted": age_deleted, "count_deleted": count_deleted},
                )
            db_path = Path(raw_path)
            archive_dir = db_path.parent
            pattern = f"{db_path.stem}_corrupt_*{db_path.suffix}"
            deleted = delete_by_age(
                list(archive_dir.glob(pattern)),
                cfg.max_age_days,
                "sqlite_corrupt_archive_max_age_days",
                0,
                Path.unlink,
            )
            if deleted:
                logger.info(
                    "Retention: removed %s corrupt archives older than %s days",
                    deleted,
                    cfg.max_age_days,
                )
            age_deleted += deleted
            deleted = delete_beyond_limit(
                list(archive_dir.glob(pattern)),
                cfg.max_files,
                "sqlite_corrupt_archive_max_files",
                Path.unlink,
            )
            if deleted:
                logger.info(
                    "Retention: removed %s corrupt archives beyond limit of %s",
                    deleted,
                    cfg.max_files,
                )
            count_deleted += deleted

        return MaintenanceResult(
            success=True,
            action="purge_corrupt_archives",
            mode=mode,
            data={"age_deleted": age_deleted, "count_deleted": count_deleted},
        )
    except OSError as e:
        return handle_maintenance_error(
            e,
            "purge_corrupt_archives",
            mode,
            extra_data={"age_deleted": age_deleted, "count_deleted": count_deleted},
        )
