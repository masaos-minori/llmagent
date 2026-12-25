---
title: "EventBus: Configuration and Operations"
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
  - eventbus_10_health_endpoint.md
  - adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md
  - adr_02_05_008_db-sqlite-store-separation.md
---

# EventBus: Configuration and Operations

This document is the operator view of EventBus configuration and operation. The decisions behind it are owned by the ADRs: persistence, retention, and the loopback bind by [ADR-006](../10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md), authentication and authorization by [ADR-013](../10_adr/adr_02_04_013_eventbus-authentication-authorization.md), and database recovery by [ADR-020](../10_adr/adr_02_05_020_db-sqlite-store-recovery.md). This document does not redefine them.

## Configuration

The configuration is loaded from a TOML file. `EVENTBUS_CONFIG_PATH` selects the file and `EVENTBUS_SCHEMA_PATH` selects the event envelope JSON Schema. The complete key list, the default values, and the startup validation rules are defined by the EventBus configuration definition and the shipped `config/eventbus.toml`; they are not enumerated here. Operational constraints:

- `host` must be a loopback address (see Bind Address below).
- `auth_token` is required: startup fails when it is empty. It is a control-plane credential that holds only the operator, monitoring, and admin roles. The shipped configuration stores it as an environment reference, so the credential comes from the operator environment at load time and not from the deployed file. A token written as `"${ENV:VAR_NAME}"` is resolved when the configuration is loaded: an unset variable fails startup with an error naming it, and a reference that resolves to an empty string is rejected like an empty literal.
- `publisher_token`, `consumer_token`, `operator_token`, and `monitoring_token` each grant exactly their own role. `admin_token` grants the operator, monitoring, and admin roles and has no publisher or consumer role.
- `consumer_tokens` (`consumer_id` to token) gives each consumer its own credential, which carries only that consumer's authorizations. The shared `consumer_token` cannot identify a consumer, so it is accepted only while `consumer_authorization` names at most one `consumer_id`: otherwise startup fails, and an admin update that would create that state returns HTTP 422 and changes nothing.
- `slow_consumer_threshold` must be strictly less than `subscriber_queue_maxsize`, and `backlog_health_threshold` must not exceed it. An invalid combination fails startup with an error naming both conflicting values.
- `sse_idle_timeout` closes a `/subscribe` connection that receives no events within the period, and `sse_heartbeat_interval` controls the keep-alive comments. `replay_batch_size` bounds the replay batch size. `subscriber_count` caps the concurrent subscribers: `/subscribe` answers 503 to a new one at the cap (a consumer that is already connected still gets 409), and the health report shows `subscribers_at_capacity`. Raise the value when more consumers connect. No publish rate limit exists.
- Retention is controlled by `retention_enabled` and `retention_interval_seconds`. The feature ships disabled (see Retention Task). The capacity and retention thresholds come in warning and critical pairs for the database size, the WAL size, the free disk space, and the purge lag; each pair must be ordered so that the warning level is reached first (for the free disk space, the warning value is greater than the critical value because less free space is more severe), and every value must be positive. The signals these thresholds drive are described in [eventbus_10_health_endpoint.md](eventbus_10_health_endpoint.md).
- Startup fails when the configuration file contains a key that the configuration does not define.
- Startup rejects a malformed value in a numeric setting: a `true` or `false` where a number is required, or a NaN or Infinity, fails with an error naming the offending key or setting. A malformed `consumer_authorization` mapping (a value that is not a list of strings, or a non-string key) fails the same way. Valid configurations, boundary-valid values, and `"${ENV:VAR_NAME}"` token references load unchanged.

While the service drains for shutdown, a request that needs the database is refused with HTTP 503 (`error` = `draining`); the caller retries after the restart. A `/subscribe` stream that is already open ends instead, and the consumer resumes from its offset.

### Token Distribution

`auth_token` and `admin_token` cannot publish, subscribe, ACK, or NACK even if a caller receives one (ADR-013). Give each caller only its own token:

| Caller | Token to give it | Never give it |
|---|---|---|
| Publisher process | `publisher_token` | `auth_token`, `admin_token` |
| Consumer process | its own entry of `consumer_tokens`, or `consumer_token` when it is the only consumer | `auth_token`, `admin_token` |
| Monitoring probe | `monitoring_token` | `auth_token`, `admin_token` |
| Operator (DLQ, replay) | `operator_token` | none |
| Administrator | `admin_token` | none |

Before deploying a publisher or consumer process, confirm that its configured token is its own per-role token and differs from the `auth_token` and `admin_token` values in the EventBus configuration. The supported way to change the shared control-plane credential is to change its environment variable in the operator environment file and restart; a hand-edited copy of the deployed configuration is replaced by the next deployment. A consumer process needs its own credential with an explicit `consumer_authorization` mapping, and an administrator who operates on consumer state needs a separate consumer-scoped credential.

### Consumer Authorization

ADR-013 owns the authorization decisions. This section is the operator view of how they are configured and observed; other EventBus documents refer here for it.

- **Subjects and allowlist.** `/subscribe`, `/events/{event_id}/ack`, and `/nack` admit only a consumer-role token whose authorizations cover the presented `consumer_id` and each requested topic; any other caller is rejected with HTTP 403. The only allowlist is `consumer_authorization` (`consumer_id` to topics), which applies to consumer-role tokens only. Startup rejects `consumer_token` or `consumer_tokens` when `consumer_authorization` is absent (fail-closed), and an empty mapping resolves to deny-all. `auth_token` and `admin_token` hold no consumer role and are rejected on these routes; there is no bypass.
- **ACK and NACK.** The pair (`consumer_id`, topic of the event) is authorized before any delivery write. For an event that does not exist the check uses `consumer_id` alone, so an ungranted consumer receives 403 and a granted one receives 404. The status table is in [eventbus_12_ack_nack_endpoints.md](eventbus_12_ack_nack_endpoints.md). A `/subscribe` request without `topic` is narrowed to the granted topics.
- **Established streams.** A grant is evaluated when a `/subscribe` request is opened. Removing or expiring a grant does not close an SSE stream that is already open; the change takes effect at the next `/subscribe` (ADR-013 Decision Detail 20).
- **Generations.** One immutable authorization generation is in force at a time. Every effective update publishes the next generation; a failed build publishes nothing and the previous generation stays in force.
- **Updates.** `POST /admin/topics/authorization` (admin role) requires `consumer_authorization` and `expected_generation`. The optional `ttl_seconds` (greater than 0 and at most `authz_max_ttl_seconds`) is validated before `expected_generation` is compared, so an invalid TTL is HTTP 422 even when the generation is stale. A stale `expected_generation`, or an update that loses a publish race, returns HTTP 409 `generation_conflict` and changes nothing.

#### Authorization TTL Expiry Sweep

Temporary authorization grants expire on their own; no operator action is required.

- An admin update may attach a TTL to newly granted pairs, bounded by `authz_max_ttl_seconds`; carried-over pairs keep their previous expiry.
- A periodic sweep, run every `authz_sweep_interval_seconds`, removes expired grants by publishing an atomic removal generation, and writes one authorization-change audit record for each cycle that changed the authorization map. Authorization-change audit records carry the previous and the new generation, so an operator can read any sweep or admin update as an explicit generation transition. These records, like every privileged-action record, are logged at INFO to the service log; the `python -m eventbus.app` entry point configures the handler. Authentication-failure records are logged at WARNING.
- A concurrent admin update that bumps the generation while a cycle is building makes that cycle abort; the sweep retries on the next interval. No authorization state is lost and nothing is published twice.
- The sweep is the only mechanism that removes an expired grant. The effect of a failed or stopped sweep and its `/health` reporting are described in [eventbus_10_health_endpoint.md](eventbus_10_health_endpoint.md).

#### Restart and Authorization Baseline

- Runtime authorization overrides (admin updates and their TTL grants) are never persisted. After a restart the authorization map is exactly the configured baseline.
- Each startup publishes the baseline generation (generation numbering restarts from the baseline; numbers are not carried over) and writes one privileged-action audit record, identified as a startup baseline marker, that carries the loaded baseline hash. The record is a marker, not a security event, and audit records correlate across restarts through the hash, which is an opaque fingerprint and not configuration content.

---

## Bind Address and Start Command

### Bind Address

The EventBus binds to loopback only, unconditionally; there is no override (ADR-006). Loopback addresses (IPv4 and IPv6) are allowed; every other address (private LAN, wildcard, other public addresses, hostnames) is rejected at configuration time. After startup the actual bound socket address is verified to be loopback again, as a defense-in-depth check independent of the configuration check.

### Start Command

```bash
# Token references in the configuration are resolved when it is loaded, so the referenced
# variable must already be present in the environment before this command runs.
EVENTBUS_CONFIG_PATH=<path-to-eventbus.toml> python -m eventbus.app
```

Do not start the server with `uvicorn` directly: that bypasses the post-start loopback verification that `python -m eventbus.app` runs.

The EventBus process has no dependency on the remote LLM services. The deployment script withholds its launch only when the agent LLM service fails the health gate, or when either LLM service fails in strict mode; an unreachable embedding service alone does not prevent it. When the shared control-plane credential reference is unset, the deployment script reports the variable before launching the process.

---

## Health Endpoint Semantics

A 503 from `/health` means degraded, not a process shutdown, and an `unhealthy` state does not exist. A 503 whose reasons are only capacity-level or warning-level signals is an alert, not a stop condition: the service still serves requests. The degraded reasons, health tiers, and the deployment gate (which does not use the HTTP status) are defined in [eventbus_10_health_endpoint.md](eventbus_10_health_endpoint.md).

---

## Batched Replay Design

Initial replay is performed in bounded, configurable batches rather than one unbounded read. This prevents memory exhaustion during large replays and reduces database lock contention by releasing and reacquiring the database lock between batches.

`GET /metrics` (Monitoring role) serves the in-process Prometheus metrics, including the publish, ACK, NACK, DLQ promotion, database-lock contention, and slow-consumer metrics; `/health` reports the lock-wait and queue values that drive its status.

---

## Consumer ID Stability

Use a stable ID that persists across restarts and never a volatile one; a second concurrent `/subscribe` connection with the same ID is rejected with HTTP 409. See Consumer Identity in `eventbus_05_dlq_offsets_and_delivery_semantics.md` for what the server does and does not detect.

---

## Delivery Operations

### Verifying Delivery

Verify live push with `GET /subscribe?consumer_id=test`. Events should arrive within one loop tick after publishing.

### Monitoring Slow Consumers

Slow-consumer and queue-overflow behavior and their `/health` reasons are in Backpressure of `eventbus_05_dlq_offsets_and_delivery_semantics.md`; the threshold validation rules are under Configuration.

### Recovery on Reconnection

See [Resume Behavior](eventbus_05_dlq_offsets_and_delivery_semantics.md#resume-behavior).

### Subscriber Count

When the count is 0 the broker is idle. Events remain in SQLite and are available for replay on the next connection.

---

## DLQ Operations

### DLQ File Creation

Promotion is database-only; the DLQ outbox worker generates the JSON file afterwards (see `eventbus_03_dlq_operations.md`).

### Requeue

`POST /dlq/{event_id}/requeue` uses the lineage model and leaves the original DLQ JSON file in place; see `eventbus_04_dlq_endpoint.md` (Requeue effects).

### Monitoring

Sweep and outbox state is reported by `/health` (`last_dlq_sweep`, `terminal_failed_outbox`, and the reasons `dlq_task_stopped`, `dlq_sweep_failing`, and `dlq_outbox_failed`; see [eventbus_10_health_endpoint.md](eventbus_10_health_endpoint.md)). The orphan count of a sweep is written to the log only.

## Retention and Capacity Operations

This section is the operator view of ADR-006 Decision Detail 20. Retention itself is defined in `eventbus_05_dlq_offsets_and_delivery_semantics.md`. The retention task, its configuration thresholds, and the health signals are implemented; the verified-archive bounded-growth rule and the WAL checkpoint around retention work are stated gaps, not implemented behavior.

### Retention Task

Retention runs as a dedicated maintenance task, separate from the DLQ repair loop and the authorization sweep, with its own health state (`retention_task`). The task ships disabled and stays inert while disabled; no purge runs until an operator enables it in a planned maintenance window. No manual deletion procedure is supported.

### Enabling Retention on an Existing Deployment

The current schema includes the retention tables, which changes the canonical shape checked at startup. A database created without them is refused at startup and left untouched (fail-closed, ADR-020). Recovery is a manual operator action, never automatic: the operator archives the refused database and recreates it from the current schema, and the old data is not carried over; the archived original is the restore point. Keep retention disabled until the maintenance window is planned. The procedure and its commands are in [db_03](../41_db/db_03_architecture_and_schema-migration-and-scaling.md) (Archive-and-Recreate Runbook) and [db_07](../41_db/db_07_api_and_operations-recovery-and-reference.md) (DB Recreation Procedure).

### Capacity Measurements

The intended measurements are the database size, the WAL size, the verified-archive size, the dead-letter directory size, the structured audit-log size, and the free disk space. The audit logs are operational logs outside the EventBus database; their destination is defined by the deployment. Which of these `/health` measures, the signal levels, and their readiness effect are in [eventbus_10_health_endpoint.md](eventbus_10_health_endpoint.md).

### Backup and Archive Retention

Implemented: the EventBus database tool writes a verified, WAL-consistent archive through the SQLite backup API, which is the supported way to take a consistent copy while the database is in use, and verifies integrity and the canonical shape; its use is in the DB operations documents above.

Required but not implemented: a bounded-growth rule for verified archives (see DLQ Artifact and Archive Lifecycle in `eventbus_05_dlq_offsets_and_delivery_semantics.md`). No such rule or values exist.

### WAL Checkpoint

Implemented: `db_tools rotate` checkpoints the WAL before it takes the verified backup copy, as approved by `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md` (Store Lifecycle Matrix); details are in `docs/24_eventbus/eventbus_06_persistence_schema_and_replay.md` (Recovery Conditions).

Required but not implemented: a WAL checkpoint around retention work and at shutdown, so that the WAL file does not hold purged data and the database size reflects the retained history (ADR-008 WAL requirement). No periodic checkpoint timing and no shutdown checkpoint are approved, and no such rule or values exist.

## Shutdown

Shutdown runs one sequence, shared by production and the test suite:

1. Set the shutdown flag. From this point new database work is refused, including work from a worker that was admitted earlier but acquires the lock afterwards (it exits with the shutdown error and runs no SQL).
2. Cancel and await the DLQ sweep task, the authorization sweep task, and the retention task. A sweep already running on its worker thread is not interrupted by the cancellation. The retention task stops between cycles, and a purge unit commits in one transaction, so a purge is never left half deleted.
3. Shut down the broker.
4. Acquire the database lock within a bounded timeout. The lock is held by any worker still running SQL, so acquiring it proves that none remains.
5. Close the shared connection, clear the shared connection reference so a later lookup fails as not initialized, and release the lock.

**Connection-ownership rule:** the shared SQLite connection is never closed while any worker (a sweep thread, a route-handler worker thread, or an SSE task) may still execute SQL against it. If the lock cannot be acquired within the bound, shutdown raises and does not close the connection (refuse-to-close); there is no close-on-timeout fallback. The bound must stay compatible with the process-manager stop timeout. The rule is recorded in ADR-006. The operator database tools open their own connections and are not part of this sequence.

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
