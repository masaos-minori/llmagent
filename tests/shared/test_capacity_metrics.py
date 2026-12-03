"""tests/shared/test_capacity_metrics.py
Contract tests for the shared capacity vocabulary: the closed metric-name set, the
severity-direction rule in both directions, `classify()`, unit normalization, the
two-consecutive-samples revalidation rule, and an unconfigured metric that assigns no
level.

Requirement source: REQ-001 (single vocabulary owner), REQ-002 (unit contract),
REQ-008 (revalidation), REQ-009 (integrity failure is critical), from
plans/done/20261203-155954_amem006_sqlite-capacity-policies.md.
"""

from __future__ import annotations

import pytest
from shared.capacity_metrics import (
    CAPACITY_METRICS,
    DEFAULT_WARNING_FRACTION,
    HIGH_WATER,
    LOW_WATER,
    METRIC_BACKUP_AGE,
    METRIC_DB_SIZE,
    METRIC_FREE_DISK,
    METRIC_GROWTH_RATE,
    METRIC_INTEGRITY_STATE,
    METRIC_RETENTION_LAG,
    METRIC_UNITS,
    METRIC_WAL_SIZE,
    REVALIDATION_SAMPLES,
    CapacityLevel,
    RevalidationTracker,
    check_pair_direction,
    classify,
    direction_for,
    normalize,
    warning_from_critical,
)

pytestmark = pytest.mark.contract


class TestMetricNames:
    """The vocabulary is a closed set with one canonical unit per metric."""

    def test_metric_set_is_closed(self) -> None:
        assert CAPACITY_METRICS == {
            METRIC_DB_SIZE,
            METRIC_WAL_SIZE,
            METRIC_FREE_DISK,
            METRIC_GROWTH_RATE,
            METRIC_BACKUP_AGE,
            METRIC_RETENTION_LAG,
            METRIC_INTEGRITY_STATE,
        }

    def test_no_filesystem_usage_percentage_metric(self) -> None:
        # The Issue's usage percentage measures the same quantity as free disk with
        # interleaved severities, so it is not part of the vocabulary.
        assert not any("usage" in metric for metric in CAPACITY_METRICS)

    def test_free_disk_is_measured_in_mb_only(self) -> None:
        assert METRIC_UNITS[METRIC_FREE_DISK] == "mb"

    def test_unknown_metric_is_rejected(self) -> None:
        with pytest.raises(ValueError):
            direction_for("filesystem_usage_percent")


class TestDirectionRule:
    """High-water metrics warn below critical; free disk warns above critical."""

    def test_high_water_metric_warns_below_critical(self) -> None:
        assert direction_for(METRIC_WAL_SIZE) == HIGH_WATER
        assert (
            classify(64.0, 64.0, 256.0, direction_for(METRIC_WAL_SIZE))
            is CapacityLevel.WARNING
        )

    def test_free_disk_warns_above_critical(self) -> None:
        assert direction_for(METRIC_FREE_DISK) == LOW_WATER
        # Less free space is worse: warning sits above critical.
        assert classify(128.0, 512.0, 128.0, direction_for(METRIC_FREE_DISK)) is (
            CapacityLevel.CRITICAL
        )
        assert classify(400.0, 512.0, 128.0, direction_for(METRIC_FREE_DISK)) is (
            CapacityLevel.WARNING
        )
        assert (
            classify(600.0, 512.0, 128.0, direction_for(METRIC_FREE_DISK))
            is CapacityLevel.OK
        )

    def test_direction_violation_is_a_provable_outcome(self) -> None:
        # A high-water pair written with warning above critical is the violation the
        # direction rule defines. Read with the metric's direction, the warning band is
        # unreachable: a value that should warn reports critical, so the caller must
        # reject the pair before classification.
        violated = classify(100.0, 200.0, 100.0, direction_for(METRIC_WAL_SIZE))
        assert violated is CapacityLevel.CRITICAL
        correct = classify(100.0, 100.0, 200.0, direction_for(METRIC_WAL_SIZE))
        assert correct is CapacityLevel.WARNING

    def test_check_pair_direction_rejects_a_violated_pair(self) -> None:
        # INV-23 (SHARED-006): the direction rule has one definition, so a violated pair is
        # rejected by every layer that reads it rather than classified by one and rejected
        # by another.
        check_pair_direction(METRIC_WAL_SIZE, 100.0, 200.0)
        check_pair_direction(METRIC_FREE_DISK, 512.0, 128.0)
        with pytest.raises(ValueError, match="severity direction"):
            check_pair_direction(METRIC_WAL_SIZE, 200.0, 100.0)
        with pytest.raises(ValueError, match="severity direction"):
            check_pair_direction(METRIC_FREE_DISK, 128.0, 512.0)


class TestClassification:
    """`classify()` is stateless and refuses to invent a level for an unconfigured metric."""

    def test_threshold_none_assigns_no_level(self) -> None:
        assert classify(10.0, None, None, HIGH_WATER) is None

    def test_value_none_assigns_no_level(self) -> None:
        assert classify(None, 64.0, 256.0, HIGH_WATER) is None

    def test_same_input_gives_same_level(self) -> None:
        first = classify(200.0, 64.0, 256.0, HIGH_WATER)
        second = classify(200.0, 64.0, 256.0, HIGH_WATER)
        assert first == second is CapacityLevel.WARNING
        assert classify(300.0, 64.0, 256.0, HIGH_WATER) is CapacityLevel.CRITICAL

    def test_levels_print_as_the_strings_the_health_body_reports(self) -> None:
        assert CapacityLevel.OK == "ok"
        assert CapacityLevel.WARNING == "warning"
        assert CapacityLevel.CRITICAL == "critical"

    def test_default_warning_fraction_matches_the_dedup_report(self) -> None:
        assert DEFAULT_WARNING_FRACTION == 0.8
        assert warning_from_critical(100.0) == pytest.approx(80.0)
        assert warning_from_critical(None) is None


class TestUnitNormalization:
    """A measurement is normalized to the metric's canonical unit before classification."""

    def test_bytes_are_normalized_to_mb(self) -> None:
        assert normalize(METRIC_DB_SIZE, 1024 * 1024, "b") == pytest.approx(1.0)
        assert normalize(METRIC_WAL_SIZE, 1024, "kb") == pytest.approx(1.0)

    def test_missing_unit_is_already_canonical(self) -> None:
        assert normalize(METRIC_FREE_DISK, 128.0, None) == 128.0

    def test_none_stays_none(self) -> None:
        assert normalize(METRIC_BACKUP_AGE, None, "days") is None

    def test_incompatible_unit_is_rejected(self) -> None:
        with pytest.raises(ValueError):
            normalize(METRIC_FREE_DISK, 1.0, "days")

    def test_retention_lag_seconds_and_growth_rate_are_one_quantity(self) -> None:
        assert normalize(METRIC_RETENTION_LAG, 2.0, "hours") == pytest.approx(7200.0)
        assert normalize(METRIC_GROWTH_RATE, 2048, "kb_per_hour") == pytest.approx(2.0)


class TestRevalidationTracker:
    """Leaving `critical` needs two consecutive normal samples plus an integrity check."""

    def test_integrity_failure_is_critical_at_once(self) -> None:
        tracker = RevalidationTracker()
        tracker.record("session.sqlite", CapacityLevel.OK, True)
        assert tracker.level("session.sqlite") is CapacityLevel.OK
        assert (
            tracker.record("session.sqlite", CapacityLevel.OK, False)
            is CapacityLevel.CRITICAL
        )
        assert tracker.samples("session.sqlite") == 0

    def test_leaving_critical_needs_two_consecutive_normal_samples(self) -> None:
        tracker = RevalidationTracker()
        assert tracker.record("session.sqlite", CapacityLevel.CRITICAL, True) is (
            CapacityLevel.CRITICAL
        )
        assert (
            tracker.record("session.sqlite", CapacityLevel.OK, True)
            is CapacityLevel.CRITICAL
        )
        assert tracker.samples("session.sqlite") == 1
        assert (
            tracker.record("session.sqlite", CapacityLevel.OK, True) is CapacityLevel.OK
        )
        assert tracker.samples("session.sqlite") == REVALIDATION_SAMPLES

    def test_a_non_normal_sample_resets_the_count(self) -> None:
        tracker = RevalidationTracker()
        tracker.record("mdq.sqlite", CapacityLevel.CRITICAL, True)
        tracker.record("mdq.sqlite", CapacityLevel.OK, True)
        tracker.record("mdq.sqlite", CapacityLevel.WARNING, True)
        assert tracker.level("mdq.sqlite") is CapacityLevel.CRITICAL
        assert tracker.samples("mdq.sqlite") == 0

    def test_integrity_confirmation_is_required_to_leave_critical(self) -> None:
        tracker = RevalidationTracker()
        tracker.record("rag.sqlite", CapacityLevel.CRITICAL, True)
        tracker.record("rag.sqlite", CapacityLevel.OK, False)
        assert tracker.level("rag.sqlite") is CapacityLevel.CRITICAL
        assert (
            tracker.record("rag.sqlite", CapacityLevel.OK, True)
            is CapacityLevel.CRITICAL
        )
        assert tracker.record("rag.sqlite", CapacityLevel.OK, True) is CapacityLevel.OK

    def test_unrecorded_store_reports_no_level(self) -> None:
        tracker = RevalidationTracker()
        assert tracker.level("workflow.sqlite") is None
        tracker.record("workflow.sqlite", CapacityLevel.OK, True)
        assert tracker.stores() == ("workflow.sqlite",)
