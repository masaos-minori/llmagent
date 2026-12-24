#!/usr/bin/env python3
"""scripts/eventbus/health_route.py — Health check and metrics endpoint handlers."""

import asyncio
import logging
import pathlib
import shutil
import sqlite3
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse, Response
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest

from eventbus.auth import Principal, Role, require_role
from eventbus.broker import EventBroker
from eventbus.config import EventBusConfig
from eventbus.db_conn import check_db
from eventbus.dlq_repo import count_failed_outbox
from eventbus.retention import (
    count_blocked_events,
    get_latest_available_seq,
    get_retention_state,
)
from eventbus.route_helpers import (
    _db_lock_contention,
    _db_lock_wait_time,
    _db_query_duration,
    get_config,
    get_counter_value,
    get_db,
    get_window_avg,
    run_with_db_lock,
)

logger = logging.getLogger(__name__)

# Window averages above these mark the database lock or its queries as slow
_LOCK_WAIT_HIGH_SECONDS = 0.01
_QUERY_DURATION_HIGH_SECONDS = 0.05

router = APIRouter()


def _task_running(task: asyncio.Task[object] | None) -> bool:
    """Return True when a background task exists and has not finished."""
    return task is not None and not task.done()


def _sweep_state(request: Request) -> tuple[str, str, str | None]:
    """Return the authorization sweep task state and its last cycle result and time.

    A missing task reads as stopped and a missing cycle record as not_run, so a
    request against an app whose lifespan did not create the sweep stays total.
    """
    state = request.app.state
    task_status = (
        "running"
        if _task_running(getattr(state, "authz_sweep_task", None))
        else "stopped"
    )
    return (
        task_status,
        getattr(state, "last_authz_sweep_result", "not_run"),
        getattr(state, "last_authz_sweep_time", None),
    )


def _sweep_reasons(task_status: str, last_result: str) -> list[str]:
    """Return the degraded reasons for the authorization sweep state."""
    reasons: list[str] = []
    if task_status != "running":
        reasons.append("authz_sweep_task_stopped")
    if last_result == "failed":
        reasons.append("authz_sweep_failing")
    return reasons


def is_ready(liveness: bool, readiness: bool) -> bool:
    """Return the readiness gate predicate used by the deployment gate.

    A capacity-only degraded reason (HTTP 503) does not change liveness or
    readiness, so such a payload still satisfies the gate. The readiness
    boolean flips false only for db_unavailable, a critical disk shortage
    (critical db_size_high or free_disk_low), or a retention-invariant
    failure (critical retention_blocked_high or retention_last_result_failed);
    warning-level signals keep 503 with readiness true (ADR-006 INV-22).
    """
    return liveness and readiness


def _signal_level(
    value: float, warning: float, critical: float, *, low_water: bool = False
) -> str:
    """Classify one measurement against its warning/critical threshold pair.

    High-water signals (db size, WAL size, purge lag) reach warning at or
    above the warning threshold and critical at or above the critical one.
    Low-water signals (free disk) invert the direction: less is worse.
    """
    if low_water:
        if value <= critical:
            return "critical"
        if value <= warning:
            return "warning"
    else:
        if value >= critical:
            return "critical"
        if value >= warning:
            return "warning"
    return "ok"


def _file_mb(path: str) -> float:
    """Return a file's size in MB, or 0.0 when it does not exist (no WAL sidecar)."""
    try:
        return pathlib.Path(path).stat().st_size / (1024 * 1024)
    except OSError:
        return 0.0


def _purge_lag_seconds(last_retention_at: str | None) -> float:
    """Seconds since the last recorded retention cycle; 0.0 when none is recorded.

    A missing or unparseable timestamp reads as no lag: the retention-derived
    signals only carry meaning once cycles have run.
    """
    if not last_retention_at:
        return 0.0
    try:
        recorded = datetime.fromisoformat(last_retention_at)
    except ValueError:
        return 0.0
    if recorded.tzinfo is None:
        recorded = recorded.replace(tzinfo=UTC)
    return max(0.0, (datetime.now(UTC) - recorded).total_seconds())


@router.get("/metrics")
async def metrics(
    _principal: Principal = Depends(require_role(Role.MONITORING)),
) -> Response:
    """Return the process metrics registry in the Prometheus text format."""
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@dataclass(frozen=True)
class _BrokerStats:
    """Broker health metrics; all zero when there is no broker."""

    active_subscribers: int = 0
    max_queue_depth: int = 0
    slow_consumers: int = 0
    overflow_disconnects: int = 0
    duplicate_connection_rejections: int = 0


def _broker_stats(broker: EventBroker | None) -> _BrokerStats:
    """Read the broker health metrics."""
    if broker is None:
        return _BrokerStats()
    return _BrokerStats(
        active_subscribers=broker.subscriber_count(),
        max_queue_depth=broker.max_queue_depth(),
        # A health read is a documented refresh trigger for the slow-consumer gauge.
        slow_consumers=broker.refresh_slow_consumer_gauge(),
        overflow_disconnects=broker.overflow_disconnect_count(),
        duplicate_connection_rejections=broker.duplicate_rejection_count(),
    )


def _broker_reasons(broker: EventBroker | None, stats: _BrokerStats) -> list[str]:
    """Return the degraded reasons the broker state contributes."""
    if broker is None:
        return ["broker_unavailable"]
    reasons: list[str] = []
    if stats.max_queue_depth >= broker.backlog_health_threshold:
        reasons.append("broker_queue_backlog_high")
    if stats.slow_consumers > 0:
        reasons.append("slow_consumers_detected")
    return reasons


def _capacity_reasons(
    config: EventBusConfig,
    active_subscribers: int,
    lock_wait_avg: float | None,
    query_dur_avg: float | None,
) -> list[str]:
    """Return the degraded reasons of the capacity limit checks."""
    reasons: list[str] = []
    if active_subscribers >= config.subscriber_count:
        reasons.append("subscribers_at_capacity")
    if lock_wait_avg is not None and lock_wait_avg > _LOCK_WAIT_HIGH_SECONDS:
        reasons.append("lock_wait_high")
    if query_dur_avg is not None and query_dur_avg > _QUERY_DURATION_HIGH_SECONDS:
        reasons.append("query_duration_high")
    return reasons


def _storage_signals(config: EventBusConfig) -> dict[str, str]:
    """Return the capacity and retention signals with their storage levels filled in.

    Capacity and retention signals (ADR-006 Decision Detail 20, INV-22): each
    signal reports ok, warning, or critical against its paired config
    threshold. A non-ok level adds its name to degraded_reasons (HTTP 503);
    only a critical disk shortage or a retention-invariant failure flips
    readiness. With retention_enabled false the retention-derived signals read
    ok: no purge has run and the floor is 0. The age of the oldest retained
    Event is not measured: events carries no EventBus-generated event
    timestamp, so no age signal exists (Plan UNK-04).
    """
    db_size_mb = _file_mb(config.db_path)
    wal_size_mb = _file_mb(f"{config.db_path}-wal")
    try:
        free_mb: float | None = shutil.disk_usage(
            pathlib.Path(config.db_path).parent
        ).free / (1024 * 1024)
    except OSError:
        free_mb = None

    return {
        "db_size_high": _signal_level(
            db_size_mb,
            config.retention_db_size_warning_mb,
            config.retention_db_size_critical_mb,
        ),
        "wal_size_high": _signal_level(
            wal_size_mb,
            config.retention_wal_size_warning_mb,
            config.retention_wal_size_critical_mb,
        ),
        "free_disk_low": (
            _signal_level(
                free_mb,
                config.retention_free_disk_warning_mb,
                config.retention_free_disk_critical_mb,
                low_water=True,
            )
            if free_mb is not None
            else "ok"
        ),
        "purge_lag_high": "ok",
        "retention_blocked_high": "ok",
        "retention_last_result_failed": "ok",
    }


async def _retention_report(
    request: Request,
    db: sqlite3.Connection,
    config: EventBusConfig,
    db_ok: bool,
    signals: dict[str, str],
    degraded_reasons: list[str],
) -> tuple[str, dict[str, Any]]:
    """Return the retention task status and state.

    Updates the retention-derived entries of `signals` and appends to
    `degraded_reasons` when the retention task is stopped.
    """
    retention_task_status = "disabled"
    retention_info: dict[str, Any] = {}
    if config.retention_enabled:
        retention_task_status = (
            "running"
            if _task_running(getattr(request.app.state, "retention_task", None))
            else "stopped"
        )
        if retention_task_status != "running":
            degraded_reasons.append("retention_task_stopped")

        retention_read: dict[str, Any] | None = None
        if db_ok:
            try:
                retention_read = await run_with_db_lock(
                    lambda: {
                        "state": get_retention_state(db),
                        "counts": count_blocked_events(db),
                        "latest": get_latest_available_seq(db),
                    }
                )
            except sqlite3.Error:
                logger.warning(
                    "health: retention state read unavailable", exc_info=True
                )
        if retention_read is not None:
            state: dict[str, Any] = retention_read["state"]
            blocked, retained = retention_read["counts"]
            retention_info = {
                "earliest_available_seq": state["earliest_available_seq"],
                "latest_available_seq": retention_read["latest"],
                "legal_hold": state["legal_hold"],
                "last_result": state["last_retention_result"],
                "last_run_at": state["last_retention_at"],
                "blocked_events": blocked,
                "retained_events": retained,
            }

            signals["purge_lag_high"] = _signal_level(
                _purge_lag_seconds(state["last_retention_at"]),
                config.retention_purge_lag_warning_seconds,
                config.retention_purge_lag_critical_seconds,
            )
            # Blocked Events are only a problem while something is retained. When
            # every retained Event is blocked, retention cannot make progress:
            # that is the INV-22 invariant failure, not a backlog warning.
            if retained > 0 and blocked >= retained:
                signals["retention_blocked_high"] = "critical"
            elif blocked > 0:
                signals["retention_blocked_high"] = "warning"
            last_retention_result = state["last_retention_result"]
            if last_retention_result == "failed":
                signals["retention_last_result_failed"] = "critical"
            elif last_retention_result not in (None, "ok", "no_eligible_event"):
                signals["retention_last_result_failed"] = "warning"
    return retention_task_status, retention_info


def _has_critical_signal(signals: dict[str, str]) -> bool:
    """Whether a signal that flips readiness is critical."""
    return any(
        signals[name] == "critical"
        for name in (
            "db_size_high",
            "free_disk_low",
            "retention_blocked_high",
            "retention_last_result_failed",
        )
    )


@router.get("/health")
async def health_check(
    request: Request,
    _principal: Principal = Depends(require_role(Role.MONITORING)),
) -> JSONResponse:
    """Return DB/broker/DLQ task health status as a JSON response."""
    db = get_db(request)
    # Not get_broker(): a missing broker is a reported state here, not an error.
    broker = getattr(request.app.state, "broker", None)
    config = get_config(request)

    def _check() -> bool:
        """Check database connectivity and return whether it's available."""
        ok: bool = check_db(db)
        return ok

    db_ok = await run_with_db_lock(_check)
    db_status = "ok" if db_ok else "unavailable"

    dlq_task_status = (
        "running" if _task_running(request.app.state.dlq_task) else "stopped"
    )
    sweep_task_status, sweep_result, sweep_time = _sweep_state(request)

    degraded_reasons: list[str] = []
    if db_status != "ok":
        degraded_reasons.append("db_unavailable")
    if dlq_task_status != "running":
        degraded_reasons.append("dlq_task_stopped")
    broker_stats = _broker_stats(broker)
    degraded_reasons.extend(_broker_reasons(broker, broker_stats))

    # Database-lock contention metrics
    lock_wait_avg = get_window_avg(_db_lock_wait_time)
    query_dur_avg = get_window_avg(_db_query_duration)
    lock_contention_total = get_counter_value(_db_lock_contention)

    degraded_reasons.extend(
        _capacity_reasons(
            config, broker_stats.active_subscribers, lock_wait_avg, query_dur_avg
        )
    )

    # Terminal-failed outbox rows and a failing sweep cycle are real failures: HTTP
    # 503 like every other degraded reason, outside liveness and readiness. A failed
    # count query leaves the count None and adds no reason; database health is
    # judged by check_db above.
    terminal_failed: int | None = None
    try:
        terminal_failed = await run_with_db_lock(lambda: count_failed_outbox(db))
    except sqlite3.Error:
        logger.warning(
            "health: terminal-failed outbox count unavailable", exc_info=True
        )
    last_result = getattr(request.app.state, "last_dlq_cycle_result", "not_run")
    last_time = getattr(request.app.state, "last_dlq_cycle_time", None)
    if terminal_failed is not None and terminal_failed > 0:
        degraded_reasons.append("dlq_outbox_failed")
    if last_result == "failed":
        degraded_reasons.append("dlq_sweep_failing")
    degraded_reasons.extend(_sweep_reasons(sweep_task_status, sweep_result))

    signals = _storage_signals(config)
    retention_task_status, retention_info = await _retention_report(
        request, db, config, db_ok, signals, degraded_reasons
    )

    for signal_name, level in signals.items():
        if level != "ok":
            degraded_reasons.append(signal_name)

    # Tiered health checks: the deployment gate is is_ready(liveness, readiness)
    liveness = dlq_task_status == "running" and sweep_task_status == "running"
    readiness = db_ok and not _has_critical_signal(signals)

    overall = "ok" if not degraded_reasons else "degraded"
    status_code = 200 if overall == "ok" else 503
    return JSONResponse(
        content={
            "status": overall,
            "db": db_status,
            "dlq_task": dlq_task_status,
            "authz_sweep_task": sweep_task_status,
            "retention_task": retention_task_status,
            "terminal_failed_outbox": terminal_failed,
            "last_dlq_sweep": {"result": last_result, "time": last_time},
            "last_authz_sweep": {"result": sweep_result, "time": sweep_time},
            "retention": retention_info,
            "signals": signals,
            "active_subscribers": broker_stats.active_subscribers,
            "max_queue_depth": broker_stats.max_queue_depth,
            "slow_consumers": broker_stats.slow_consumers,
            "overflow_disconnects": broker_stats.overflow_disconnects,
            "duplicate_connection_rejections": broker_stats.duplicate_connection_rejections,
            "degraded_reasons": degraded_reasons,
            "metrics": {
                "lock_wait_avg_seconds": round(lock_wait_avg or 0.0, 6),
                "query_duration_avg_seconds": round(query_dur_avg or 0.0, 6),
                "lock_contention_total": int(lock_contention_total),
            },
            "liveness": liveness,
            "readiness": readiness,
        },
        status_code=status_code,
    )
