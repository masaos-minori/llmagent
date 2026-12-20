"""tests/eventbus/conftest.py — Shared fixtures for Event Bus tests."""

from __future__ import annotations

from collections.abc import Generator

import pytest

# Register generator fixtures from helpers so pytest discovers them.
from tests.eventbus.eventbus_helpers import (
    eventbus_two_lifecycle_clients,  # noqa: F401 — fixture registration via side-effect import; pytest discovers eventbus_two_lifecycle_clients from helpers
)

# Precedent: tests/mcp_servers/mdq/conftest.py::_reset_mdq_state_for_testing()
# Precedent: tests/conftest.py::_reset_tool_registry() — session-scoped reset pattern


def _ensure_route_helpers_metrics_registered() -> None:
    """Ensure Prometheus metrics used by route_helpers are registered.

    Prevents cross-test metric pollution: if a prior test's cleanup
    unregistered collectors (e.g. test_eventbus_route_helpers_metrics.py's
    client fixture), restoring them ensures subsequent tests see their
    expected counters/histograms.
    """
    import eventbus.route_helpers as rh
    from prometheus_client import REGISTRY

    for obj in (rh._db_lock_wait_time, rh._db_query_duration, rh._db_lock_contention):
        if obj not in REGISTRY._collector_to_names:
            try:
                REGISTRY.register(obj)
            except ValueError:
                pass


@pytest.fixture(autouse=True)
def _reset_window_state() -> Generator[None]:
    """Clear the windowed-average baseline before each test.

    The window state in scripts/eventbus/route_helpers.py is keyed by collector object, so a
    test that inherits a baseline from a previous test can classify from that window. Resetting
    before the test keeps the first read a fresh baseline in serial and -n logical runs
    (tests/eventbus/conftest.py, AC-006).
    """
    import eventbus.route_helpers as rh

    rh.reset_window_state()
    yield


@pytest.fixture(autouse=True)
def _reset_db_health_metrics() -> None:
    """Replace the process-global DB metric collectors before every test.

    route_helpers.py holds _db_lock_wait_time, _db_query_duration, and
    _db_lock_contention at module level, run_with_db_lock() observes samples
    into them for every eventbus test on the worker, and health_route.py
    503s when their since-registration averages pass 0.01 s / 0.05 s; fresh
    registered collectors rebound into both modules keep each test's
    healthy-status /health assertion independent of earlier tests' samples
    (Plan testflaky002, REQ-001). Unregister first, then construct:
    prometheus_client auto-registers the new collector under the freed name.
    """
    import eventbus.health_route as health_route
    import eventbus.route_helpers as route_helpers
    from prometheus_client import REGISTRY, Counter, Histogram

    collector_attrs = (
        "_db_lock_wait_time",
        "_db_query_duration",
        "_db_lock_contention",
    )
    for attr_name in collector_attrs:
        old = getattr(route_helpers, attr_name)
        if old in REGISTRY._collector_to_names:
            REGISTRY.unregister(old)

    fresh_collectors = (
        Histogram(
            "eventbus_db_lock_wait_time_seconds",
            "Time spent waiting for database lock",
        ),
        Histogram(
            "eventbus_db_query_duration_seconds",
            "Duration of database queries while holding lock",
        ),
        Counter(
            "eventbus_db_lock_contention_total",
            "Number of database lock contention events",
        ),
    )
    for attr_name, fresh in zip(collector_attrs, fresh_collectors, strict=True):
        setattr(route_helpers, attr_name, fresh)
        setattr(health_route, attr_name, fresh)


@pytest.fixture(autouse=True)
def _reset_db_conn_state() -> Generator[None]:
    """Preserve db_conn module-level shutdown state across tests.

    set_shutdown_flag() is set by lifespan() shutdown and
    run_with_db_lock()'s fail-fast guard reads it; preserving the flag and
    the active-user counter prevents test-to-test leakage that would make
    later tests refuse DB work (scripts/eventbus/db_conn.py).
    """
    from eventbus import db_conn

    original_flag = db_conn._shutting_down
    original_users = db_conn._active_db_users
    yield
    db_conn._shutting_down = original_flag
    db_conn._active_db_users = original_users


@pytest.fixture(autouse=True)
def _reset_auth_state() -> Generator[None]:
    """Preserve auth module-level state across tests.

    _CURRENT_GENERATION is published at runtime by the app lifespan or by test
    helpers via publish_generation(); restoring it after every test prevents
    test-to-test generation leakage while keeping the baseline intact for the
    duration of each test run. Restore is a direct module-attribute assignment
    in a post-yield finally block, not a monkeypatch.undo()-managed patch:
    tests that call monkeypatch.undo() mid-test (test_eventbus_requeue_edge_cases.py,
    test_eventbus_concurrent.py, test_eventbus_dlq_outbox.py) would otherwise
    undo this fixture's patch too and rewind the generation under test.
    """
    from eventbus import auth

    original_generation = auth.current_generation()
    try:
        yield
    finally:
        auth._CURRENT_GENERATION = original_generation


@pytest.fixture(autouse=True)
def _fast_sse_poll(monkeypatch: pytest.MonkeyPatch) -> None:
    """Check SSE idle and heartbeat deadlines every 0.1 s instead of every 1 s.

    A subscribe call that reads to the end of the stream waits for the idle
    timeout, which can only fire on a poll tick, so the production 1 s tick made
    every such call last at least 1 s whatever ``sse_idle_timeout`` was.
    """
    import eventbus.subscribe_route as subscribe_route

    monkeypatch.setattr(subscribe_route, "SSE_POLL_INTERVAL_SEC", 0.1)


@pytest.fixture(autouse=True)
def free_disk_band(monkeypatch: pytest.MonkeyPatch) -> None:
    """Supply the free-disk reading the health route classifies from.

    scripts/eventbus/health_route.py:229-233 calls shutil.disk_usage on the
    directory of the test configuration's db_path, so a host filesystem below the
    512 MB warning gate decides whether free_disk_low is ok or degraded for every
    test that does not override the gates, and the asserted result then depends on
    the machine (Plan ebhealth001, REQ-002). The stand-in ignores its path
    argument, so the fixture reads no filesystem, and monkeypatch restores the real
    function after the test; a test that patches disk_usage itself, such as
    tests/eventbus/test_eventbus_health.py::test_free_disk_unmeasurable_reads_ok,
    applies its patch after this fixture and keeps its own reading, so the
    `except OSError` branch stays exercised. The supplied reading, 900 MB, is above
    the configured warning gate (scripts/eventbus/config.py:149) and inside every
    band of the parametrized family (tests/eventbus/test_eventbus_health.py:158).
    """
    import shutil
    from types import SimpleNamespace

    mb = 1024 * 1024
    supplied = SimpleNamespace(total=2000 * mb, used=1100 * mb, free=900 * mb)

    def _supplied_disk_usage(path: object) -> SimpleNamespace:
        return supplied

    monkeypatch.setattr(shutil, "disk_usage", _supplied_disk_usage)
