#!/usr/bin/env python3
"""scripts/mcp_servers/mdq/mdq_capacity.py — mdq-side capacity sampler: owns the collector, the tracker, the `mdq.sqlite` measurement, and the freshness-gated refresh (REQ-011).

The mdq process owns mdq.sqlite only. `refresh` measures it when there is no sample
yet or the last sample is older than the freshness window; the write gates and the
health body read `tracker.level`, which never measures. Report-only: a measurement
failure never propagates out of `refresh`, records nothing, and keeps the last level.

Decision D3: `mdq` has no `DbConfig`-shaped typed config, so the thresholds come
from `StartupConfig.values` via `db.config.build_capacity_thresholds()` and the
measurement reuses `db.maintenance.CapacityCollector.measure_store` /
`StoreMeasurement.worst_level` directly; `collect()` is never called here.

Dependency direction: mdq -> db, mdq -> mcp_servers.mdq (same package)
Import from here:  from mcp_servers.mdq.mdq_capacity import MdqCapacitySampler
"""

from __future__ import annotations

import logging
import time
from pathlib import Path

from db.config import DbConfig, build_capacity_thresholds
from db.maintenance import CapacityCollector
from shared.capacity_metrics import RevalidationTracker

from mcp_servers.mdq.startup_config import StartupConfig

logger = logging.getLogger(__name__)

# Tracker key for the mdq store, the `mdq` key of `CAPACITY_STORE_PATH_KEYS`
# (`scripts/db/config.py`). `health_check.py` and `mdq_service.py` name the same key.
MDQ_STORE_KEY = "mdq"

# Decision D1 (mirrored from the Agent monitor): the re-measure freshness window in
# seconds. A gate or health read never triggers a sample itself.
_FRESHNESS_WINDOW_SECONDS = 300.0


class MdqCapacitySampler:
    """Sampler for the one store this process owns (`mdq`, REQ-011).

    Built once at server startup. `refresh` performs the I/O and only when
    unmeasured or past the window; `tracker` carries the last recorded level for
    the write gates and the `/health` body.
    """

    def __init__(self, cfg: StartupConfig) -> None:
        self._db_path = Path(cfg.db_path)
        self._thresholds = build_capacity_thresholds(cfg.values)
        # `CapacityCollector`'s constructor requires a `DbConfig` instance, but
        # `measure_store` reads only its `db_path` argument and its internal
        # growth-sample state (`scripts/db/maintenance.py:718-759`). The required
        # fields carry the mdq store path so validation passes and no platform
        # store path is ever read; `collect()` is never called here.
        db_cfg = DbConfig(
            rag_db_path=cfg.db_path,
            session_db_path=cfg.db_path,
            workflow_db_path=cfg.db_path,
        )
        self._collector = CapacityCollector(db_cfg, self._thresholds)
        # Monotonic time of the last measurement attempt (freshness gate).
        self._last_sample: float | None = None

    @property
    def tracker(self) -> RevalidationTracker:
        """Return the tracker the write gates and the health body consult."""
        return self._collector.tracker

    def refresh(self) -> None:
        """Measure `mdq` when unmeasured or past the freshness window.

        Report-only: a measurement failure keeps the last recorded level, records
        nothing, and still ages the sample so a later read does not re-measure
        inside the same window.
        """
        now = time.monotonic()
        if (
            self._last_sample is not None
            and now - self._last_sample <= _FRESHNESS_WINDOW_SECONDS
        ):
            return
        self._last_sample = now
        try:
            measurement = self._collector.measure_store(MDQ_STORE_KEY, self._db_path)
        except Exception:  # noqa: BLE001 — sampling must never raise into a gate or health path; keep the last level and record nothing
            logger.warning("capacity refresh failed for store %s", MDQ_STORE_KEY)
            return
        self._collector.tracker.record(
            MDQ_STORE_KEY,
            measurement.worst_level(self._thresholds),
            measurement.integrity_ok,
        )
