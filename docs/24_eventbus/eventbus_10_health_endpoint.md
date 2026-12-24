---
title: Health Endpoint
tags: [api-reference, health, monitoring]
area: eventbus
related:
  - eventbus_02_api-reference-index.md
  - eventbus_07_configuration-and-operations.md
  - adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md
  - adr_02_04_013_eventbus-authentication-authorization.md
---

# Health Endpoint

## Overview

`GET /health` reports the health of the EventBus service: database connectivity, broker state, the DLQ sweep task, the authorization sweep task, and the retention and capacity signals. This document is the canonical description of the health reasons, the health tiers, and the deployment readiness gate. Retention and capacity decisions are owned by [ADR-006](../10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md) (Decision Detail 20, INV-22); the authorization model is owned by [ADR-013](../10_adr/adr_02_04_013_eventbus-authentication-authorization.md). Configuration is in [eventbus_07_configuration-and-operations.md](eventbus_07_configuration-and-operations.md).

## Authentication

The Monitoring role is required: send the monitoring token as a Bearer credential in the Authorization header.

## Responses

- **HTTP 200**: every subsystem is healthy; `status` is `"ok"`.
- **HTTP 503**: one or more degraded reasons exist; `status` is `"degraded"` and `degraded_reasons` is non-empty. A 503 means degraded, not shut down. It is returned for any degraded reason, whether the reason is a real failure, a capacity condition, or a warning-level signal.

The body carries the overall `status`, database and task state, broker counters, `degraded_reasons`, lock-contention metrics, the `liveness` and `readiness` tiers, the DLQ cycle signals, the authorization sweep signals, and the retention and capacity signals described below. The response schema is defined by the health route implementation and is not restated here.

### DLQ cycle signals

The background DLQ task runs one cycle per interval (orphan sweep, outbox generation, reconciliation). `/health` reports only two of its results; everything else, including the per-cycle counts, is written to the log and is not exposed by any endpoint.

| Item | Meaning |
|---|---|
| `last_dlq_sweep` (`result`, `time`) | Outcome of the whole cycle: `failed` only when the cycle raised a database or file-system error, `ok` otherwise, `not_run` until the first cycle after a start. A failure to generate one event's artifact is isolated on its outbox row and does not make the cycle `failed`. |
| `terminal_failed_outbox` | Count of outbox rows in the terminal `failed` status, or `null` when the count query failed. |

### Authorization sweep signals

`authz_sweep_task` (`running` or `stopped`) and `last_authz_sweep` (`result`, `time`, same shape as `last_dlq_sweep`) report the sweep that removes expired authorization grants. Both are kept in memory and read `not_run` until the first cycle after a start.

Current behavior of expired grants: the sweep is the only mechanism that removes an expired grant, and a failed or stopped sweep leaves the previous authorization generation in force. An expired grant therefore stays effective until a later sweep cycle succeeds or, after a stop, until the service restarts. ADR-013 Decision Detail 19 approves this rule: a failing cycle adds `authz_sweep_failing` (HTTP 503) without changing `liveness` or `readiness`, a stopped task (`authz_sweep_task_stopped`) fails `liveness` and the deployment gate, and sustained `authz_sweep_failing` is an actionable monitoring condition.

## Degraded Reasons

| Reason | Description |
|--------|-------------|
| `db_unavailable` | The database connectivity check failed |
| `dlq_task_stopped` | The DLQ sweep background task has stopped |
| `dlq_outbox_failed` | Terminal-failed outbox rows exist (`terminal_failed_outbox` is greater than zero) |
| `dlq_sweep_failing` | The last DLQ cycle failed |
| `authz_sweep_task_stopped` | The authorization sweep task has stopped; expired grants stay effective until the service restarts |
| `authz_sweep_failing` | The last authorization sweep cycle failed; expired grants stay effective until a later cycle succeeds |
| `broker_unavailable` | The event broker is not initialized. Known gap: this reason is never reported, because `/health` raises an error first when the broker is missing |
| `broker_queue_backlog_high` | The queue backlog exceeds the configured backlog threshold |
| `slow_consumers_detected` | One or more subscribers are slow |
| `subscribers_at_capacity` | Active subscribers are at the configured capacity |
| `lock_wait_high` | The windowed average database lock wait exceeds its threshold |
| `query_duration_high` | The windowed average query duration exceeds its threshold |
| `retention_task_stopped` | The retention task has stopped while retention is enabled; never emitted while retention is disabled |
| `db_size_high`, `wal_size_high`, `free_disk_low`, `purge_lag_high`, `retention_blocked_high`, `retention_last_result_failed` | Signal-derived reasons; see Retention and Capacity Signals |

## Health Tiers and the Deployment Gate

The HTTP status and the deployment gate are different signals. Monitoring uses the HTTP status and `degraded_reasons`. The deployment gate does not use the HTTP status: it requires the body fields `liveness` and `readiness` both to be true, and the deployment script reads exactly these two fields. The broker is not part of the gate, and schema integrity is checked at startup, not reported here.

| Field | Meaning |
|-------|---------|
| `liveness` | The DLQ sweep task and the authorization sweep task are both running. This is EventBus-specific and is not the MCP server process-state flag described in [mcp_02_02](../22_mcp/mcp_02_02_startup-modes-and-health.md). The retention task is reported separately by `retention_task` and never changes liveness. |
| `readiness` | The database is connectable and no capacity or retention signal is at critical level. |

| Condition | HTTP | `liveness` | `readiness` | Passes the gate |
|---|---|---|---|---|
| Healthy | 200 | true | true | Yes |
| `db_unavailable` | 503 | unchanged | false | No |
| `dlq_task_stopped`, `authz_sweep_task_stopped` | 503 | false | unchanged | No |
| Critical level of `db_size_high`, `free_disk_low`, `retention_blocked_high`, or `retention_last_result_failed` | 503 | true | false | No |
| `dlq_outbox_failed`, `dlq_sweep_failing`, `authz_sweep_failing` | 503 | true | true | Yes |
| Capacity-only reasons, warning-level signals, `broker_unavailable`, `retention_task_stopped` | 503 | true | true | Yes |

`dlq_outbox_failed`, `dlq_sweep_failing`, and `authz_sweep_failing` are real failures (stuck DLQ artifacts or a repeatedly failing sweep), not capacity conditions, but they do not stop a deployment. A `null` `terminal_failed_outbox` adds no outbox reason; database connectivity is reported separately by `db_unavailable`. A 503 alone is not a failed start.

## Retention and Capacity Signals

The `signals` object reports `ok`, `warning`, or `critical` for each implemented signal (ADR-006 Decision Detail 20). A non-`ok` level adds the signal name to `degraded_reasons`. Warning levels keep `readiness` true; only the critical levels marked below set it false. With retention disabled the retention-derived signals read `ok` and `retention_task` reports `disabled`, because no purge has run. Each threshold pair (warning, critical) is a configuration setting documented in [eventbus_07_configuration-and-operations.md](eventbus_07_configuration-and-operations.md).

| Signal | Measurement | Critical flips readiness |
|--------|-------------|--------------------------|
| `db_size_high` | Size of the database file | Yes |
| `wal_size_high` | Size of the WAL sidecar file | No |
| `free_disk_low` | Free disk space on the database filesystem (low-water direction; an unreadable filesystem reports `ok`) | Yes |
| `purge_lag_high` | Time since the last retention cycle; `ok` when no cycle has run yet | No |
| `retention_blocked_high` | Blocked Events against retained Events: warning when blocked Events exist, critical when every retained Event is blocked (retention cannot progress); structural, with no threshold setting | Yes |
| `retention_last_result_failed` | Result of the last retention cycle: critical on `failed`, warning on any other unrecognized value; structural, with no threshold setting | Yes |

`retention_task` reports `disabled`, `running`, or `stopped`, separately from the DLQ and authorization sweep tasks, so a stopped retention task is reported as `retention_task_stopped` and never as a DLQ or authorization failure. The `retention` object carries the reported snapshot (the replay floor, the latest available sequence, the legal-hold flag, the last result and run time, and the blocked and retained Event counts); it is empty while retention is disabled or the state read fails.

Not implemented (a stated gap, not a closed claim): the archive and dead-letter directory sizes, the audit-log sizes, the total event count, the purge-eligible count, and per-cycle deleted-event counts are not measured or reported. The age of the oldest retained event is not reported either: events carry no EventBus-generated timestamp, so no age threshold or field exists.

## Metric Semantics

- Lock wait and query duration are independent measurements: lock wait is the time spent waiting for the database lock, and query duration is the execution time while holding it (also recorded when the callback raises). `lock_wait_high` and `query_duration_high` compare against separate thresholds.
- `lock_wait_high` and `query_duration_high` compare the windowed average against their thresholds. The window is the interval between successive `/health` reads, so the practical window equals the monitoring cadence and a long gap between reads covers a longer span. The first read establishes the baseline and reports `0.0` with no window-based reason; classification starts at the second read. A window with no new observation has no window value, so a reason raised by a burst clears on the next read once traffic is quiet, which is the intended recovery behaviour. These two reasons do not use the per-process lifetime average; `lock_contention_total` stays cumulative.
- The slow-consumer gauge reports the current number of slow consumers, not a cumulative count. It is refreshed on every `/health` read and whenever a subscriber is removed, and is zero at shutdown; it is not refreshed when a queue drains by itself, so it can keep a previous value until the next read or removal. The `slow_consumers` field in the body is always computed fresh.

## Keywords

- health endpoint
- degraded reasons
- HTTP 503
- monitoring
