#!/usr/bin/env python3
"""scripts/db/artifact_retention.py — Bounded retention sweeps for non-corrupt DB artifacts.

Owns the four sweeps that keep the archive tree bounded: rotation archives,
drill JSON audit artifacts, recovery sidecar-quarantine directories, and stale
restore/drill working files (age rule then count rule per source database,
most-recent protected). The corrupt-archive contract stays in db.maintenance
(`purge_corrupt_archives`); this module is its sibling for the remaining
artifact classes.

ADR-020 recovery policy; Plan 008 artifact retention.
"""

import logging
import re
import shutil
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from db.config import DbConfig
from db.maintenance import (
    DbMaintenanceConfig,
    MaintenanceMode,
    MaintenanceResult,
    delete_beyond_limit,
    delete_by_age,
    handle_maintenance_error,
)
from db.rotation import resolve_archive_dir

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class ArtifactRetentionConfig:
    """Retention policy for the non-corrupt artifact classes swept by
    purge_archive_artifacts(): rotation archives, drill JSON artifacts, and
    recovery sidecar-quarantine directories; max_files keeps the most-recent N
    artifacts per source database; max_age_days deletes artifacts older than N days.

    Semantics: 0 disables the corresponding rule (deletes nothing); negative
    values are rejected with ValueError when the typed configuration is built and
    in the sweep helpers.
    """

    archive_max_files: int = DbMaintenanceConfig.archive_max_files
    archive_max_age_days: int = DbMaintenanceConfig.archive_max_age_days
    drill_artifact_max_files: int = DbMaintenanceConfig.drill_artifact_max_files
    drill_artifact_max_age_days: int = DbMaintenanceConfig.drill_artifact_max_age_days
    quarantine_max_files: int = DbMaintenanceConfig.quarantine_max_files
    quarantine_max_age_days: int = DbMaintenanceConfig.quarantine_max_age_days

    @classmethod
    def from_typed(cls, m: DbMaintenanceConfig) -> ArtifactRetentionConfig:
        """Project the artifact-retention fields of the injected typed configuration.

        Validation is not repeated here: `DbMaintenanceConfig.from_mapping()` is
        the single place the key-naming `ValueError` is raised (Plan rows 9 and 16).
        """
        return cls(
            archive_max_files=m.archive_max_files,
            archive_max_age_days=m.archive_max_age_days,
            drill_artifact_max_files=m.drill_artifact_max_files,
            drill_artifact_max_age_days=m.drill_artifact_max_age_days,
            quarantine_max_files=m.quarantine_max_files,
            quarantine_max_age_days=m.quarantine_max_age_days,
        )


# ── Artifact retention sweeps (purge_archive_artifacts) ────────────────────────

#: Stale drill/restore working files older than this many seconds are swept.
_STALE_WORK_FILE_MAX_AGE_SECONDS = 86400


def _sweep_age_then_count(
    candidates: Callable[[], list[Path]],
    *,
    max_age_days: int,
    age_key: str,
    max_files: int,
    files_key: str,
    min_keep: int,
    delete: Callable[[Path], None],
    noun: str,
    label: str,
) -> tuple[int, int]:
    """Apply the age rule, then the count rule; returns (age_deleted, count_deleted).

    `candidates` is called once per rule, so the count rule never sees a path the
    age rule deleted.
    """
    age_deleted = delete_by_age(candidates(), max_age_days, age_key, min_keep, delete)
    count_deleted = delete_beyond_limit(candidates(), max_files, files_key, delete)
    if age_deleted or count_deleted:
        logger.info(
            "Retention: removed %s %s older than %s days and %s beyond limit of %s (%s)",
            age_deleted,
            noun,
            max_age_days,
            count_deleted,
            max_files,
            label,
        )
    return age_deleted, count_deleted


def _sweep_rotation_archives(
    archive_dir: Path,
    db_path: Path,
    cfg: ArtifactRetentionConfig,
) -> tuple[int, int]:
    """Age-then-count sweep of one source database's rotation archives;
    returns (age_deleted, count_deleted).

    `{stem}_corrupt_*` names are excluded as a safety guard: corrupt archives
    live in the DB directory and belong to purge_corrupt_archives. The newest
    archive survives the age rule even when older than the age limit.
    """

    def candidates() -> list[Path]:
        return [
            path
            for path in archive_dir.glob(f"{db_path.stem}_*{db_path.suffix}")
            if not path.name.startswith(f"{db_path.stem}_corrupt_")
        ]

    return _sweep_age_then_count(
        candidates,
        max_age_days=cfg.archive_max_age_days,
        age_key="sqlite_archive_max_age_days",
        max_files=cfg.archive_max_files,
        files_key="sqlite_archive_max_files",
        min_keep=1,
        delete=Path.unlink,
        noun="archives",
        label=db_path.stem,
    )


def _sweep_drill_artifacts(
    drill_dir: Path,
    db_path: Path,
    cfg: ArtifactRetentionConfig,
) -> tuple[int, int]:
    """Age-then-count sweep of one domain's drill JSON audit artifacts in the
    drills directory; returns (age_deleted, count_deleted).

    The count rule protects the most-recent artifacts; the age rule has no
    min_keep guard here (maintainer decision: drill JSONs are pure history,
    unlike the archives and quarantine directories).
    """

    def candidates() -> list[Path]:
        return list(drill_dir.glob(f"{db_path.stem}_*.json"))

    return _sweep_age_then_count(
        candidates,
        max_age_days=cfg.drill_artifact_max_age_days,
        age_key="sqlite_drill_artifact_max_age_days",
        max_files=cfg.drill_artifact_max_files,
        files_key="sqlite_drill_artifact_max_files",
        min_keep=0,
        delete=Path.unlink,
        noun="drill artifacts",
        label=db_path.stem,
    )


def _sweep_quarantine_dirs(
    db_dir: Path,
    db_path: Path,
    cfg: ArtifactRetentionConfig,
) -> tuple[int, int]:
    """Age-then-count sweep of one source database's sidecar-quarantine
    directories; returns (age_deleted, count_deleted).

    Security guard: a directory is rmtree'd only when its full name matches
    `{stem}_sidecar_quarantine_{digits/underscores}` and it is a directory;
    anything else in the DB directory is untouched. The newest quarantine
    survives the age rule even when older than the age limit.
    """
    name_pattern = re.compile(
        rf"^{re.escape(db_path.stem)}_sidecar_quarantine_[0-9_]*$"
    )

    def candidates() -> list[Path]:
        return [
            path
            for path in db_dir.iterdir()
            if path.is_dir() and name_pattern.fullmatch(path.name)
        ]

    return _sweep_age_then_count(
        candidates,
        max_age_days=cfg.quarantine_max_age_days,
        age_key="sqlite_quarantine_max_age_days",
        max_files=cfg.quarantine_max_files,
        files_key="sqlite_quarantine_max_files",
        min_keep=1,
        delete=shutil.rmtree,
        noun="quarantine dirs",
        label=db_path.stem,
    )


def _sweep_stale_work_files(
    db_dir: Path,
    drill_dir: Path,
    db_path: Path,
) -> int:
    """Remove stale restore/drill working files older than
    _STALE_WORK_FILE_MAX_AGE_SECONDS; returns count removed.

    Backstop for crashed runs only: a completed drill unlinks its `_restored`
    copy itself, and `_stage_restore` consumes `.tmp_` files. Younger files
    belong to a possibly-running recovery and are never touched.
    """
    threshold = time.time() - _STALE_WORK_FILE_MAX_AGE_SECONDS
    candidates = list(db_dir.glob(f"{db_path.stem}.tmp_*{db_path.suffix}"))
    candidates += list(drill_dir.glob(f"*_restored{db_path.suffix}"))
    removed = 0
    for path in candidates:
        if path.stat().st_mtime < threshold:
            path.unlink()
            removed += 1
    if removed:
        logger.info(
            "Retention: removed %s stale work files older than %s seconds",
            removed,
            _STALE_WORK_FILE_MAX_AGE_SECONDS,
        )
    return removed


def purge_archive_artifacts(
    cfg: ArtifactRetentionConfig,
    db_config: DbConfig,
    maintenance: DbMaintenanceConfig,
    mode: MaintenanceMode = MaintenanceMode.STRICT,
) -> MaintenanceResult:
    """Sweep the non-corrupt artifact classes: rotation archives, drill JSON
    artifacts, sidecar-quarantine directories, and stale restore/drill working
    files (age-based then count-based, applied independently per source
    database, with the most-recent artifact never deleted by the count rule).

    In STRICT mode (default), raises on filesystem errors.
    In BEST_EFFORT mode, returns MaintenanceResult with partial counts on error.
    Negative-retention `ValueError`s raised by the sweep helpers propagate in
    both modes. The typed configuration, the database paths, and the archive
    directory are supplied by the caller that owns the configuration; this module
    reads no config file.
    """
    counts: dict[str, dict[str, int]] = {
        "archives": {"age_deleted": 0, "count_deleted": 0},
        "drill_artifacts": {"age_deleted": 0, "count_deleted": 0},
        "quarantine": {"age_deleted": 0, "count_deleted": 0},
        "stale_work": {"removed": 0},
    }

    try:
        archive_dir = Path(resolve_archive_dir(maintenance))
        drill_dir = archive_dir / "drills"
        for raw_path in (
            db_config.rag_db_path,
            db_config.session_db_path,
            db_config.workflow_db_path,
        ):
            db_path = Path(raw_path)
            age_deleted, count_deleted = _sweep_rotation_archives(
                archive_dir, db_path, cfg
            )
            counts["archives"]["age_deleted"] += age_deleted
            counts["archives"]["count_deleted"] += count_deleted

            age_deleted, count_deleted = _sweep_drill_artifacts(drill_dir, db_path, cfg)
            counts["drill_artifacts"]["age_deleted"] += age_deleted
            counts["drill_artifacts"]["count_deleted"] += count_deleted

            age_deleted, count_deleted = _sweep_quarantine_dirs(
                db_path.parent, db_path, cfg
            )
            counts["quarantine"]["age_deleted"] += age_deleted
            counts["quarantine"]["count_deleted"] += count_deleted

            counts["stale_work"]["removed"] += _sweep_stale_work_files(
                db_path.parent, drill_dir, db_path
            )

        return MaintenanceResult(
            success=True,
            action="purge_archive_artifacts",
            mode=mode,
            data=counts,
        )
    except OSError as e:
        return handle_maintenance_error(
            e,
            "purge_archive_artifacts",
            mode,
            extra_data=counts,
        )
