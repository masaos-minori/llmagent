"""scripts/audit_store/capacity.py — Capacity model of the Audit Writer process.

The pure core of the capacity policy the Plan freezes for this store: one reading, the
configured thresholds, and the classification into `healthy`, `degraded` and `critical`
with the reasons that decided it. `classify` takes values and returns the decision, so
the boundary tests call it directly; the file and filesystem reads live in `sample`,
which is the only I/O here. The server row owns the sampling task, the counters and the
reply shape.

The state names and the severity direction are this store's own and diverge from the
canonical vocabulary owned by `scripts/shared/capacity_metrics.py`, which is an open owner
decision recorded in the Plan's Blocker Log; the unit for a size reading is MB, the
canonical unit, so `sample` converts the byte readings before classification.

Plan `auditops002`, REQ-001 and REQ-002.
"""

from __future__ import annotations

import math
import shutil
from dataclasses import dataclass
from pathlib import Path

STATE_HEALTHY = "healthy"
STATE_DEGRADED = "degraded"
STATE_CRITICAL = "critical"

MEASURE_STORE_SIZE = "store_size"
MEASURE_WAL_SIZE = "wal_size"
MEASURE_FREE_DISK = "free_disk"

# Measures listed in classification order, the order the reasons are reported in.
MEASURES = (MEASURE_STORE_SIZE, MEASURE_WAL_SIZE, MEASURE_FREE_DISK)

# Severity direction. A size worsens as the value rises, so warning sits below critical;
# free space worsens as the value falls, so warning sits above critical.
HIGH_WATER = "high_water"
LOW_WATER = "low_water"
SEVERITY_DIRECTION: dict[str, str] = {
    MEASURE_STORE_SIZE: HIGH_WATER,
    MEASURE_WAL_SIZE: HIGH_WATER,
    MEASURE_FREE_DISK: LOW_WATER,
}

WINDOW_MAX_ENTRIES = 256
PERCENTILES = (("p50", 0.50), ("p95", 0.95), ("p99", 0.99))

BYTES_PER_MB = 1024 * 1024

_RANK = {STATE_HEALTHY: 0, STATE_DEGRADED: 1, STATE_CRITICAL: 2}
_UNREADABLE = "unreadable"


@dataclass(frozen=True)
class Thresholds:
    """Approved warning and critical values for each measure, in the configured unit."""

    store_size_warning_mb: float
    store_size_critical_mb: float
    wal_size_warning_mb: float
    wal_size_critical_mb: float
    free_disk_warning_percent: float
    free_disk_critical_percent: float

    def measures(self) -> dict[str, tuple[float, float]]:
        """The warning and critical pair of each measure, keyed by measure name."""
        return {
            MEASURE_STORE_SIZE: (
                self.store_size_warning_mb,
                self.store_size_critical_mb,
            ),
            MEASURE_WAL_SIZE: (self.wal_size_warning_mb, self.wal_size_critical_mb),
            MEASURE_FREE_DISK: (
                self.free_disk_warning_percent,
                self.free_disk_critical_percent,
            ),
        }


@dataclass(frozen=True)
class Reading:
    """One sample of the store. A measure the sample could not take is None."""

    store_size_mb: float | None
    wal_size_mb: float | None
    free_disk_percent: float | None
    queue_depth: int | None
    last_commit_time: float | None
    p50_ms: float | None
    p95_ms: float | None
    p99_ms: float | None
    timeout_count: int
    busy_count: int

    def measures(self) -> dict[str, float | None]:
        """The measures `classify` uses, keyed by measure name.

        The latency and the counters are reported but decide no state, so they are not
        here (REQ-002).
        """
        return {
            MEASURE_STORE_SIZE: self.store_size_mb,
            MEASURE_WAL_SIZE: self.wal_size_mb,
            MEASURE_FREE_DISK: self.free_disk_percent,
        }


@dataclass(frozen=True)
class Decision:
    """The state a reading reaches and the reasons that decided it."""

    state: str
    reasons: tuple[str, ...]


class Window:
    """Bounded latency window with the timeout and busy counters."""

    def __init__(self, max_entries: int = WINDOW_MAX_ENTRIES) -> None:
        self._values: list[float] = []
        self._max_entries = max_entries
        self._timeout_count = 0
        self._busy_count = 0

    def add(self, latency_ms: float) -> None:
        """Record one write latency and keep the window bounded."""
        self._values.append(latency_ms)
        if len(self._values) > self._max_entries:
            del self._values[: len(self._values) - self._max_entries]

    def count_timeout(self) -> None:
        """Count one request that timed out."""
        self._timeout_count += 1

    def count_busy(self) -> None:
        """Count one request refused because the queue was full."""
        self._busy_count += 1

    @property
    def timeout_count(self) -> int:
        return self._timeout_count

    @property
    def busy_count(self) -> int:
        return self._busy_count

    @property
    def size(self) -> int:
        return len(self._values)

    def percentiles(self) -> dict[str, float | None]:
        """p50, p95 and p99 from the sorted copy; an empty window answers None."""
        if not self._values:
            return {name: None for name, _ in PERCENTILES}
        ordered = sorted(self._values)
        return {
            name: ordered[_nearest_rank(len(ordered), fraction)]
            for name, fraction in PERCENTILES
        }


def _nearest_rank(count: int, fraction: float) -> int:
    """Index of the nearest-rank percentile in a sorted window."""
    return max(1, math.ceil(fraction * count)) - 1


def _level(measure: str, value: float | None, warning: float, critical: float) -> str:
    """State one measure reaches; an unreadable measure is never healthy."""
    if value is None:
        return STATE_CRITICAL
    if SEVERITY_DIRECTION[measure] == HIGH_WATER:
        if value >= critical:
            return STATE_CRITICAL
        if value >= warning:
            return STATE_DEGRADED
    else:
        if value <= critical:
            return STATE_CRITICAL
        if value <= warning:
            return STATE_DEGRADED
    return STATE_HEALTHY


def _reason(measure: str, value: float | None, state: str) -> str:
    """Reason naming the measure and the value that decided it."""
    shown = _UNREADABLE if value is None else f"{value:g}"
    return f"{measure}={shown} {state}"


def classify(reading: Reading, thresholds: Thresholds) -> Decision:
    """Classify one reading; the worst contributing measure decides the state (REQ-002)."""
    values = reading.measures()
    limits = thresholds.measures()
    decided = {
        measure: _level(
            measure, values[measure], limits[measure][0], limits[measure][1]
        )
        for measure in MEASURES
    }
    worst = max(decided.values(), key=lambda state: _RANK[state])
    reasons = tuple(
        _reason(measure, values[measure], state)
        for measure, state in ((measure, decided[measure]) for measure in MEASURES)
        if _RANK[state] == _RANK[worst] and _RANK[state] > _RANK[STATE_HEALTHY]
    )
    return Decision(state=worst, reasons=reasons)


def _size_mb(path: Path) -> float | None:
    """Size of one file in MB, or None when it cannot be read."""
    try:
        return path.stat().st_size / BYTES_PER_MB
    except OSError:
        return None


def _free_percent(directory: Path) -> float | None:
    """Free space as a percentage of the filesystem holding the directory."""
    try:
        usage = shutil.disk_usage(directory)
    except OSError:
        return None
    if usage.total <= 0:
        return None
    return usage.free / usage.total * 100.0


def sample(
    store_path: str | Path,
    *,
    data_dir: str | Path | None = None,
    queue_depth: int | None = None,
    last_commit_time: float | None = None,
    window: Window | None = None,
) -> Reading:
    """Take one reading: the store file, its `-wal` sidecar, and the filesystem.

    Sizes are converted to MB so the reading is comparable with the configured thresholds
    in the same unit. The queue depth, the last commit time and the window percentiles are
    supplied by the caller because the server owns them.
    """
    store = Path(store_path)
    directory = Path(data_dir) if data_dir is not None else store.parent
    percentiles = (
        window.percentiles()
        if window is not None
        else {name: None for name, _ in PERCENTILES}
    )
    return Reading(
        store_size_mb=_size_mb(store),
        wal_size_mb=_size_mb(Path(f"{store}-wal")),
        free_disk_percent=_free_percent(directory),
        queue_depth=queue_depth,
        last_commit_time=last_commit_time,
        p50_ms=percentiles["p50"],
        p95_ms=percentiles["p95"],
        p99_ms=percentiles["p99"],
        timeout_count=window.timeout_count if window is not None else 0,
        busy_count=window.busy_count if window is not None else 0,
    )
