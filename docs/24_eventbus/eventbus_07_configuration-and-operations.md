---
title: "Event Bus: Configuration and Operations"
area: eventbus
tags:
  - event-bus
  - configuration
  - environment-variables
  - config-fields
  - toml
  - bind-address
  - startup
  - security
  - public-bind
  - loopback
  - wildcard
  - health-check
  - http-status-codes
  - monitoring
  - degraded
  - consumer-id
  - offset-resume
  - reconnect
  - stability
  - delivery
  - verification
  - slow-consumer
  - reconnect-recovery
  - subscriber-count
  - dlq
  - dead-letter-queue
  - requeue
  - background-loop
  - sweep
related:
  - eventbus_00_document-guide.md
  - eventbus_01_system-overview.md
  - eventbus_03_dlq_operations.md
  - eventbus_06_persistence_schema_and_replay.md
  - adr_02_04_013_eventbus-authentication-authorization.md
  - eventbus_05_dlq_offsets_and_delivery_semantics.md
---

# Event Bus: Configuration and Operations

## Configuration

Loaded from a TOML file (default path defined in `scripts/eventbus/config.py`).

### Environment Variables

`EVENTBUS_CONFIG_PATH` selects the TOML file and `EVENTBUS_SCHEMA_PATH` selects the event envelope JSON Schema.

### Configuration Fields

The schema and defaults are defined in `scripts/eventbus/config.py::EventBusConfig`; `__post_init__()` holds the validation rules enforced at startup. The authorization model that the token fields implement is in `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md`. Operational constraints:

- `host` must be a loopback address (see Bind Address below).
- `auth_token` is required (startup fails if empty). It is a control-plane credential holding only the operator, monitoring, and admin roles. The shipped `config/eventbus.toml` stores it as an environment reference, so the credential comes from the operator environment at load time rather than from the deployed file (Explicit in code — `config/eventbus.toml`, `scripts/eventbus/config.py`). A token key written as `"${ENV:VAR_NAME}"` is resolved when the configuration is loaded: the value must be present in the environment, and an unset variable raises `ValueError` naming it, so a reference that resolves to nothing never reaches a running server. A reference that resolves to an empty string is rejected by the same non-empty rule as a literal empty value.
- `publisher_token`, `consumer_token`, `operator_token` and `monitoring_token` each grant exactly their own role when set. `admin_token` grants the operator, monitoring, and admin roles (`/admin/*`, DLQ, replay, health) and has no publisher or consumer role.
- `consumer_authorization` (`consumer_id` -> topics) is the only allowlist applied to the consumer-role token.
- `authz_max_ttl_seconds` must be greater than or equal to 1 (default 86400). It bounds the TTL an administrator may attach to newly granted authorization pairs on `POST /admin/topics/authorization`.
- `authz_sweep_interval_seconds` must be greater than or equal to 1.0 (default 60.0). It sets how often the authorization TTL expiry sweep runs. See Authorization TTL Expiry Sweep below.
- `slow_consumer_threshold` must be strictly less than `subscriber_queue_maxsize`, and `backlog_health_threshold` must be less than or equal to it. Invalid combinations fail startup with error messages naming both conflicting values.
- `sse_idle_timeout` closes a `/subscribe` connection that received no events within that period; `sse_heartbeat_interval` controls keep-alive comments.
- `publish_rate`, `subscriber_count` and `replay_batch_size` bound capacity and replay batch size.
- Retention and capacity keys (`scripts/eventbus/config.py`, shipped in `config/eventbus.toml`): `retention_enabled` (default `false` — the feature ships disabled; no purge runs until an operator flips it in a planned window), `retention_interval_seconds` (seconds between retention cycles, must be > 0, default 3600.0), `retention_db_size_warning_mb` / `retention_db_size_critical_mb` (MB; warning must be less than critical; defaults 256 / 1024), `retention_wal_size_warning_mb` / `retention_wal_size_critical_mb` (MB; warning less than critical; defaults 64 / 256), `retention_free_disk_warning_mb` / `retention_free_disk_critical_mb` (MB; warning must be greater than critical because less free disk is more severe; defaults 512 / 128), and `retention_purge_lag_warning_seconds` / `retention_purge_lag_critical_seconds` (seconds; warning less than critical; defaults 86400.0 / 604800.0). Every threshold value must be > 0 and the pair-order rules above are enforced in `__post_init__()` at startup. The gates these thresholds drive are described under Health Endpoint Semantics and in `eventbus_10_health_endpoint.md`.

### Token Distribution

`auth_token` and `admin_token` hold only the control-plane roles and no PUBLISHER or CONSUMER role (`docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md`), so they cannot publish, subscribe, ACK, or NACK even if a caller receives one. Give each caller only its own token:

| Caller | Token to give it | Never give it |
|---|---|---|
| Publisher process | `publisher_token` | `auth_token`, `admin_token` |
| Consumer process | `consumer_token` (its `consumer_authorization` mapping resolves to deny-all when empty) | `auth_token`, `admin_token` |
| Monitoring probe | `monitoring_token` | `auth_token`, `admin_token` |
| Operator (DLQ, replay) | `operator_token` | — |
| Administrator | `admin_token` | — |

Before deploying a publisher or consumer process, confirm that the token it is configured with (its environment or configuration file; the variable names are operator choices) is its own per-role token and differs from the `auth_token` and `admin_token` values in the Event Bus configuration file. For the shared control-plane credential, the shipped configuration (`config/eventbus.toml`) references one environment variable, so the supported way to change it is to change that variable in the operator environment file and restart; a hand-edited copy of the deployed configuration file is replaced by the next run of `deploy/deploy.sh`. (Explicit in code — `config/eventbus.toml`, `deploy/deploy.sh`) A Consumer process needs its own `consumer_token` with an explicit `consumer_authorization` mapping; an administrator who operates on Consumer state also needs a separate Consumer-scoped credential.

### Unsupported Keys

Startup fails if the configuration file contains any key not defined in `EventBusConfig`.

### Consumer Authorization

This section is the canonical definition of consumer authorization; other EventBus documents refer to it.

- **Subjects and allowlist.** `/subscribe`, `/events/{event_id}/ack`, and `/nack` admit only a CONSUMER-role token (`consumer_token`) whose authorizations cover the presented `consumer_id` and each requested topic; any other caller is rejected with HTTP 403. The allowlist is `consumer_authorization` (`consumer_id` -> topics) in `config/eventbus.toml` and applies to the CONSUMER-role token only. Startup rejects a `consumer_token` when `consumer_authorization` is absent (fail-closed); an empty mapping resolves to deny-all. `auth_token` and `admin_token` hold no CONSUMER role and are rejected on these routes; there is no bypass.
- **ACK and NACK.** The pair (`consumer_id`, topic of the event) is authorized before any delivery write (`authorize_event_pair` in `scripts/eventbus/ack_route.py`). For an event that does not exist the check uses `consumer_id` alone, so an ungranted consumer receives 403 and a granted one receives 404. The status table is in `eventbus_12_ack_nack_endpoints.md`. A `/subscribe` request without `topic` is narrowed to the granted topics.
- **Generations.** One immutable authorization generation is in force at a time. Every effective update publishes the next generation; a failed build publishes nothing and the previous generation stays in force.
- **Updates.** `POST /admin/topics/authorization` (ADMIN role) requires `consumer_authorization` and `expected_generation`; the optional `ttl_seconds` (0 < value <= `authz_max_ttl_seconds`) is validated before `expected_generation` is compared, so an invalid TTL is HTTP 422 even when the generation is stale. A stale `expected_generation`, or an update that loses a publish race, returns HTTP 409 `generation_conflict` and changes nothing. Updates are runtime-only and never persisted.
- **Expiry and restart.** TTL expiry and the restart baseline are defined below.

#### Authorization TTL Expiry Sweep

Temporary authorization grants expire on their own; no operator action is required.

- An admin update may attach a TTL to newly granted pairs, bounded by `authz_max_ttl_seconds`; carried-over pairs keep their previous expiry.
- A periodic sweep (interval `authz_sweep_interval_seconds`) removes expired grants by publishing an atomic removal generation, and emits one `log_authorization_change` audit record with `route="ttl_sweep"` and `target="ttl_expiry"` for each removal cycle that changed the authorization map.
- Generation-changing audit records carry `previous_generation` and `new_generation` fields in the record itself, so an operator can read any sweep or admin update as an explicit generation transition.
- A concurrent admin update that bumps the generation while a sweep cycle is building makes that cycle abort; the sweep retries on the next interval. No authorization state is lost and nothing is published twice.
- `ttl_sweep` and `startup` are non-route internal identifiers for the sweep loop and the startup baseline; every other audit record carries one of the registered path templates as its `route` value (`/health`, `/publish`, `/subscribe`, `/replay`, `/dlq`, `/dlq/{event_id}/requeue`, `/events/{event_id}/ack`, `/nack`, `/admin/topics/authorization`).

#### Restart and Authorization Baseline

- Runtime authorization overrides (admin updates and their TTL grants) are never persisted. After a restart the authorization map is exactly the configured baseline from `config/eventbus.toml`.
- Each startup publishes the baseline generation (generation 0; generation numbering restarts from the baseline after a restart — numbers are not carried over) and emits one `log_privileged_action` audit record with `consumer_id="system"`, `route="startup"`, `target="authz_baseline"`, whose `detail` carries the loaded baseline hash. This record is a startup baseline marker, not a security event.
- Audit records correlate across restarts through that baseline hash (the hash is an opaque fingerprint, not configuration content).

---

## Bind Address and Start Command

### Bind Address

Event Bus enforces loopback-only binding unconditionally — there is no
override. Binding to anything other than loopback is not permitted.

**Address Classification** (`_is_public_host()`, `scripts/eventbus/config.py`):
- Loopback (IPv4 and IPv6) — Allowed
- Everything else (private-LAN, wildcard, other public
  addresses, hostnames) — Raises `ValueError` at config-construction time

`EventBusConfig` also verifies the actual bound socket address matches
loopback immediately after startup (`_main()`'s post-start check), as a
defense-in-depth confirmation independent of the config-time validation
above.

### Start Command

```bash
# Token references in the configuration are resolved when it is loaded, so the referenced
# variable must already be present in the environment before this command runs.
EVENTBUS_CONFIG_PATH=<path-to-eventbus.toml> python -m eventbus.app
```

Do not start the server with `uvicorn` directly. Starting through `python -m eventbus.app` is required because it runs the post-start loopback verification, which a direct `uvicorn` invocation bypasses (see `eventbus_06_persistence_schema_and_replay.md`).

The Event Bus process has no dependency on the remote LLM services (`embed-llm`, `agent-llm`). `deploy/setup_services.sh` withholds its launch only when `agent-llm` fails the health gate, or when either service fails under `LLM_GATE_STRICT=1`; an unreachable `embed-llm` alone does not prevent it.

The shipped `config/eventbus.toml` stores the shared control-plane credential as an environment reference. Configuration loading aborts with a `ValueError` naming the variable when it is unset, and the deployment script reports the same missing variable in its `[FATAL]` list before launching the process. (Explicit in code — `scripts/eventbus/config.py`, `config/eventbus.toml`, `deploy/setup_services.sh`)

---

## Health Endpoint Semantics

HTTP 200 = `ok`, otherwise = HTTP 503 + `status: "degraded"` + component details. An `unhealthy` state does not exist. A 503 indicates a degraded state, not a process shutdown.

The two consumers of `/health` use different signals:

- **Monitoring and alerting** use the HTTP status as the degraded indicator and `degraded_reasons` to find the cause. A 503 whose reasons are only capacity-level or warning-level signals is an alert, not a stop condition: the service still serves requests.
- **The deployment gate** (`deploy/setup_services.sh`) does not use the HTTP status. It requires the body fields `liveness` and `readiness` both to be true. A 503 with both true passes the gate; `db_unavailable`, `dlq_task_stopped`, `authz_sweep_task_stopped`, and the critical capacity and retention levels set one of them to false.

The definition of each reason, tier, and signal level is in `eventbus_10_health_endpoint.md`; do not treat a 503 alone as a failed start.

---

Retention and capacity signals (`signals`, `retention`, `retention_task` in the response body), and the warning versus critical readiness behavior, are described in `eventbus_10_health_endpoint.md`.

## Batched Replay Design

Initial replay is performed in bounded, configurable batches rather than a single unbounded `.fetchall()` call. This prevents memory exhaustion during large replays and reduces database lock contention by releasing and reacquiring `_db_lock` between batches.

### Capacity Limits

Capacity is governed by `subscriber_count` and `publish_rate` (see Configuration Fields). No replay-size limit or latency objective is defined.

### Metrics

Database-lock contention (`eventbus_db_lock_*`, `eventbus_db_query_duration_seconds`) and slow-consumer (`eventbus_slow_consumer_current`, a gauge) metrics are Prometheus in-process metrics. The service does not serve a Prometheus scrape endpoint; `/health` reports lock wait and query duration averages and the contention total under its `metrics` sub-object, and reports `slow_consumers_detected` when a subscriber's queue depth reaches `slow_consumer_threshold`.

---

## Consumer ID Stability

The Client specifies the Consumer ID via the `consumer_id` parameter; it is not automatically generated by the server. Use a stable ID that persists across restarts. Do not use volatile IDs like PIDs. A second concurrent `/subscribe` connection with the same ID is rejected with HTTP 409; see `eventbus_05_dlq_offsets_and_delivery_semantics.md` (Consumer ID Collision Risk) for what the server does and does not detect.

See `eventbus_03_dlq_operations.md` for the Subscribe/Ack protocol and `eventbus_06_persistence_schema_and_replay.md` for offset persistence details.

---

## Delivery Operations

### Verifying Delivery

Verify live push using `GET /subscribe?consumer_id=test`. Events should be received within one loop tick after publishing.

### Monitoring Slow Consumers

A subscriber queue holding at least `slow_consumer_threshold` events is considered slow. This value is configurable via the `slow_consumer_threshold` field in the Event Bus TOML configuration. This can be verified via the health endpoint:

- `slow_consumers > 0` → `degraded`
- `max_queue_depth >= backlog_health_threshold` → `broker_queue_backlog_high`

If a subscriber queue becomes full (`subscriber_queue_maxsize`), the broker disconnects that subscriber. The consumer must reconnect and replay from SQLite.

Threshold validation rules are defined in Configuration Fields above.

### Recovery on Reconnection

See [Resume Behavior](eventbus_05_dlq_offsets_and_delivery_semantics.md#resume-behavior) in the DLQ, offsets and delivery semantics document.

### Subscriber Count

When the count is 0, the broker is idle. Events remain in SQLite and are available for replay upon the next connection.

---

## DLQ Operations

### DLQ File Creation

Promotion is DB-only: neither inline `/nack` processing nor the background sweep loop writes files; each updates the event row state. The DLQ JSON file at `{deadletter_dir}/{event_id}.json` is generated by the DLQ outbox worker (`process_outbox`). The background sweep loop serves as a safety net for promotions that inline `/nack` gating did not perform.

### Requeue

`POST /dlq/{event_id}/requeue` uses the lineage model: it inserts a new event row (`redelivered_from` set to the original); the original row's `dlq_at` is preserved, and the original DLQ JSON file stays in place. See `eventbus_04_dlq_endpoint.md` (Requeue effects).

### Monitoring

Sweep and outbox state is reported by `/health`: `last_dlq_sweep` (`ok`, `failed`, or `not_run`, with its time), `terminal_failed_outbox`, and the degraded reasons `dlq_task_stopped`, `dlq_sweep_failing`, and `dlq_outbox_failed` (see `eventbus_10_health_endpoint.md`). The orphan count of a sweep is written to the log only. The size of the dead-letter directory is one of the capacity measurements listed under Retention and Capacity Operations.

## Retention and Capacity Operations

This section is the operator view of ADR-006 Decision Detail 20. Retention itself is defined in `eventbus_05_dlq_offsets_and_delivery_semantics.md`. The retention task, the config thresholds, and the health signals below are implemented; the verified-archive bounded-growth rule and the WAL checkpoint around retention work are stated gaps, not implemented behavior.

### Retention Task

Retention runs as a dedicated maintenance task (`retention_loop` in `scripts/eventbus/retention.py`), separate from the DLQ repair loop and from the authorization TTL sweep, and it has its own health state (`retention_task`). The cycle interval is `retention_interval_seconds`; each cycle purges at most one eligible Event (see `eventbus_06_persistence_schema_and_replay.md`). The task ships disabled: `retention_enabled = false` is the shipped default, the task stays inert while disabled, and no purge runs until an operator flips the flag in a planned maintenance window. No manual deletion procedure is supported.

### Enabling retention on an existing deployment

The current `schema.sql` includes the retention tables, which changes the canonical shape checked by the shared fingerprint. `open_db()` at service startup refuses an existing `eventbus.sqlite` created without them, leaving the file untouched. The operator archives the refused database, removes or renames it, and recreates it from the current schema (`python -m eventbus.db_tools ensure`; Recreate procedure in `eventbus_06_persistence_schema_and_replay.md`), keeping `retention_enabled` false until the maintenance window is planned. The archived original database is the restore point.

### Capacity Measurements

The measurements are the size of `eventbus.sqlite`, the size of its WAL file, the size of the verified archives, the size of the dead-letter directory, the size of the structured audit logs, and the free disk space. The audit logs are operational logs outside `eventbus.sqlite`; their destination is defined by the deployment, not by the EventBus configuration. The health endpoint reports the database size, the WAL size, and the free disk space as signals (`db_size_high`, `wal_size_high`, `free_disk_low`); the archive, dead-letter directory, and audit-log sizes remain unmeasured and unreported. Warning and critical levels, and the readiness behavior at each level, are described in `eventbus_10_health_endpoint.md`.

### Backup and Archive Retention

Implemented: `python -m eventbus.db_tools rotate` writes a verified archive of `eventbus.sqlite` through the SQLite backup API, which is the supported way to take a consistent copy while the database is in use; `verify` checks integrity and the canonical shape.

Required but not implemented: a bounded-growth rule for verified archives by generation, age, and total size, with a minimum number of verified recovery generations kept and the latest verified recovery candidate protected from cleanup (see `eventbus_05_dlq_offsets_and_delivery_semantics.md`, DLQ Artifact and Archive Lifecycle). No such rule or values exist, and no retention logic exists in `scripts/eventbus/` or `scripts/db/rotation.py`.

### WAL Checkpoint

Required but not implemented: a WAL checkpoint around retention work and at shutdown, so that the WAL file does not hold purged data and the database size reflects the retained history (ADR-008 WAL requirement). No checkpoint code ships with the retention task or the shutdown sequence. The only checkpoint in the documented procedures is the manual `PRAGMA wal_checkpoint(TRUNCATE)` of the controlled restart in `eventbus_06_persistence_schema_and_replay.md`.

## Shutdown

`lifespan()` delegates shutdown to `_shutdown_lifespan()` in `scripts/eventbus/app.py`, which the test suite also calls, so production and tests run the same sequence:

1. Set the shutdown flag. From this point `run_with_db_lock()` refuses new database work, including from a worker that was admitted earlier but acquires the lock afterwards (it exits with the shutdown error and runs no SQL).
2. Cancel and await the DLQ sweep task, the authorization sweep task, and the retention task. A sweep already running on its worker thread is not interrupted by the cancellation. The retention task stops between cycles, and a purge unit commits in one transaction, so a purge is never left half deleted.
3. Shut down the broker.
4. Acquire the database lock (`get_db_lock()`) within `_SHUTDOWN_DB_LOCK_TIMEOUT_SECONDS` (5.0 s). The lock is held by any worker still running SQL, so acquiring it proves that none remains.
5. Close the shared connection, clear the shared connection reference so a later lookup raises its not-initialized error, and release the lock.

**Connection-ownership rule:** the shared SQLite connection (`app.state.db`, opened by `open_db()`) is never closed while any worker — a sweep thread, a route-handler worker thread, or an SSE task — may still execute SQL against it. If the lock cannot be acquired within the bound, shutdown raises and does not close the connection (refuse-to-close); there is no close-on-timeout fallback. The bound must stay compatible with the process-manager stop timeout. The rule is recorded in `adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md`. The operator tools (`eventbus.db_tools`) open their own connections and are not part of this sequence.

## Validation

The CI workflow runs lint checks, type checks, and the test suite for `scripts/`, so the health, ACK/NACK, and DLQ tests under `tests/eventbus/` run on every change.

## Keywords

- event-bus
- configuration
- environment-variables
- config-fields
- toml
- bind-address
- startup
- security
- public-bind
- loopback
- wildcard
- health-check
- http-status-codes
- monitoring
- degraded
- consumer-id
- offset-resume
- reconnect
- stability
- delivery
- verification
- slow-consumer
- reconnect-recovery
- subscriber-count
- dlq
- dead-letter-queue
- requeue
- background-loop
- sweep
