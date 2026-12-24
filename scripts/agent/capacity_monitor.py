"""scripts/agent/capacity_monitor.py — Agent-side capacity monitor: owns the collector, the tracker, the owned-store filter,
the freshness-gated refresh, and the startup level-report text (REQ-006, REQ-008).

The Agent owns session.sqlite and workflow.sqlite only. Sampling runs at startup and
re-measures only when the last sample is older than the freshness window, so a write
gate never waits on I/O: `RevalidationTracker.level` carries the last recorded level.
Report-only: a measurement failure never propagates out of `refresh`; nothing is
recorded and the last level is kept.

Dependency direction: agent → db
Import from here:  from agent.capacity_monitor import CapacityMonitor
"""

from __future__ import annotations

import time
from collections.abc import Callable
from pathlib import Path

from db.capacity import CapacityCollector
from db.config import CAPACITY_STORE_PATH_KEYS, CapacityThresholds, DbConfig
from shared.capacity_metrics import CapacityLevel, RevalidationTracker
from shared.logger import AGENT_LOG_PATH, Logger

logger = Logger(__name__, AGENT_LOG_PATH)

# Decision D1: the re-measure freshness window in seconds. A gate reads the level the
# tracker already carries; it never triggers a sample itself.
_FRESHNESS_WINDOW_SECONDS = 300.0

# Decision D2: the stores the Agent process owns. `DbConfig` also carries
# `rag_db_path`, but the RAG store is owned by the ingester process and is never
# measured here.
_OWNED_STORES: tuple[str, ...] = ("session", "workflow")


class CapacityMonitor:
    """Monitor for exactly the stores this process owns.

    Built once at startup and carried on the Agent context. Gates read `level`,
    which never measures; only `refresh` performs I/O, and only when a store has
    no sample yet or its last sample is older than the freshness window.
    """

    def __init__(
        self, db_cfg: DbConfig, thresholds: Callable[[], CapacityThresholds]
    ) -> None:
        """`thresholds` is read on every refresh, so /reload changes apply."""
        self._db_cfg = db_cfg
        self._thresholds_source = thresholds
        self._thresholds = thresholds()
        self._collector = CapacityCollector(db_cfg, self._thresholds)
        # store -> monotonic time of the last measurement attempt (freshness gate).
        self._last_sample: dict[str, float] = {}

    @property
    def tracker(self) -> RevalidationTracker:
        """Return the tracker the write gates consult (it travels with the collector)."""
        return self._collector.tracker

    def refresh(self) -> None:
        """Measure each owned store when unmeasured or past the freshness window.

        Report-only: a measurement failure keeps the last recorded level, records
        nothing, and still ages the sample so a later gate call does not re-measure
        inside the same window.
        """
        now = time.monotonic()
        thresholds = self._thresholds_source()
        if thresholds != self._thresholds:
            # Reclassify now instead of after the freshness window.
            self._thresholds = thresholds
            self._last_sample.clear()
        for store in _OWNED_STORES:
            path_value = getattr(self._db_cfg, CAPACITY_STORE_PATH_KEYS[store], None)
            if path_value is None:
                continue
            last = self._last_sample.get(store)
            if last is not None and now - last <= _FRESHNESS_WINDOW_SECONDS:
                continue
            self._last_sample[store] = now
            try:
                measurement = self._collector.measure_store(store, Path(path_value))
            except Exception:  # noqa: BLE001 — sampling must never raise into a gate path; keep the last level and record nothing
                logger.warning("capacity refresh failed for store %s", store)
                continue
            self._collector.tracker.record(
                store,
                measurement.worst_level(self._thresholds),
                measurement.integrity_ok,
            )

    def level(self, store: str) -> CapacityLevel | None:
        """Return the recorded level for `store`; never measures (gate-path read)."""
        return self.tracker.level(store)

    def report_lines(self) -> list[str]:
        """Startup-report lines naming each owned store with its recorded level (REQ-008).

        An unrecorded level is stated as `unrecorded`: a silent absence would look
        like activation.
        """
        lines: list[str] = []
        for store in _OWNED_STORES:
            level = self.tracker.level(store)
            level_text = level.name.lower() if level is not None else "unrecorded"
            lines.append(f"capacity {store}: {level_text}")
        return lines
