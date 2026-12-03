#!/usr/bin/env python3
"""scripts/shared/capacity_metrics.py — Shared capacity vocabulary for the SQLite stores.

One definition of the capacity vocabulary every layer reads: the metric names, the
severity levels, the severity-direction rule, the unit contract, `classify()`, and the
revalidation state tracker (REQ-001, REQ-002, REQ-008, REQ-009). `shared` is the only
layer every other layer may import (`rules/env.md` Architecture, `lint-imports`), so a
vocabulary read by `db`, `rag`, `mcp_servers`, `agent`, and `eventbus` must sit here;
precedent `scripts/shared/mcp_health_contract.py`.

Pure leaf: no I/O, no logging, no configuration read, no import from a layer module.
Measurements and the integrity condition are supplied by the caller, and thresholds come
from the caller's already-validated configuration. A value or a threshold of `None` is an
unconfigured metric and assigns no level.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

# Metric names. One quantity per metric: the filesystem-usage percentage is not a metric
# here because it measures the same quantity as `free_disk` with interleaved severities.
METRIC_DB_SIZE = "db_size"
METRIC_WAL_SIZE = "wal_size"
METRIC_FREE_DISK = "free_disk"
METRIC_GROWTH_RATE = "growth_rate"
METRIC_BACKUP_AGE = "backup_age"
METRIC_RETENTION_LAG = "retention_lag"
METRIC_INTEGRITY_STATE = "integrity_state"
CAPACITY_METRICS: frozenset[str] = frozenset(
    {
        METRIC_DB_SIZE,
        METRIC_WAL_SIZE,
        METRIC_FREE_DISK,
        METRIC_GROWTH_RATE,
        METRIC_BACKUP_AGE,
        METRIC_RETENTION_LAG,
        METRIC_INTEGRITY_STATE,
    }
)

# Canonical unit per metric, carried in the configuration key name as the unit suffix
# (`*_mb`, `*_seconds`, `*_days`), following the EventBus convention in
# `scripts/eventbus/config.py:109-117`.
METRIC_UNITS: dict[str, str] = {
    METRIC_DB_SIZE: "mb",
    METRIC_WAL_SIZE: "mb",
    METRIC_FREE_DISK: "mb",
    METRIC_GROWTH_RATE: "mb_per_hour",
    METRIC_BACKUP_AGE: "days",
    METRIC_RETENTION_LAG: "seconds",
    METRIC_INTEGRITY_STATE: "state",
}

# Unit normalization: a measured value is converted to the metric's canonical unit before
# it reaches `classify()`. A value is never compared across units.
UNIT_TO_CANONICAL: dict[str, dict[str, float]] = {
    "mb": {"b": 1.0 / (1024 * 1024), "kb": 1.0 / 1024, "mb": 1.0},
    "mb_per_hour": {
        "b_per_hour": 1.0 / (1024 * 1024),
        "kb_per_hour": 1.0 / 1024,
        "mb_per_hour": 1.0,
    },
    "days": {"seconds": 1.0 / 86400, "hours": 1.0 / 24, "days": 1.0},
    "seconds": {"seconds": 1.0, "hours": 3600.0, "days": 86400.0},
}

# Severity direction. High-water metrics worsen as the value rises, so warning sits below
# critical; free disk worsens as the value falls, so warning sits above critical. This is
# the direction documented for the existing EventBus keys in `config/eventbus.toml:58-75`.
HIGH_WATER = "high_water"
LOW_WATER = "low_water"
SEVERITY_DIRECTION: dict[str, str] = {
    METRIC_DB_SIZE: HIGH_WATER,
    METRIC_WAL_SIZE: HIGH_WATER,
    METRIC_FREE_DISK: LOW_WATER,
    METRIC_GROWTH_RATE: HIGH_WATER,
    METRIC_BACKUP_AGE: HIGH_WATER,
    METRIC_RETENTION_LAG: HIGH_WATER,
    METRIC_INTEGRITY_STATE: HIGH_WATER,
}

# Warning fraction used when the caller supplies only the critical threshold. This is the single
# definition; `shared.mcp_dedup_metrics.WARNING_FRACTION` is an alias of it, because the vocabulary
# is the leaf and cannot import the metrics module.
DEFAULT_WARNING_FRACTION = 0.8

# Revalidation: leaving `critical` needs this many consecutive normal samples plus one
# integrity confirmation (REQ-008).
REVALIDATION_SAMPLES = 2


class CapacityLevel(StrEnum):
    """Severity level for one store metric. Prints as the string the health body reports."""

    OK = "ok"
    WARNING = "warning"
    CRITICAL = "critical"


def direction_for(metric: str) -> str:
    """Return the severity direction the vocabulary assigns to `metric`.

    Raises ValueError for a metric outside the closed metric-name set.
    """
    if metric not in SEVERITY_DIRECTION:
        raise ValueError(f"unknown capacity metric: {metric}")
    return SEVERITY_DIRECTION[metric]


def normalize(
    metric: str, value: float | None, unit: str | None = None
) -> float | None:
    """Return `value` in the metric's canonical unit.

    `unit` is the unit the measurement arrived in; `None` means it is already canonical.
    `None` stays `None`: an unmeasured metric is not normalized into a value.
    Raises ValueError for an unknown metric or a unit incompatible with the metric.
    """
    if value is None:
        return None
    canonical = METRIC_UNITS.get(metric)
    if canonical is None:
        raise ValueError(f"unknown capacity metric: {metric}")
    if unit is None or unit == canonical:
        return float(value)
    conversions = UNIT_TO_CANONICAL.get(canonical)
    if conversions is None or unit not in conversions:
        raise ValueError(
            f"unit {unit!r} cannot be normalized to the {metric} unit {canonical!r}"
        )
    return float(value) * conversions[unit]


def classify(
    value: float | None,
    warning: float | None,
    critical: float | None,
    direction: str,
) -> CapacityLevel | None:
    """Classify one measured value against its thresholds.

    Stateless: the same input gives the same level in every layer. `None` value or `None`
    threshold assigns no level, which is what keeps an unconfigured metric from forcing
    `critical`.
    """
    if value is None or warning is None or critical is None:
        return None
    if direction == HIGH_WATER:
        if value >= critical:
            return CapacityLevel.CRITICAL
        if value >= warning:
            return CapacityLevel.WARNING
        return CapacityLevel.OK
    if value <= critical:
        return CapacityLevel.CRITICAL
    if value <= warning:
        return CapacityLevel.WARNING
    return CapacityLevel.OK


def check_pair_direction(metric: str, warning: float, critical: float) -> None:
    """Reject a configured pair that contradicts the metric's severity direction.

    The single definition of the rule every layer calls: `db.config`, the Agent field
    registry validator, and `mcp_servers.mdq` all reach it through this function, so a
    pair cannot be accepted by one layer and rejected by another (REQ-002).
    Raises ValueError naming the metric and both values.
    """
    direction = direction_for(metric)
    if direction == HIGH_WATER and warning > critical:
        raise ValueError(
            f"{metric} pair violates the severity direction: warning ({warning}) "
            f"must be below critical ({critical})"
        )
    if direction == LOW_WATER and warning < critical:
        raise ValueError(
            f"{metric} pair violates the severity direction: warning ({warning}) "
            f"must be above critical ({critical})"
        )


def warning_from_critical(critical: float | None) -> float | None:
    """Return the warning threshold the default fraction places below `critical`."""
    if critical is None:
        return None
    return critical * DEFAULT_WARNING_FRACTION


@dataclass
class _StoreState:
    """Revalidation state for one store: the level it reports and the sample counts."""

    level: CapacityLevel | None = None
    consecutive_normal: int = 0
    integrity_confirmed: bool = False


class RevalidationTracker:
    """Per-store revalidation state (REQ-008, REQ-009).

    Holds only counts and flags: no I/O, no measurement, no configuration read. The caller
    supplies each sample; the tracker decides whether a store may leave `critical`.
    """

    def __init__(self) -> None:
        self._state: dict[str, _StoreState] = {}

    def record(
        self, store: str, level: CapacityLevel | None, integrity_ok: bool
    ) -> CapacityLevel | None:
        """Record one sample for `store` and return the level it reports.

        An integrity failure reports `critical` at once, bypassing the sample counts.
        Leaving `critical` requires two consecutive normal samples plus one integrity
        confirmation, so a non-normal sample resets the count.
        """
        state = self._state.setdefault(store, _StoreState())
        if not integrity_ok:
            state.level = CapacityLevel.CRITICAL
            state.consecutive_normal = 0
            state.integrity_confirmed = False
            return state.level
        state.integrity_confirmed = True
        if state.level is CapacityLevel.CRITICAL:
            if level is CapacityLevel.OK:
                state.consecutive_normal += 1
            else:
                state.consecutive_normal = 0
            if (
                state.consecutive_normal >= REVALIDATION_SAMPLES
                and state.integrity_confirmed
            ):
                state.level = level
            return state.level
        state.level = level
        return state.level

    def level(self, store: str) -> CapacityLevel | None:
        """Return the level `store` currently reports, or `None` when nothing was recorded."""
        state = self._state.get(store)
        return state.level if state is not None else None

    def samples(self, store: str) -> int:
        """Return the consecutive normal samples recorded for `store`."""
        state = self._state.get(store)
        return 0 if state is None else state.consecutive_normal

    def stores(self) -> tuple[str, ...]:
        """Return the stores the tracker has recorded, in first-recorded order."""
        return tuple(self._state)
