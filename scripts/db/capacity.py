#!/usr/bin/env python3
"""scripts/db/capacity.py — capacity measurement and classification for the stores reachable through the DB layer.

This module reads no configuration file: the thresholds and the store paths come
from the typed configuration supplied by the owning process.
"""

import shutil
import time
from dataclasses import dataclass
from pathlib import Path

from shared.capacity_metrics import (
    METRIC_BACKUP_AGE,
    METRIC_DB_SIZE,
    METRIC_FREE_DISK,
    METRIC_GROWTH_RATE,
    METRIC_WAL_SIZE,
    CapacityLevel,
    RevalidationTracker,
    classify,
    direction_for,
)

from db.config import (
    CAPACITY_STORE_PATH_KEYS,
    CAPACITY_THRESHOLD_PAIRS,
    CapacityThresholds,
    DbConfig,
)
from db.recovery import run_integrity_check
from db.recovery_classification import DbCondition

# ── Capacity measurement ────────────────────────────────────────────────────────

# Metric to the field that carries its measured value. A metric the collector cannot measure
# (retention lag: no producer in this change) has no entry, so a configured pair for it is
# read and validated and never compared with a measurement.
_MEASURED_FIELDS: dict[str, str] = {
    METRIC_DB_SIZE: "db_size_mb",
    METRIC_WAL_SIZE: "wal_size_mb",
    METRIC_FREE_DISK: "free_disk_mb",
    METRIC_GROWTH_RATE: "growth_rate_mb_per_hour",
    METRIC_BACKUP_AGE: "backup_age_days",
}

# Bytes per MB, the canonical unit of the size metrics.
_BYTES_PER_MB = 1024 * 1024
_SECONDS_PER_HOUR = 3600.0


@dataclass(frozen=True)
class StoreMeasurement:
    """One measurement pass for a store, each value in the metric's canonical unit.

    `None` means the metric was not measured, so it contributes no level. `integrity_ok` is the
    condition the existing integrity check reported for the store.
    """

    store: str
    db_size_mb: float | None = None
    wal_size_mb: float | None = None
    free_disk_mb: float | None = None
    growth_rate_mb_per_hour: float | None = None
    backup_age_days: float | None = None
    integrity_ok: bool = True

    def value_for(self, metric: str) -> float | None:
        """Return the measured value for `metric`, or None when it is not measurable here."""
        field_name = _MEASURED_FIELDS.get(metric)
        if field_name is None:
            return None
        value: float | None = getattr(self, field_name)
        return value

    def worst_level(self, thresholds: CapacityThresholds) -> CapacityLevel | None:
        """Return the most severe level the measurement classifies to across its metrics.

        Classification is the shared rule, not a copy of it (REQ-001), so the same input gives
        the same level in every layer. A metric contributes only when it is both measured and
        configured, so a store whose every metric is unconfigured reports no level, while a
        store with configured pairs reports `ok` when nothing crosses a threshold.
        """
        contributed: list[CapacityLevel] = []
        for metric, warning_field, critical_field in CAPACITY_THRESHOLD_PAIRS:
            value = self.value_for(metric)
            warning = getattr(thresholds, warning_field)
            critical = getattr(thresholds, critical_field)
            if value is None or warning is None or critical is None:
                continue
            level = classify(value, warning, critical, direction_for(metric))
            if level is None:
                continue
            if level is CapacityLevel.CRITICAL:
                return CapacityLevel.CRITICAL
            contributed.append(level)
        if not contributed:
            return None
        if CapacityLevel.WARNING in contributed:
            return CapacityLevel.WARNING
        return CapacityLevel.OK


class CapacityCollector:
    """Measurement point for the stores reachable through the DB layer (REQ-001, REQ-008).

    Holds only in-process state: the previous size sample per store that the growth metric
    needs, and the revalidation tracker it feeds. Nothing is persisted, and this module still
    reads no configuration file: the thresholds and the store paths come from the typed
    configuration the owning process supplies.
    """

    def __init__(
        self,
        db_cfg: DbConfig,
        thresholds: CapacityThresholds,
        tracker: RevalidationTracker | None = None,
    ) -> None:
        self._db_cfg = db_cfg
        self._thresholds = thresholds
        self._tracker = tracker if tracker is not None else RevalidationTracker()
        # store -> (size in MB, monotonic sample time), the previous growth sample.
        self._previous_sample: dict[str, tuple[float, float]] = {}

    @property
    def tracker(self) -> RevalidationTracker:
        """Return the revalidation tracker the collector feeds."""
        return self._tracker

    def measure_store(self, store: str, db_path: Path) -> StoreMeasurement:
        """Measure one store and return the values in the canonical unit of each metric.

        A missing file yields no size, so an absent store is not measured as zero. Integrity is
        the existing `run_integrity_check()` owner, not a second check. Backup age stays None:
        no verified-backup producer exists, so the collector does not fabricate a value
        (REQ-006).
        """
        db_size_mb = (
            db_path.stat().st_size / _BYTES_PER_MB if db_path.exists() else None
        )
        wal_path = Path(f"{db_path}-wal")
        wal_size_mb = (
            wal_path.stat().st_size / _BYTES_PER_MB if wal_path.exists() else None
        )

        parent = db_path.parent
        free_disk_mb = (
            shutil.disk_usage(parent).free / _BYTES_PER_MB if parent.exists() else None
        )

        growth_rate: float | None = None
        now = time.monotonic()
        if db_size_mb is not None:
            previous = self._previous_sample.get(store)
            if previous is not None:
                elapsed_hours = (now - previous[1]) / _SECONDS_PER_HOUR
                if elapsed_hours > 0:
                    growth_rate = (db_size_mb - previous[0]) / elapsed_hours
            self._previous_sample[store] = (db_size_mb, now)

        condition, _ = run_integrity_check(db_path, store)

        return StoreMeasurement(
            store=store,
            db_size_mb=db_size_mb,
            wal_size_mb=wal_size_mb,
            free_disk_mb=free_disk_mb,
            growth_rate_mb_per_hour=growth_rate,
            backup_age_days=None,
            integrity_ok=condition is DbCondition.HEALTHY,
        )

    def collect(self) -> dict[str, CapacityLevel | None]:
        """Measure, classify, and feed the tracker for every store this process can reach.

        Returns the level each store reports after revalidation, in the order of the
        store-to-path map. A store whose path field the typed configuration does not carry is
        skipped, which is why `mcp_dedup` and `mdq` are measured by their own processes.
        """
        levels: dict[str, CapacityLevel | None] = {}
        for store, key in CAPACITY_STORE_PATH_KEYS.items():
            path_value = getattr(self._db_cfg, key, None)
            if path_value is None:
                continue
            measurement = self.measure_store(store, Path(path_value))
            levels[store] = self._tracker.record(
                store,
                measurement.worst_level(self._thresholds),
                measurement.integrity_ok,
            )
        return levels
