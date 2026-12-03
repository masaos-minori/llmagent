---
title: Health Endpoint
tags: [api-reference, health, monitoring]
area: eventbus
related:
  - eventbus_02_api-reference-index.md
  - eventbus_07_configuration-and-operations.md
---

# Health Endpoint

## Overview

The `/health` endpoint provides real-time health status of the EventBus service, including database connectivity, broker state, DLQ task status, and authorization sweep task status.

## Endpoint

```
GET /health
```

## Authentication

**Monitoring role required.**

Requires `Bearer ${MONITORING_TOKEN}` in the Authorization header.

## Success Response

**HTTP 200 OK**

Returned when all subsystems are healthy.

### Response Content

The body reports overall `status` (`"ok"` or `"degraded"`), database and DLQ sweep task state, broker counters (active subscribers, maximum queue depth, slow consumers, overflow disconnects, duplicate connection rejections), `degraded_reasons` (empty when healthy) and lock-contention metrics under `metrics`. It also reports `terminal_failed_outbox` (the count of `dlq_outbox` rows in the terminal `failed` status, or `null` when the count query failed) and `last_dlq_sweep` (`{"result": "ok" | "failed" | "not_run", "time": <ISO-8601 string | null>}`), the outcome of the last background sweep cycle; the sweep state is kept in memory, so it reads `not_run` until the first cycle after a start. The body also reports `authz_sweep_task` (`running` or `stopped`) and `last_authz_sweep` (the same `result` and `time` shape) for the authorization sweep that removes expired authorization grants, kept in memory in the same way. `retention_task`, the `retention` snapshot, and the `signals` object are described under "Retention and Capacity Signals". The exact schema is in `scripts/eventbus/health_route.py`.

## Degraded Response

**HTTP 503 Service Unavailable**

Returned when one or more subsystems report degraded status.

### Response Schema

Same as success response, but with `status: "degraded"` and non-empty `degraded_reasons`.

HTTP 503 is returned for any degraded reason, including the capacity-only reasons (`subscribers_at_capacity`, `lock_wait_high`, `query_duration_high`, `slow_consumers_detected`, `broker_queue_backlog_high`) and the warning-level capacity/retention signals listed under "Retention and Capacity Signals". A 503 whose reasons are all capacity-only or warning-level signals still has `liveness` and `readiness` true, so it satisfies the deployment readiness gate; `db_unavailable`, `dlq_task_stopped`, and `authz_sweep_task_stopped` do not.

### DLQ cycle signals

The background DLQ task runs one cycle per interval: the orphan sweep, the outbox generation pass, and the reconciliation pass (`_dlq_loop` in `scripts/eventbus/app.py`). `/health` reports only the following, and everything else is written to the log:

| Item | Where | Meaning |
|---|---|---|
| `last_dlq_sweep.result` / `time` | `/health` | Outcome of the whole cycle: `failed` only when the cycle raised a database or file-system error, `ok` otherwise; `not_run` until the first cycle after a start. A failure of one event's artifact generation is isolated, recorded on its outbox row, and does not make the cycle `failed`. |
| `terminal_failed_outbox` | `/health` | Count of `dlq_outbox` rows in terminal `failed` status. |
| orphans swept, outbox processed/generated/failed, reconciliation counts (`rebuilt`, `failed`, `orphans`, `interrupted_tmp`, `mismatch`) | log only (WARNING when non-zero) | Not exposed by `/health` or any endpoint. |

### Possible Degraded Reasons

| Reason | Description |
|--------|-------------|
| `db_unavailable` | Database connectivity check failed |
| `dlq_task_stopped` | DLQ sweep background task has stopped |
| `dlq_outbox_failed` | Terminal-failed `dlq_outbox` rows exist (`terminal_failed_outbox` is greater than zero) |
| `dlq_sweep_failing` | The last background sweep cycle failed (`last_dlq_sweep.result` is `"failed"`) |
| `authz_sweep_task_stopped` | The authorization sweep background task has stopped; expired authorization grants stay active until the service restarts |
| `authz_sweep_failing` | The last authorization sweep cycle failed (`last_authz_sweep.result` is `"failed"`) |
| `broker_unavailable` | The event broker is not initialized |
| `broker_queue_backlog_high` | Queue backlog exceeds `backlog_health_threshold` |
| `slow_consumers_detected` | One or more slow consumers detected |
| `subscribers_at_capacity` | Active subscribers at configured capacity limit |
| `lock_wait_high` | Average DB lock wait time exceeds its threshold |
| `query_duration_high` | Average query duration exceeds its threshold |
| `retention_task_stopped` | The retention background task has stopped while `retention_enabled` is true; never emitted while retention is disabled |
| `db_size_high` | The `eventbus.sqlite` file size is at or above its warning threshold |
| `wal_size_high` | The WAL sidecar file size is at or above its warning threshold |
| `free_disk_low` | Free disk space on the database filesystem is at or below its warning threshold |
| `purge_lag_high` | Time since the last retention cycle is at or above its warning threshold |
| `retention_blocked_high` | Blocked Events exist while retention is enabled (critical when every retained Event is blocked) |
| `retention_last_result_failed` | The last retention cycle recorded a failed result (critical) or an unrecognized result (warning) |

## Health Tiers

The response includes two boolean health-tier fields:

| Field | Meaning |
|-------|---------|
| `liveness` | The DLQ sweep task and the authorization sweep task are both running (EventBus-specific; not the MCP server process-state flag described in [mcp_02_02](../22_mcp/mcp_02_02_startup-modes-and-health.md)). The retention task state is reported separately by `retention_task` and never flips liveness |
| `readiness` | The database is connectable (`check_db`) and no capacity/retention signal is at critical level |

`dlq_outbox_failed`, `dlq_sweep_failing`, and `authz_sweep_failing` are real failures: each returns HTTP 503 like every other degraded reason, but none changes `liveness` or `readiness`, so the readiness gate below still holds. They are not capacity-only reasons; they indicate stuck failed DLQ artifacts or a repeatedly failing sweep. A `null` `terminal_failed_outbox` adds no outbox reason; database connectivity is reported separately by `db_unavailable`.

`db_size_high`, `wal_size_high`, `free_disk_low`, `purge_lag_high`, `retention_blocked_high`, and `retention_last_result_failed` are signal-derived reasons: a warning level returns HTTP 503 with `readiness` still true, and only the critical levels of `db_size_high`, `free_disk_low`, `retention_blocked_high`, or `retention_last_result_failed` set `readiness` false, so `deploy/setup_services.sh` fails the deployment gate on those critical states in addition to `db_unavailable`, `dlq_task_stopped`, and `authz_sweep_task_stopped`. `retention_task_stopped` adds a degraded reason (HTTP 503) but changes neither tier.

The deployment readiness gate is `liveness and readiness` (`is_ready()` in `scripts/eventbus/health_route.py`); `deploy/setup_services.sh` reads exactly these two fields. The broker is not part of the gate. Schema integrity is checked at startup, not reported here.

## Retention and Capacity Signals

The `signals` object reports one of `ok`, `warning`, or `critical` for each implemented signal (ADR-006 Decision Detail 20). A non-`ok` level adds the signal name to `degraded_reasons` (HTTP 503); only a critical level of `db_size_high`, `free_disk_low`, `retention_blocked_high`, or `retention_last_result_failed` sets `readiness` false. Warning levels keep `readiness` true. With `retention_enabled` false the retention-derived signals read `ok` and `retention_task` reports `disabled`, because no purge has ever run. Threshold keys are documented in [eventbus_07_configuration-and-operations.md](eventbus_07_configuration-and-operations.md).

| Signal | Measurement | Threshold keys (warning / critical) | Critical flips readiness |
|--------|-------------|-------------------------------------|--------------------------|
| `db_size_high` | Size of `eventbus.sqlite` | `retention_db_size_warning_mb` / `retention_db_size_critical_mb` | Yes |
| `wal_size_high` | Size of `eventbus.sqlite-wal` | `retention_wal_size_warning_mb` / `retention_wal_size_critical_mb` | No |
| `free_disk_low` | Free disk space on the database filesystem (low-water direction; an unreadable filesystem reports `ok`) | `retention_free_disk_warning_mb` / `retention_free_disk_critical_mb` | Yes |
| `purge_lag_high` | Seconds since `retention_state.last_retention_at`; `ok` when no cycle has run yet | `retention_purge_lag_warning_seconds` / `retention_purge_lag_critical_seconds` | No |
| `retention_blocked_high` | Blocked Events vs retained Events from `count_blocked_events`: warning when blocked Events exist, critical when every retained Event is blocked (retention cannot progress) | none — structural | Yes |
| `retention_last_result_failed` | `retention_state.last_retention_result`: critical on `failed`, warning on any other unrecognized value | none — structural | Yes |

The `retention` object carries the reported snapshot: `earliest_available_seq`, `latest_available_seq`, `legal_hold`, `last_result`, `last_run_at`, `blocked_events`, `retained_events`; it is empty while retention is disabled or the state read fails.

Not implemented (stated gap, not a closed claim): the archived and dead-letter directory and audit-log sizes, the total event count, the purge-eligible count, and per-cycle deleted-event counts are not measured or reported. The age of the oldest retained event is not reported at all: `events` carries no EventBus-generated event timestamp and this feature adds none, so no age threshold or field exists.

- **Retention health state**: `retention_task` reports `disabled`, `running`, or `stopped`, separate from `dlq_task` and `authz_sweep_task`, so a stopped retention task is reported as `retention_task_stopped` and not as a DLQ or authorization failure. It is emitted only while `retention_enabled` is true.

## Metric Definitions

### Lock-wait vs Query Duration

`eventbus_db_lock_wait_time_seconds` measures time spent waiting for the database lock (from thread submit to lock acquisition). `eventbus_db_query_duration_seconds` measures DB-execution time while holding the lock (excludes lock wait) and is recorded also when the callback raises. These are independent measurements — `lock_wait_high` and `query_duration_high` compare against separate thresholds on separate metrics.

### Slow Consumer Metric

`eventbus_slow_consumer_current` is a gauge reporting the current number of slow consumers (not a cumulative counter). A consumer is slow when its queue depth reaches `slow_consumer_threshold`. The gauge is refreshed on every `/health` read and whenever a subscriber is removed (an unsubscribe or an overflow disconnect), and it is set to zero at shutdown. It is not refreshed when a queue drains on its own, so after a consumer recovers the gauge keeps its previous value until the next `/health` read or subscriber removal. Repeated `/health` polls do not inflate it, and the `slow_consumers` field in the `/health` body is always computed fresh.

## Keywords

- health endpoint
- degraded reasons
- HTTP 503
- monitoring
