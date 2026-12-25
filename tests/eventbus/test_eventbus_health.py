"""tests/test_eventbus_health.py

Event Bus health endpoint tests.
"""

from __future__ import annotations

import asyncio
import sqlite3
import types
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from tests.eventbus.eventbus_helpers import (
    eventbus_auth_headers,
    eventbus_test_tokens,
    make_eventbus_client,
)


@pytest.fixture
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    from eventbus import app as eb_app
    from eventbus.config import EventBusConfig

    cfg = EventBusConfig(
        port=8015,
        db_path=str(tmp_path / "eventbus.sqlite"),
        storage_dir=str(tmp_path / "storage"),
        deadletter_dir=str(tmp_path / "deadletter"),
        max_retry=3,
        auth_token="test-token",
    )
    monkeypatch.setattr(eb_app, "load_config", lambda path=None: cfg)
    schema_path = (
        Path(__file__).parent.parent.parent / "schemas" / "event_envelope.json"
    )
    monkeypatch.setattr(eb_app, "get_schema_path", lambda: schema_path)

    # The production lifespan starts the app and its shutdown sequence stops it.
    with TestClient(eb_app.app) as c:
        c.headers["Authorization"] = "Bearer test-token"
        yield c


@pytest.fixture
def real_dlq_loop() -> Any:
    """Return the production ``_dlq_loop`` before any test replaces it."""
    from eventbus import app as eb_app

    return eb_app._dlq_loop


@pytest.fixture
def monitoring_client(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, real_dlq_loop: Any
):
    """Monitoring-role client whose background DLQ loop is replaced by an idle task.

    The real loop records a cycle result shortly after startup; replacing it keeps
    ``app.state.last_dlq_cycle_*`` under the test's control (``dlq_task`` still runs,
    so liveness stays true).
    """
    from eventbus import app as eb_app

    async def _idle_dlq_loop(app: Any) -> None:
        await asyncio.sleep(3600)

    monkeypatch.setattr(eb_app, "_dlq_loop", _idle_dlq_loop)
    with make_eventbus_client(tmp_path, monkeypatch, default_role="monitoring") as c:
        yield c


@pytest.fixture
def sweep_stub_client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Any:
    """Return a factory for a client whose authorization sweep raises ``error``.

    The stub is installed before the lifespan starts, so the first sweep cycle of
    the production loop raises it.
    """
    from contextlib import contextmanager

    from eventbus import app as eb_app
    from eventbus.config import EventBusConfig

    @contextmanager
    def _start(error: Exception) -> Any:
        def _raise(app: Any, clock: Any = None) -> None:
            raise error

        monkeypatch.setattr("eventbus.authz_ttl.sweep_expired_authorizations", _raise)
        cfg = EventBusConfig(
            port=8015,
            db_path=str(tmp_path / "eventbus.sqlite"),
            storage_dir=str(tmp_path / "storage"),
            deadletter_dir=str(tmp_path / "deadletter"),
            max_retry=3,
            auth_token="test-token",
        )
        monkeypatch.setattr(eb_app, "load_config", lambda path=None: cfg)
        schema_path = (
            Path(__file__).parent.parent.parent / "schemas" / "event_envelope.json"
        )
        monkeypatch.setattr(eb_app, "get_schema_path", lambda: schema_path)
        with TestClient(eb_app.app) as c:
            c.headers["Authorization"] = "Bearer test-token"
            yield c

    return _start


def _wait_for(client: TestClient, condition: Any, timeout: float = 5.0) -> None:
    """Let the app's event loop run until ``condition()`` is true."""
    import time

    assert client.portal is not None
    deadline = time.monotonic() + timeout
    while not condition():
        assert time.monotonic() < deadline, "condition not reached in time"
        client.portal.call(asyncio.sleep, 0.01)


def _insert_failed_outbox(db: Any) -> None:
    """Insert one event and a terminal 'failed' dlq_outbox row (under the DB lock)."""
    from eventbus.db_conn import get_db_lock
    from eventbus.json_utils import now_iso

    with get_db_lock():
        db.execute(
            "INSERT INTO events (event_id, topic, payload, producer, published_at) "
            "VALUES ('evt-health-failed', 't', '{}', 'test', ?)",
            (now_iso(),),
        )
        db.execute(
            "INSERT INTO dlq_outbox (event_id, requested_at, status, attempts) "
            "VALUES ('evt-health-failed', ?, 'failed', 3)",
            (now_iso(),),
        )
        db.commit()


# Threshold pairs for the capacity/retention signal tests (document 11). The
# free-disk pair is deliberately absurd in megabytes so the machine's real free
# space always lands in the intended band, whatever it is.
_T = {
    "db_size": {
        "ok": (1000.0, 2000.0),
        "warning": (0.001, 100.0),
        "critical": (0.001, 0.001),
    },
    "wal_size": {
        "ok": (1000.0, 2000.0),
        "warning": (0.0001, 100.0),
        "critical": (0.0001, 0.0001),
    },
    "free_disk": {"ok": (1.0, 0.5), "warning": (1e9, 0.0), "critical": (1e12, 1e12)},
    "purge_lag": {"ok": (1e12, 1e13), "warning": (1e6, 1e12), "critical": (1e6, 1e6)},
}

_ANCIENT = "2000-01-01T00:00:00Z"


def _enable_retention(client: TestClient, **thresholds: float) -> None:
    """Flip the live config to retention-enabled with the given threshold pair.

    The lifespan started with retention disabled (the default), so the flip is
    done on the live config and a live standby task plays the role of the
    retention task a retention-enabled lifespan would have started. object.__setattr__
    on the frozen dataclass is this module's existing config-steering pattern
    (`test_gate_predicate_...` shrinks `subscriber_count` the same way).
    """
    from eventbus import app as eb_app

    cfg = eb_app.app.state.config
    object.__setattr__(cfg, "retention_enabled", True)
    for name, value in thresholds.items():
        object.__setattr__(cfg, name, value)
    retention_task = getattr(eb_app.app.state, "retention_task", None)
    if retention_task is None or retention_task.done():
        assert client.portal is not None
        eb_app.app.state.retention_task = client.portal.call(
            lambda: asyncio.create_task(asyncio.sleep(3600))
        )


def _set_thresholds(**thresholds: float) -> None:
    """Override threshold fields on the live config (same frozen-dataclass pattern)."""
    from eventbus import app as eb_app

    cfg = eb_app.app.state.config
    for name, value in thresholds.items():
        object.__setattr__(cfg, name, value)


def _seed_retention_state(
    *,
    earliest: int = 0,
    legal_hold: int = 0,
    last_result: str | None = None,
    last_at: str | None = None,
) -> None:
    """Seed the single `retention_state` row (under the DB lock)."""
    from eventbus import app as eb_app
    from eventbus.db_conn import get_db_lock

    with get_db_lock():
        eb_app.app.state.db.execute(
            "INSERT INTO retention_state (id, earliest_available_seq, legal_hold, "
            "last_retention_result, last_retention_at) VALUES (1, ?, ?, ?, ?) "
            "ON CONFLICT(id) DO UPDATE SET earliest_available_seq = excluded.earliest_available_seq, "
            "legal_hold = excluded.legal_hold, last_retention_result = excluded.last_retention_result, "
            "last_retention_at = excluded.last_retention_at",
            (earliest, legal_hold, last_result, last_at),
        )
        eb_app.app.state.db.commit()


def _seed_blocked_event(
    event_id: str, consumer_id: str, *, acked: bool = False
) -> None:
    """Seed an Event with an active participant that has not acknowledged it."""
    from eventbus import app as eb_app
    from eventbus.db_conn import get_db_lock
    from eventbus.json_utils import now_iso

    with get_db_lock():
        db = eb_app.app.state.db
        db.execute(
            "INSERT INTO events (event_id, topic, payload, producer, published_at) "
            "VALUES (?, 't', '{}', 'test', ?)",
            (event_id, now_iso()),
        )
        db.execute(
            "INSERT INTO retention_participants (consumer_id, status, registered_at, updated_at) "
            "VALUES (?, 'active', ?, ?) ON CONFLICT(consumer_id) DO NOTHING",
            (consumer_id, now_iso(), now_iso()),
        )
        db.execute(
            "INSERT OR IGNORE INTO consumer_delivery (consumer_id, event_id, acked) VALUES (?, ?, ?)",
            (consumer_id, event_id, 1 if acked else 0),
        )
        db.commit()


def _publish_for_signal_test(client: TestClient) -> None:
    """Grow the database and WAL file through the normal publish path."""
    client.post(
        "/publish",
        json={
            "event_id": "evt-signal-1",
            "topic": "t",
            "payload": {"x": 1},
            "producer": "p1",
            "published_at": "2026-06-22T12:00:00Z",
        },
        headers=eventbus_auth_headers("publisher"),
    )


class TestHealth:
    def test_health_ok(self, client: TestClient) -> None:
        resp = client.get("/health")
        assert resp.status_code == 200
        body = resp.json()
        assert body["status"] == "ok"
        assert body["db"] == "ok"
        assert body["dlq_task"] == "running"
        assert body["overflow_disconnects"] == 0
        assert body["duplicate_connection_rejections"] == 0
        # Tiered health fields (liveness, readiness)
        assert "liveness" in body
        assert "readiness" in body
        assert "integrity" not in body
        assert body["liveness"] is True
        assert body["readiness"] is True

    def test_health_degraded_when_db_unavailable(self, client: TestClient) -> None:
        from unittest.mock import MagicMock

        import eventbus.app as eb_app

        mock_db = MagicMock()
        mock_db.execute.side_effect = sqlite3.OperationalError("DB gone")
        eb_app.app.state.db = mock_db
        resp = client.get("/health")
        assert resp.status_code == 503
        body = resp.json()
        assert body["status"] == "degraded"
        assert body["db"] == "unavailable"

    def test_gate_predicate_is_true_for_healthy_and_capacity_only_payloads(
        self, client: TestClient
    ) -> None:
        """The deployment gate predicate holds for a healthy payload and for a
        capacity-only 503, which still reports liveness and readiness. A
        route-opened subscription is released by the generator's own teardown."""
        from eventbus import app as eb_app
        from eventbus.health_route import is_ready

        healthy = client.get("/health")
        assert healthy.status_code == 200
        body = healthy.json()
        assert is_ready(body["liveness"], body["readiness"]) is True

        # Shrink the subscriber capacity so one subscriber reaches it.
        object.__setattr__(eb_app.app.state.config, "subscriber_count", 1)
        sub = eb_app.app.state.broker.subscribe([])
        try:
            capacity = client.get("/health")
        finally:
            eb_app.app.state.broker.unsubscribe(sub)
        assert capacity.status_code == 503
        body = capacity.json()
        assert body["degraded_reasons"] == ["subscribers_at_capacity"]
        assert is_ready(body["liveness"], body["readiness"]) is True

        # REQ-008: a route-opened subscription is released by the generator's own
        # teardown (the _sse_gen finally), not by the test. The fixture's config
        # carries no consumer credential and the principal map is built at startup,
        # so add the credential post-construction and republish the generation
        # (the package's autouse _reset_auth_state fixture restores it), lower the
        # idle deadline, then let a quiet stream close and read the broker state
        # back inside the client context while the app is still alive.
        from eventbus import auth as eb_auth

        tokens = eventbus_test_tokens()
        object.__setattr__(
            eb_app.app.state.config, "consumer_tokens", tokens["consumer_tokens"]
        )
        object.__setattr__(
            eb_app.app.state.config,
            "consumer_authorization",
            tokens["consumer_authorization"],
        )
        object.__setattr__(eb_app.app.state.config, "sse_idle_timeout", 0.2)
        eb_auth.build_and_publish_generation(eb_app.app.state.config)

        pre_stream = eb_app.app.state.broker.subscriber_count()
        resp = client.get(
            "/subscribe?consumer_id=test-consumer&topic=test",
            timeout=5.0,
            headers=eventbus_auth_headers("consumer"),
        )
        assert resp.status_code == 200
        assert eb_app.app.state.broker.subscriber_count() == pre_stream
        recovered = client.get("/health")
        assert recovered.status_code == 200
        assert "subscribers_at_capacity" not in recovered.json()["degraded_reasons"]

    def test_gate_predicate_is_false_when_db_unavailable_or_dlq_task_stopped(
        self, client: TestClient
    ) -> None:
        from unittest.mock import MagicMock

        from eventbus import app as eb_app
        from eventbus.health_route import is_ready

        real_db = eb_app.app.state.db
        broken_db = MagicMock()
        broken_db.execute.side_effect = sqlite3.OperationalError("DB gone")
        eb_app.app.state.db = broken_db
        try:
            body = client.get("/health").json()
        finally:
            eb_app.app.state.db = real_db
        assert body["readiness"] is False
        assert is_ready(body["liveness"], body["readiness"]) is False

        eb_app.app.state.dlq_task.cancel()
        eb_app.app.state.dlq_task = None
        body = client.get("/health").json()
        assert body["liveness"] is False
        assert is_ready(body["liveness"], body["readiness"]) is False

    def test_health_broker_unavailable(self, client: TestClient) -> None:
        """Test that health endpoint returns degraded status when broker is unavailable."""
        from eventbus import app as eb_app

        broker = eb_app.app.state.broker
        eb_app.app.state.broker = None
        try:
            resp = client.get("/health")
        finally:
            eb_app.app.state.broker = broker
        assert resp.status_code == 503
        body = resp.json()
        assert body["status"] == "degraded"
        assert "broker_unavailable" in body["degraded_reasons"]

    def test_health_503_when_dlq_task_stopped(self, client: TestClient) -> None:
        """Health endpoint returns HTTP 503 when DLQ task is not running."""
        from eventbus import app as eb_app

        assert eb_app.app.state.dlq_task is not None
        eb_app.app.state.dlq_task.cancel()
        try:
            eb_app.app.state.dlq_task = None
        except asyncio.CancelledError:
            pass

        resp = client.get("/health")
        assert resp.status_code == 503
        body = resp.json()
        assert body["status"] == "degraded"
        assert "dlq_task_stopped" in body["degraded_reasons"]

    def test_health_reports_overflow_and_duplicate_counters(
        self, client: TestClient
    ) -> None:
        """Health response reflects incremented overflow/duplicate counters."""
        from eventbus import app as eb_app

        sub1 = eb_app.app.state.broker.subscribe([], consumer_id="dup-health")
        try:
            # Second subscribe with same consumer_id triggers rejection
            with pytest.raises(Exception):
                eb_app.app.state.broker.subscribe([], consumer_id="dup-health")
            resp = client.get("/health")
            assert resp.status_code == 200
            body = resp.json()
            assert body["duplicate_connection_rejections"] >= 1
        finally:
            eb_app.app.state.broker.unsubscribe(sub1)

    def test_health_endpoint_metrics_accessible(self, client: TestClient) -> None:
        """Health endpoint reads metrics via public API without accessing private internals."""
        resp = client.get("/health")
        assert resp.status_code == 200
        body = resp.json()
        assert "metrics" in body
        assert "lock_wait_avg_seconds" in body["metrics"]
        assert "query_duration_avg_seconds" in body["metrics"]
        assert "lock_contention_total" in body["metrics"]
        assert body["metrics"]["lock_wait_avg_seconds"] >= 0
        assert body["metrics"]["query_duration_avg_seconds"] >= 0
        assert body["metrics"]["lock_contention_total"] >= 0

    def test_health_endpoint_metrics_unavailable_degrades_gracefully(
        self, client: TestClient
    ) -> None:
        """Health endpoint returns stable response when metrics are inaccessible."""
        from unittest.mock import MagicMock, patch

        from eventbus.route_helpers import (
            _db_lock_contention,
            _db_lock_wait_time,
            _db_query_duration,
        )

        mock_fail = MagicMock(side_effect=ValueError("metric read failure"))
        with patch.object(_db_lock_wait_time, "collect", mock_fail):
            with patch.object(_db_query_duration, "collect", mock_fail):
                with patch.object(_db_lock_contention, "collect", mock_fail):
                    resp = client.get("/health")
                    assert resp.status_code == 200
                    body = resp.json()
                    assert body["metrics"]["lock_wait_avg_seconds"] == 0.0
                    assert body["metrics"]["query_duration_avg_seconds"] == 0.0
                    assert body["metrics"]["lock_contention_total"] == 0

    def test_burst_then_quiet_window_clears_within_one_window(
        self, client: TestClient
    ) -> None:
        """Burst inside one window is detected, a quiet window clears it (AC-003)."""
        import eventbus.route_helpers as rh

        client.get("/health")  # first read establishes the baseline
        # Dominant value: the endpoint's own run_with_db_lock observation and any sweep
        # observation in the same window are averaged with it, so the injected burst has to
        # stay above the threshold after that dilution.
        rh._db_lock_wait_time.observe(1.0)
        resp = client.get("/health")
        assert resp.status_code == 503
        assert "lock_wait_high" in resp.json()["degraded_reasons"]

        resp = client.get("/health")  # no injected observation in this window
        assert resp.status_code == 200
        reasons = resp.json()["degraded_reasons"]
        assert "lock_wait_high" not in reasons
        assert "query_duration_high" not in reasons

    def test_sustained_above_threshold_reports_within_one_window(
        self, client: TestClient
    ) -> None:
        """Sustained observations are reported within one window, readiness stays true
        (AC-004)."""
        import eventbus.route_helpers as rh

        client.get("/health")
        # Dominant value, same reason as the burst test above.
        rh._db_query_duration.observe(1.0)
        resp = client.get("/health")
        body = resp.json()
        assert resp.status_code == 503
        assert "query_duration_high" in body["degraded_reasons"]
        assert body["liveness"] is True
        assert body["readiness"] is True

    def test_health_broker_backlog_threshold_with_none_broker(
        self, client: TestClient
    ) -> None:
        """Broker backlog threshold check does not raise AttributeError when broker is None."""
        from eventbus import app as eb_app

        broker = eb_app.app.state.broker
        eb_app.app.state.broker = None
        try:
            resp = client.get("/health")
        finally:
            eb_app.app.state.broker = broker
        assert resp.status_code == 503
        body = resp.json()
        assert body["status"] == "degraded"
        assert "broker_unavailable" in body["degraded_reasons"]

    def test_health_reports_no_failures_before_first_sweep(
        self, monitoring_client: TestClient
    ) -> None:
        resp = monitoring_client.get("/health")
        assert resp.status_code == 200
        body = resp.json()
        assert body["terminal_failed_outbox"] == 0
        assert body["last_dlq_sweep"] == {"result": "not_run", "time": None}
        assert body["degraded_reasons"] == []

    def test_health_reports_terminal_failed_outbox(
        self, monitoring_client: TestClient
    ) -> None:
        from eventbus import app as eb_app

        _insert_failed_outbox(eb_app.app.state.db)
        resp = monitoring_client.get("/health")
        assert resp.status_code == 503
        body = resp.json()
        assert body["terminal_failed_outbox"] >= 1
        assert "dlq_outbox_failed" in body["degraded_reasons"]
        # A terminal outbox failure is a real failure, not a gate change.
        assert body["liveness"] is True
        assert body["readiness"] is True

    def test_health_reports_failing_sweep(self, monitoring_client: TestClient) -> None:
        from eventbus import app as eb_app
        from eventbus.json_utils import now_iso

        eb_app.app.state.last_dlq_cycle_result = "failed"
        eb_app.app.state.last_dlq_cycle_time = now_iso()
        try:
            resp = monitoring_client.get("/health")
        finally:
            eb_app.app.state.last_dlq_cycle_result = "not_run"
            eb_app.app.state.last_dlq_cycle_time = None
        assert resp.status_code == 503
        body = resp.json()
        assert body["last_dlq_sweep"]["result"] == "failed"
        assert body["last_dlq_sweep"]["time"] is not None
        assert "dlq_sweep_failing" in body["degraded_reasons"]

    def test_new_degraded_reasons_do_not_change_liveness_or_readiness(
        self, monitoring_client: TestClient
    ) -> None:
        from eventbus import app as eb_app
        from eventbus.health_route import is_ready

        _insert_failed_outbox(eb_app.app.state.db)
        eb_app.app.state.last_dlq_cycle_result = "failed"
        try:
            body = monitoring_client.get("/health").json()
        finally:
            eb_app.app.state.last_dlq_cycle_result = "not_run"
        assert "dlq_outbox_failed" in body["degraded_reasons"]
        assert "dlq_sweep_failing" in body["degraded_reasons"]
        assert body["liveness"] is True
        assert body["readiness"] is True
        assert is_ready(body["liveness"], body["readiness"]) is True

    def test_health_leaves_count_null_when_count_query_fails(
        self, monitoring_client: TestClient
    ) -> None:
        from unittest.mock import patch

        with patch(
            "eventbus.health_route.count_failed_outbox",
            side_effect=sqlite3.OperationalError("count failed"),
        ):
            resp = monitoring_client.get("/health")
        assert resp.status_code == 200
        body = resp.json()
        assert body["terminal_failed_outbox"] is None
        assert "dlq_outbox_failed" not in body["degraded_reasons"]

    def test_health_rejects_non_monitoring_role(
        self, monitoring_client: TestClient
    ) -> None:
        resp = monitoring_client.get(
            "/health", headers=eventbus_auth_headers("operator")
        )
        assert resp.status_code == 403


class TestCapacityRetentionSignals:
    """ADR-006 Decision Detail 20 / AC-4: level, 503, and readiness per signal.

    Each signal gets a below-warning (`ok`), at-warning (503 with `readiness`
    true), and at-critical case. Only the two critical families flip readiness:
    disk shortage (`db_size_high`, `free_disk_low`) and retention-invariant
    failure (`retention_blocked_high`, `retention_last_result_failed`);
    `wal_size_high` and `purge_lag_high` criticals keep readiness true, and
    liveness is unchanged by every signal level.
    """

    @pytest.mark.parametrize("level", ["ok", "warning", "critical"])
    def test_db_size_signal(self, monitoring_client: TestClient, level: str) -> None:
        warning, critical = _T["db_size"][level]
        _enable_retention(
            monitoring_client,
            retention_db_size_warning_mb=warning,
            retention_db_size_critical_mb=critical,
        )

        resp = monitoring_client.get("/health")
        body = resp.json()

        assert body["signals"]["db_size_high"] == level
        assert body["readiness"] is (level != "critical")
        assert body["liveness"] is True
        if level == "ok":
            assert resp.status_code == 200
            assert body["degraded_reasons"] == []
        else:
            assert resp.status_code == 503
            assert body["degraded_reasons"] == ["db_size_high"]

    @pytest.mark.parametrize("level", ["ok", "warning", "critical"])
    def test_wal_size_signal(self, monitoring_client: TestClient, level: str) -> None:
        warning, critical = _T["wal_size"][level]
        _enable_retention(
            monitoring_client,
            retention_wal_size_warning_mb=warning,
            retention_wal_size_critical_mb=critical,
        )
        if level != "ok":
            # A WAL sidecar only exists once the database has been written to.
            _publish_for_signal_test(monitoring_client)

        resp = monitoring_client.get("/health")
        body = resp.json()

        assert body["signals"]["wal_size_high"] == level
        # wal_size_high is not a readiness-flipping signal, even at critical.
        assert body["readiness"] is True
        if level == "ok":
            assert resp.status_code == 200
        else:
            assert resp.status_code == 503
            assert body["degraded_reasons"] == ["wal_size_high"]

    @pytest.mark.parametrize("level", ["ok", "warning", "critical"])
    def test_free_disk_signal(self, monitoring_client: TestClient, level: str) -> None:
        warning, critical = _T["free_disk"][level]
        _enable_retention(
            monitoring_client,
            retention_free_disk_warning_mb=warning,
            retention_free_disk_critical_mb=critical,
        )

        resp = monitoring_client.get("/health")
        body = resp.json()

        assert body["signals"]["free_disk_low"] == level
        assert body["readiness"] is (level != "critical")
        assert body["liveness"] is True
        if level == "ok":
            assert resp.status_code == 200
            assert body["degraded_reasons"] == []
        else:
            assert resp.status_code == 503
            assert body["degraded_reasons"] == ["free_disk_low"]

    def test_supplied_free_disk_reading_is_host_independent(
        self, monitoring_client: TestClient, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """REQ-004: `free_disk_low` is classified from the reading the test supplies.

        Part 1 reads through the conftest `free_disk_band` fixture (900 MB, above
        the default gates at `scripts/eventbus/config.py:149-150`) with no
        test-level patch, so the result does not depend on the machine's
        filesystem. Part 2 replaces the supplied reading with 300 MB, below the
        warning gate, and the same assertions follow that value: `warning`, 503,
        the exact reason list, and readiness true, because only a critical
        shortage flips it (`scripts/eventbus/health_route.py:324-330`). Without
        the fixture, part 1 is red on a host below the gate.
        """
        import shutil

        resp = monitoring_client.get("/health")
        body = resp.json()
        assert resp.status_code == 200
        assert body["signals"]["free_disk_low"] == "ok"
        assert body["degraded_reasons"] == []
        assert body["readiness"] is True
        assert body["liveness"] is True

        mb = 1024 * 1024
        below_gate = types.SimpleNamespace(
            total=2_000 * mb, used=1_700 * mb, free=300 * mb
        )
        monkeypatch.setattr(shutil, "disk_usage", lambda path: below_gate)

        resp = monitoring_client.get("/health")
        body = resp.json()
        assert resp.status_code == 503
        assert body["signals"]["free_disk_low"] == "warning"
        assert body["degraded_reasons"] == ["free_disk_low"]
        assert body["readiness"] is True
        assert body["liveness"] is True

    @pytest.mark.parametrize("level", ["ok", "warning", "critical"])
    def test_purge_lag_signal(self, monitoring_client: TestClient, level: str) -> None:
        warning, critical = _T["purge_lag"][level]
        _enable_retention(
            monitoring_client,
            retention_purge_lag_warning_seconds=warning,
            retention_purge_lag_critical_seconds=critical,
        )
        # A cycle recorded long ago gives the lag; nothing is retained, so the
        # other retention-derived signals stay ok and only purge_lag carries.
        _seed_retention_state(last_result="ok", last_at=_ANCIENT)

        resp = monitoring_client.get("/health")
        body = resp.json()

        assert body["signals"]["purge_lag_high"] == level
        # purge_lag_high is not a readiness-flipping signal, even at critical.
        assert body["readiness"] is True
        assert body["retention"]["last_run_at"] == _ANCIENT
        if level == "ok":
            assert resp.status_code == 200
        else:
            assert resp.status_code == 503
            assert body["degraded_reasons"] == ["purge_lag_high"]

    def test_retention_blocked_warning_keeps_readiness(
        self, monitoring_client: TestClient
    ) -> None:
        from eventbus import app as eb_app
        from eventbus.retention import get_latest_available_seq

        _enable_retention(monitoring_client)
        # One blocked Event among two retained: a backlog warning, not an
        # invariant failure.
        _seed_blocked_event("evt-blocked", "consumer-A")
        _seed_blocked_event("evt-acked", "consumer-A", acked=True)

        resp = monitoring_client.get("/health")
        body = resp.json()

        assert resp.status_code == 503
        assert body["signals"]["retention_blocked_high"] == "warning"
        assert body["degraded_reasons"] == ["retention_blocked_high"]
        assert body["readiness"] is True
        assert body["retention"]["blocked_events"] == 1
        assert body["retention"]["retained_events"] == 2
        # The reported bound is the read-path getter's result for the same store,
        # so the populated snapshot carries the upper bound of the retained history.
        assert body["retention"]["latest_available_seq"] == get_latest_available_seq(
            eb_app.app.state.db
        )

    def test_retention_blocked_critical_flips_readiness(
        self, monitoring_client: TestClient
    ) -> None:
        _enable_retention(monitoring_client)
        # Every retained Event is blocked: retention cannot make progress
        # (INV-22 invariant failure).
        _seed_blocked_event("evt-only-blocked", "consumer-A")

        resp = monitoring_client.get("/health")
        body = resp.json()

        assert resp.status_code == 503
        assert body["signals"]["retention_blocked_high"] == "critical"
        assert body["degraded_reasons"] == ["retention_blocked_high"]
        assert body["readiness"] is False
        assert body["liveness"] is True

    def test_retention_last_result_failed_flips_readiness(
        self, monitoring_client: TestClient
    ) -> None:
        _enable_retention(monitoring_client)
        _seed_retention_state(last_result="failed", last_at=_ANCIENT)
        # Keep purge_lag ok so the only reason is the failed result.
        _set_thresholds(
            retention_purge_lag_warning_seconds=1e12,
            retention_purge_lag_critical_seconds=1e12,
        )

        resp = monitoring_client.get("/health")
        body = resp.json()

        assert resp.status_code == 503
        assert body["signals"]["retention_last_result_failed"] == "critical"
        assert body["degraded_reasons"] == ["retention_last_result_failed"]
        assert body["readiness"] is False
        assert body["retention"]["last_result"] == "failed"

    def test_retention_last_result_unknown_is_warning(
        self, monitoring_client: TestClient
    ) -> None:
        _enable_retention(monitoring_client)
        _seed_retention_state(last_result="unknown", last_at=_ANCIENT)
        _set_thresholds(
            retention_purge_lag_warning_seconds=1e12,
            retention_purge_lag_critical_seconds=1e12,
        )

        resp = monitoring_client.get("/health")
        body = resp.json()

        assert resp.status_code == 503
        assert body["signals"]["retention_last_result_failed"] == "warning"
        assert body["readiness"] is True

    def test_retention_enabled_ok_shape(self, monitoring_client: TestClient) -> None:
        _enable_retention(monitoring_client)

        resp = monitoring_client.get("/health")
        body = resp.json()

        # Retention on, task running, nothing blocked, no cycle recorded:
        # every signal ok and no degraded reason (the warning-only contract's
        # baseline).
        assert resp.status_code == 200
        assert body["retention_task"] == "running"
        assert body["signals"] == {
            "db_size_high": "ok",
            "wal_size_high": "ok",
            "free_disk_low": "ok",
            "purge_lag_high": "ok",
            "retention_blocked_high": "ok",
            "retention_last_result_failed": "ok",
        }
        assert body["readiness"] is True

    def test_warning_only_state_keeps_readiness_true(
        self, monitoring_client: TestClient
    ) -> None:
        """A warning-only degraded state is 503 with readiness true (AC-4)."""
        _enable_retention(
            monitoring_client,
            retention_db_size_warning_mb=_T["db_size"]["warning"][0],
            retention_db_size_critical_mb=_T["db_size"]["warning"][1],
            retention_purge_lag_warning_seconds=_T["purge_lag"]["warning"][0],
            retention_purge_lag_critical_seconds=_T["purge_lag"]["warning"][1],
        )
        _seed_retention_state(last_result="ok", last_at=_ANCIENT)
        _seed_blocked_event("evt-blocked-only", "consumer-A")
        _seed_blocked_event("evt-acked-only", "consumer-A", acked=True)

        resp = monitoring_client.get("/health")
        body = resp.json()

        assert resp.status_code == 503
        assert body["status"] == "degraded"
        assert set(body["degraded_reasons"]) == {
            "db_size_high",
            "purge_lag_high",
            "retention_blocked_high",
        }
        assert body["readiness"] is True
        assert body["liveness"] is True

    def test_db_path_unsizeable_reads_zero_mb(
        self, monitoring_client: TestClient, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """An unreadable db path reads 0.0 MB: `db_size_high` stays ok."""
        import os

        def _raise(path: str) -> int:
            raise OSError("stat failed")

        monkeypatch.setattr(os.path, "getsize", _raise)

        body = monitoring_client.get("/health").json()

        assert body["signals"]["db_size_high"] == "ok"
        assert body["signals"]["wal_size_high"] == "ok"
        assert body["readiness"] is True

    def test_free_disk_unmeasurable_reads_ok(
        self, monitoring_client: TestClient, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A failed `disk_usage` leaves `free_disk_low` ok: no level, no flip."""
        import shutil

        def _raise(path: str) -> tuple[int, int, int]:
            raise OSError("no such mount")

        monkeypatch.setattr(shutil, "disk_usage", _raise)

        resp = monitoring_client.get("/health")

        assert resp.status_code == 200
        body = resp.json()
        assert body["signals"]["free_disk_low"] == "ok"
        assert body["readiness"] is True

    def test_purge_lag_helper_edge_cases(self) -> None:
        """Unparseable, naive, and future timestamps all read as no lag."""
        from datetime import UTC, datetime, timedelta

        from eventbus.health_route import _purge_lag_seconds

        assert _purge_lag_seconds(None) == 0.0
        assert _purge_lag_seconds("") == 0.0
        assert _purge_lag_seconds("not-a-time") == 0.0
        naive = datetime.now(UTC).replace(tzinfo=None).isoformat()
        assert _purge_lag_seconds(naive) < 5.0
        future = (datetime.now(UTC) + timedelta(hours=1)).isoformat()
        assert _purge_lag_seconds(future) == 0.0

    def test_retention_state_read_failure_degrades_without_flipping(
        self, monitoring_client: TestClient, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A failed retention-state read is logged, not raised: the signal stays ok."""
        import sqlite3

        import eventbus.health_route as health_route

        _enable_retention(monitoring_client)

        def _boom(db: object) -> dict[str, object]:
            raise sqlite3.Error("retention state read failed")

        monkeypatch.setattr(health_route, "get_retention_state", _boom)

        resp = monitoring_client.get("/health")

        assert resp.status_code == 200
        body = resp.json()
        assert body["retention_task"] == "running"
        assert body["retention"] == {}
        assert body["signals"]["retention_blocked_high"] == "ok"
        assert body["signals"]["retention_last_result_failed"] == "ok"
        assert body["readiness"] is True

    def test_stopped_retention_task_is_reported_without_flipping_readiness(
        self, monitoring_client: TestClient
    ) -> None:
        """`retention_task: stopped` degrades (503) but flips neither tier."""
        from eventbus import app as eb_app

        _enable_retention(monitoring_client)
        eb_app.app.state.retention_task = None

        resp = monitoring_client.get("/health")

        assert resp.status_code == 503
        body = resp.json()
        assert body["retention_task"] == "stopped"
        assert body["degraded_reasons"] == ["retention_task_stopped"]
        assert body["readiness"] is True
        assert body["liveness"] is True


class TestAuthzSweepHealth:
    def test_health_reports_sweep_task_running(self, client: TestClient) -> None:
        from eventbus import app as eb_app

        _wait_for(
            client,
            lambda: (
                getattr(eb_app.app.state, "last_authz_sweep_result", "not_run") == "ok"
            ),
        )
        resp = client.get("/health")
        body = resp.json()
        assert resp.status_code == 200
        assert body["authz_sweep_task"] == "running"
        assert body["last_authz_sweep"]["result"] == "ok"
        assert body["last_authz_sweep"]["time"].endswith("Z")
        assert body["liveness"] is True

    def test_health_503_when_sweep_task_stopped(self, sweep_stub_client: Any) -> None:
        from eventbus import app as eb_app

        with sweep_stub_client(RuntimeError("sweep crashed")) as c:
            _wait_for(c, lambda: eb_app.app.state.authz_sweep_task.done())
            resp = c.get("/health")
            body = resp.json()

        assert resp.status_code == 503
        assert "authz_sweep_task_stopped" in body["degraded_reasons"]
        assert body["authz_sweep_task"] == "stopped"
        assert body["liveness"] is False

    def test_health_503_when_sweep_cycle_failed(self, sweep_stub_client: Any) -> None:
        """ADR-013 Decision Detail 19: a failing authorization sweep cycle
        degrades /health (503, authz_sweep_failing) without changing liveness
        or readiness, and the body carries no token material (INV-05)."""
        from eventbus import app as eb_app

        with sweep_stub_client(OSError("disk unavailable")) as c:
            _wait_for(
                c,
                lambda: (
                    getattr(eb_app.app.state, "last_authz_sweep_result", "not_run")
                    != "not_run"
                ),
            )
            resp = c.get("/health")
            body = resp.json()

        assert resp.status_code == 503
        assert "authz_sweep_failing" in body["degraded_reasons"]
        assert "authz_sweep_task_stopped" not in body["degraded_reasons"]
        assert body["last_authz_sweep"]["result"] == "failed"
        assert body["liveness"] is True
        assert body["readiness"] is True
        assert "test-token" not in resp.text

    def test_shutdown_completes_when_sweep_task_failed(
        self, sweep_stub_client: Any
    ) -> None:
        from eventbus import app as eb_app

        with sweep_stub_client(RuntimeError("sweep crashed")) as c:
            _wait_for(c, lambda: eb_app.app.state.authz_sweep_task.done())

        assert eb_app.app.state.db is None


class TestDlqLoopRecording:
    """The loop records the result and time of each cycle on app.state."""

    @staticmethod
    def _run_one_cycle(
        eb_app: Any, real_dlq_loop: Any, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        class _StopLoop(Exception):
            pass

        async def _stop(_seconds: float) -> None:
            raise _StopLoop

        # Replace only this module's asyncio, and only for the one cycle, so the
        # loop's sleep ends the run and the app's shutdown sees the real module.
        with monkeypatch.context() as patch:
            patch.setattr(eb_app, "asyncio", types.SimpleNamespace(sleep=_stop))
            with pytest.raises(_StopLoop):
                asyncio.run(real_dlq_loop(eb_app.app))

    def test_clean_cycle_records_ok_and_time(
        self,
        monitoring_client: TestClient,
        real_dlq_loop: Any,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        from eventbus import app as eb_app

        self._run_one_cycle(eb_app, real_dlq_loop, monkeypatch)
        assert eb_app.app.state.last_dlq_cycle_result == "ok"
        assert eb_app.app.state.last_dlq_cycle_time.endswith("Z")

    def test_failing_cycle_records_failed_and_time(
        self,
        monitoring_client: TestClient,
        real_dlq_loop: Any,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        from eventbus import app as eb_app

        def _boom(*_args: Any, **_kwargs: Any) -> int:
            raise sqlite3.OperationalError("sweep failed")

        monkeypatch.setattr(eb_app, "sweep_orphans", _boom)
        self._run_one_cycle(eb_app, real_dlq_loop, monkeypatch)
        assert eb_app.app.state.last_dlq_cycle_result == "failed"
        assert eb_app.app.state.last_dlq_cycle_time.endswith("Z")
