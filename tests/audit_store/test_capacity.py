"""
tests/audit_store/test_capacity.py
Unit tests for audit_store/capacity.py, the capacity model of the Audit Writer.

Covers: each measure at its warning and critical boundary and just inside it, the worst
measure winning, an unreadable reading, the bounded window and its percentiles, and that
the latency and the counters decide no state (REQ-001, REQ-002; AC-2).
"""

from __future__ import annotations

from pathlib import Path

import pytest
from audit_store import capacity as mod
from shared.capacity_metrics import CapacityLevel

THRESHOLDS = mod.Thresholds(
    store_size_warning_mb=1024.0,
    store_size_critical_mb=4096.0,
    wal_size_warning_mb=64.0,
    wal_size_critical_mb=256.0,
    free_disk_warning_mb=4096.0,
    free_disk_critical_mb=1024.0,
)


# Values that classify every measure as healthy, so one measure is the only one tested.
HEALTHY = {"store_size_mb": 1.0, "wal_size_mb": 1.0, "free_disk_mb": 100000.0}


def _reading(**overrides: float | None) -> mod.Reading:
    """A reading with the reported fields at their neutral values."""
    values = dict(HEALTHY)
    values.update(overrides)
    return mod.Reading(
        store_size_mb=values["store_size_mb"],
        wal_size_mb=values["wal_size_mb"],
        free_disk_mb=values["free_disk_mb"],
        queue_depth=0,
        last_commit_time=None,
        p50_ms=None,
        p95_ms=None,
        p99_ms=None,
        timeout_count=0,
        busy_count=0,
    )


class TestBoundaries:
    @pytest.mark.parametrize(
        ("measure", "value", "expected"),
        [
            ("store_size_mb", 1024.0, CapacityLevel.WARNING),
            ("store_size_mb", 1023.0, CapacityLevel.OK),
            ("store_size_mb", 4096.0, CapacityLevel.CRITICAL),
            ("store_size_mb", 4095.0, CapacityLevel.WARNING),
            ("wal_size_mb", 64.0, CapacityLevel.WARNING),
            ("wal_size_mb", 63.0, CapacityLevel.OK),
            ("wal_size_mb", 256.0, CapacityLevel.CRITICAL),
            ("wal_size_mb", 255.0, CapacityLevel.WARNING),
            ("free_disk_mb", 4096.0, CapacityLevel.WARNING),
            ("free_disk_mb", 4097.0, CapacityLevel.OK),
            ("free_disk_mb", 1024.0, CapacityLevel.CRITICAL),
            ("free_disk_mb", 1025.0, CapacityLevel.WARNING),
        ],
    )
    def test_measure_classifies_at_its_boundary(
        self, measure: str, value: float, expected: CapacityLevel
    ) -> None:
        reading = _reading(**{measure: value})
        assert mod.classify(reading, THRESHOLDS).state == expected

    def test_reason_names_the_measure_and_the_value(self) -> None:
        decision = mod.classify(_reading(store_size_mb=4096.0), THRESHOLDS)
        assert decision.reasons == ("store_size=4096 critical",)

    def test_healthy_reading_carries_no_reason(self) -> None:
        decision = mod.classify(
            _reading(store_size_mb=1.0, wal_size_mb=1.0, free_disk_mb=100000.0),
            THRESHOLDS,
        )
        assert decision.state == CapacityLevel.OK
        assert decision.reasons == ()


class TestWorstMeasure:
    def test_the_worst_measure_wins(self) -> None:
        reading = _reading(
            store_size_mb=2000.0, wal_size_mb=300.0, free_disk_mb=100000.0
        )
        decision = mod.classify(reading, THRESHOLDS)
        assert decision.state == CapacityLevel.CRITICAL
        assert decision.reasons == ("wal_size=300 critical",)

    def test_ties_name_every_measure_that_reached_the_state(self) -> None:
        reading = _reading(
            store_size_mb=4096.0, wal_size_mb=256.0, free_disk_mb=100000.0
        )
        decision = mod.classify(reading, THRESHOLDS)
        assert decision.state == CapacityLevel.CRITICAL
        assert decision.reasons == ("store_size=4096 critical", "wal_size=256 critical")

    def test_an_unreadable_measure_is_critical_never_healthy(self) -> None:
        decision = mod.classify(_reading(store_size_mb=None), THRESHOLDS)
        assert decision.state == CapacityLevel.CRITICAL
        assert decision.reasons == ("store_size=unreadable critical",)

    def test_an_unreadable_free_disk_is_critical_never_ok(self) -> None:
        decision = mod.classify(_reading(free_disk_mb=None), THRESHOLDS)
        assert decision.state == CapacityLevel.CRITICAL
        assert decision.reasons == ("free_disk=unreadable critical",)

    def test_the_state_is_a_shared_capacity_level(self) -> None:
        decision = mod.classify(_reading(), THRESHOLDS)
        assert isinstance(decision.state, CapacityLevel)

    def test_latency_and_counts_change_no_state(self) -> None:
        window = mod.Window()
        for value in (10.0, 20.0, 30.0):
            window.add(value)
        window.count_timeout()
        window.count_busy()
        reading = mod.Reading(
            store_size_mb=1.0,
            wal_size_mb=1.0,
            free_disk_mb=100000.0,
            queue_depth=3,
            last_commit_time=1000.0,
            p50_ms=20.0,
            p95_ms=30.0,
            p99_ms=30.0,
            timeout_count=window.timeout_count,
            busy_count=window.busy_count,
        )
        assert mod.classify(reading, THRESHOLDS).state == CapacityLevel.OK


class TestWindow:
    def test_empty_window_reports_no_percentile(self) -> None:
        window = mod.Window()
        assert window.percentiles() == {"p50": None, "p95": None, "p99": None}

    def test_window_stays_bounded_at_256(self) -> None:
        window = mod.Window()
        for index in range(257):
            window.add(float(index))
        assert window.size == mod.WINDOW_MAX_ENTRIES
        # The oldest entry is dropped, so the window holds the last 256 values.
        assert window.percentiles() == {"p50": 128.0, "p95": 244.0, "p99": 254.0}

    def test_percentiles_are_nearest_rank_of_the_sorted_window(self) -> None:
        window = mod.Window()
        for value in (30.0, 10.0, 20.0):
            window.add(value)
        assert window.percentiles() == {"p50": 20.0, "p95": 30.0, "p99": 30.0}

    def test_counters_are_reported(self) -> None:
        window = mod.Window()
        window.count_timeout()
        window.count_busy()
        window.count_busy()
        assert (window.timeout_count, window.busy_count) == (1, 2)


class TestSample:
    def test_sizes_are_normalized_to_mb_before_classification(
        self, tmp_path: Path
    ) -> None:
        store = tmp_path / "audit.sqlite"
        store.write_bytes(b"\0" * (1024 * 1024 + 1024))
        reading = mod.sample(store)
        assert reading.store_size_mb == pytest.approx(1025 / 1024)
        assert reading.wal_size_mb is None

    def test_free_disk_is_reported_in_mb(self, tmp_path: Path) -> None:
        reading = mod.sample(tmp_path / "absent.sqlite", data_dir=tmp_path)
        assert reading.free_disk_mb is not None
        assert reading.free_disk_mb > 0.0

    def test_missing_store_yields_no_measurement(self, tmp_path: Path) -> None:
        reading = mod.sample(tmp_path / "absent.sqlite", data_dir=tmp_path)
        assert reading.store_size_mb is None
        assert mod.classify(reading, THRESHOLDS).state == CapacityLevel.CRITICAL

    def test_sidecar_and_caller_values_reach_the_reading(self, tmp_path: Path) -> None:
        store = tmp_path / "audit.sqlite"
        store.write_bytes(b"\0")
        store.with_suffix(".sqlite-wal").write_bytes(b"\0" * (2 * 1024 * 1024))
        window = mod.Window()
        window.add(5.0)
        window.count_busy()
        reading = mod.sample(
            store,
            data_dir=tmp_path,
            queue_depth=2,
            last_commit_time=1000.0,
            window=window,
        )
        assert reading.wal_size_mb == pytest.approx(2.0)
        assert (reading.queue_depth, reading.last_commit_time) == (2, 1000.0)
        assert reading.busy_count == 1
        assert reading.p50_ms == 5.0
