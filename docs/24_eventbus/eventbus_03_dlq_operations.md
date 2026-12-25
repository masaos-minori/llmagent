---
title: "EventBus: Operations (Publish, Subscribe, DLQ Promotion)"
area: eventbus
tags:
  - event-bus
  - http-api
  - publish
  - subscribe
  - dlq
  - dead-letter-queue
  - dlq-outbox
  - background-loop
  - safety-sweep
  - optimistic-lock
  - orphan-promotion
  - requeue
  - error-handling
  - failure-behavior
  - sse
  - streaming
  - consumer-offset
  - idempotent
  - json-schema
related:
  - eventbus_00_document-guide.md
  - eventbus_04_dlq_endpoint.md
  - eventbus_10_health_endpoint.md
  - eventbus_11_replay_endpoint.md
  - eventbus_12_ack_nack_endpoints.md
  - eventbus_01_system-overview.md
  - eventbus_05_dlq_offsets_and_delivery_semantics.md
  - eventbus_07_configuration-and-operations.md
  - governance_03_issue-and-uncertainty-management.md
---

# EventBus: Operations (Publish, Subscribe, DLQ Promotion)

This document covers publishing, subscribing, and how events reach the DLQ. The remaining HTTP endpoints are specified once, in their own reference documents:

| Endpoint | Canonical document |
|---|---|
| `GET /replay` | `eventbus_11_replay_endpoint.md` |
| `POST /events/{event_id}/ack`, `POST /nack`, ACK/NACK state transitions | `eventbus_12_ack_nack_endpoints.md` |
| `GET /health` | `eventbus_10_health_endpoint.md` |
| `GET /dlq`, `POST /dlq/{event_id}/requeue` | `eventbus_04_dlq_endpoint.md` |

Delivery semantics (offsets, resume position, state diagram) are in `eventbus_05_dlq_offsets_and_delivery_semantics.md`.

## POST /publish

Publishes an event. Idempotent: a duplicate `event_id` with identical content is not stored again and returns the existing `seq`; a duplicate `event_id` with conflicting content is rejected with HTTP 409.

**Reason for idempotency**: Even if re-published with the same `event_id`, existing rows are not updated due to the SQLite UNIQUE constraint, ensuring consumers do not receive the same event twice. This is an intentional design, not a bug.

**Request Body**: Validated against the `event_envelope.json` JSON Schema. Required fields are `event_id` (UUID v4), `topic` (1–255 characters), `payload` (object), `producer` (1–255 characters), and `published_at` (ISO-8601). `schema_version` is optional and defaults to `"1.0"`. Additional properties are not allowed.

**Response**: On success, returns `{event_id, seq}` (the existing `seq` for an identical duplicate). A JSON Schema validation error returns HTTP 422, and the event is not saved.

**Publish success and post-commit side effects**: see `eventbus_09_publish_durability.md`. The EventBus creates no `events.jsonl` (ADR-006 INV-18).

---

## GET /subscribe

A hybrid model combining replay and push, streaming events to the caller.

**SSE Heartbeat:** During the live delivery phase, the server emits `: heartbeat\n\n` comments at the configured heartbeat interval so that proxies and load balancers do not drop an idle connection; heartbeat frames do not alter offsets or delivery state and do not extend the idle deadline, which real events alone advance — `sse_idle_timeout` closes a stream that receives no events within the period even while heartbeats keep flowing, and startup validation keeps the two values apart.

**SSE Event IDs:** Each event frame includes `id:<seq>` where `seq` is the monotonic sequence number. This enables `EventSource`-based clients to auto-reconnect by sending the `Last-Event-ID` header; how it ranks against other inputs is defined in [Subscribe Start Position](#subscribe-start-position).

If the resolved start position (the first event the subscription would deliver) is before `earliest_available_seq`, the server returns HTTP 410 with the error code `replay_position_expired` and advances no consumer offset (ADR-006 INV-20). The floor rules and boundary examples are in `eventbus_11_replay_endpoint.md`.

**Phase 1 — Replay**: Upon connection, events matching the topic filter that follow the starting position are retrieved from SQLite in batches of the configured replay batch size, each batch continuing after the last event sent until a batch shorter than the batch size ends the phase, and output as `id:<seq>\ndata: {...}\n\n` SSE frames.

**Phase 2 — Live Push**: The process subscribes to the internal `EventBroker` before the replay starts, so events published during the replay are queued, and the queue can overflow during a long replay. After replay completion, it streams the queued and new events in real-time, discarding any whose `seq` the replay already sent.

**Queue Overflow**: If the consumer is slow and the queue becomes full, the server disconnects the subscriber's SSE connection. The client must reconnect to `GET /subscribe` with its `consumer_id` (and optionally `since_seq`) to resume from where it left off; `GET /replay` is restricted to the operator role and is not a consumer reconnection path.

**Duplicate Consumer Connection**: A second concurrent `/subscribe` connection using the same non-empty `consumer_id` as an already-active connection receives HTTP 409. The first connection remains unaffected.

**Reconnection**: Offsets are not saved upon disconnection, so events that were not acknowledged before disconnecting are re-delivered when the consumer reconnects with its `consumer_id` (see [Resume Behavior](eventbus_05_dlq_offsets_and_delivery_semantics.md#resume-behavior)).

**Query Parameters:** `topic` (topic filtering), `since_seq` (>=0, default 0), `consumer_id` (for offset persistence).

**Idle Timeout:** A connection that receives no events within the configured idle timeout is closed by the server.

### Subscribe Start Position

A subscription starts at one resolved position, the first event it delivers. That position is the value compared with the replay floor (see [Retained History and Expired Positions](eventbus_11_replay_endpoint.md#retained-history-and-expired-positions)). The precedence is:

| Input | Start position (first event delivered) |
|---|---|
| `since_seq = N`, `N > 0` | `N + 1`; the consumer offset and `Last-Event-ID` are ignored |
| `since_seq` omitted or `0`, `consumer_id` with a stored offset | the resume position (see Offset Semantics in `eventbus_05_dlq_offsets_and_delivery_semantics.md`) |
| `since_seq` omitted or `0`, no stored offset, `Last-Event-ID = L` | `L + 1` |
| `since_seq` omitted or `0`, no stored offset, no header | `1` (the beginning of the retained history) |

An explicit `since_seq=0` and an omitted `since_seq` (the default is `0`) cannot be told apart, so with a `consumer_id` that has a stored offset both resolve to the resume position. A resume position of `1` also takes precedence over `Last-Event-ID`. A client that supplies a `consumer_id` with a stored offset therefore cannot request a full replay through `since_seq=0`; a subscription without `consumer_id` starts at the beginning when `since_seq` is `0`. A `Last-Event-ID` above the highest `seq` ever issued (purged Events included) is rejected with HTTP 412 Precondition Failed, with that seq in the response body, before the start position is resolved.

### Consumer Identity Authorization

`/subscribe`, `/events/{event_id}/ack`, and `/nack` authorize the `consumer_id` and topics of the caller (HTTP 403 otherwise). The contract is defined once in [Consumer Authorization](eventbus_07_configuration-and-operations.md#consumer-authorization).

---

## DLQ Promotion Paths

DLQ promotion occurs via two independent paths that share one underlying promotion procedure:

1. **Inline promotion**: triggered synchronously when a `POST /nack` call brings the nacking consumer's per-consumer failure count to the retry limit. The exact rule is in [Inline Promotion Path](eventbus_05_dlq_offsets_and_delivery_semantics.md#inline-promotion-path).
2. **Background sweep**: a startup `asyncio` task polling periodically, acting as a safety net for events whose inline promotion was missed (e.g. a crash between the retry-count update and the promotion write).

Both paths call the same shared promotion routine, so a promoted event's DLQ state does not differ by path.

**Authority model** (the persistence decision is owned by [ADR-006](../10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md)): SQLite `events.dlq_at` is the authoritative DLQ state. The JSON file in the dead-letter directory is a derived artifact.

**Promotion success condition**: promotion succeeds when the single SQLite transaction that stamps `dlq_at` and inserts the durable DLQ artifact generation request (the `dlq_outbox` row) commits, so a committed DLQ state always has a request committed with it. No JSON file is written before, during, or as a condition of that commit; the background outbox worker generates it afterwards. This is the promotion order.

**Failed inline promotion**: `POST /nack` commits the NACK before attempting promotion. Promotion performs no file I/O, so there is no file-write failure to defer. A promotion interrupted between the NACK commit and the promotion transaction is repaired by the background sweep. For a DLQ artifact generation failure, the fail-closed guarantee is the persisted failure record on the outbox row, not file-write ordering (see [Outbox generation and retry](#outbox-generation-and-retry)).

### Outbox generation and retry

- Each DLQ artifact generation request starts `pending`. The background loop consumes due pending rows each cycle, writes the artifact atomically, and marks the row `done`. Generated artifacts are metered by `eventbus_dlq_outbox_generated_total`.
- A generation failure records the attempt on the row and schedules the next attempt with exponential backoff, bounded by the outbox retry settings in `config/eventbus.toml`. Failures are metered by `eventbus_dlq_file_write_failure_total` and `eventbus_dlq_outbox_attempt_failure_total`. After the bound the row becomes terminal `failed` and is metered by `eventbus_dlq_outbox_failed_total`; its failure history stays persisted in the row. `/health` reports it as a degraded reason with HTTP 503 (see `eventbus_10_health_endpoint.md`).
- One failing event never blocks the others: each event's generation is isolated within the cycle, and the failure is logged.
- A request whose artifact already exists with byte-identical canonical content completes without rewriting the file (idempotent completion), so a restart never duplicates or churns artifacts.
- The outbox never alters DLQ state: `dlq_at` is written only by the promotion paths.

## DLQ Background Sweep

The background sweep selects events by the per-consumer failure count reaching the retry limit while `dlq_at IS NULL`. The exact rule is in [Background Loop Promotion](eventbus_05_dlq_offsets_and_delivery_semantics.md#background-loop-promotion).

Optimistic locking on `dlq_at IS NULL` prevents duplicate promotion. If orphaned events are found, they are recorded in the logs. The sweep is the self-healing repair path: a non-zero count is expected after a crash between the NACK update and the promotion commit, and is not by itself an indication of a defect.

## DLQ Reconciliation

Alongside the sweep, the background loop runs a scheduled reconciliation pass that reports divergences between the SQLite DLQ state and the dead-letter directory. The sweep does not look at the directory: it promotes only events that meet the retry-limit condition, so an orphan file does not by itself cause a promotion. The following divergence cases require manual reconciliation:

### Orphan Files (file exists, `dlq_at IS NULL`)

Not self-healed. Reconciliation counts DLQ files that have no promoted SQLite row as `orphans` in its log line. List remaining orphans and resolve them manually per policy.

### Missing Files (row has `dlq_at IS NOT NULL`, `{event_id}.json` absent)

The background reconciliation rebuilds the lost file from the SQLite row, which is the authoritative DLQ source (see Authority model above). The selection is every event with `dlq_at IS NOT NULL`; a source event that was requeued (a `redelivered_from` child exists) stays in scope, so a `{event_id}.json` lost after the requeue is rebuilt from the SQLite row. Rebuild reads the event row (`event_id`, `topic`, `payload`, `producer`, `published_at`) and writes the record as a derived artifact; it does not change the DLQ state, which is already committed. SQLite is the only rebuild source; if the SQLite row is itself absent, quarantine the event per policy. Reconciliation runs on a schedule and retries a transient write failure on the next pass.

### Interrupted Temp Files (leftover `.dlq_tmp_*`)

An interrupted artifact write can leave a hidden `.dlq_tmp_*` file next to the target. Reconciliation counts these as `interrupted_tmp` in its log line and does not delete or trust them; the missing final artifact is rebuilt from the SQLite row, and the outbox row for the event retries generation on its next scheduled attempt.

### Content Mismatch (file exists but differs from the SQLite row)

Reconciliation compares each DLQ file's fields against its authoritative SQLite row and counts differences as `mismatch` in its log line. A mismatching file is never silently overwritten; review it per policy.

### Corrupt Files (`{event_id}.json` present but unparseable JSON)

Reconciliation counts such a file as `mismatch` and does not rename it. Quarantine it manually (rename to `*.corrupt`) and flag it for review. Do not silently rewrite it.

**Recorded outcomes**: Reconciliation records the counts `orphans`, `mismatch`, and `interrupted_tmp` in the log line of its pass (not in `/health`); it renames or deletes no derived artifact automatically. The artifact and outbox-row lifecycle is in DLQ Artifact and Archive Lifecycle of `eventbus_05_dlq_offsets_and_delivery_semantics.md`.

**Scope boundary**: Reconciliation preserves the committed-first durability order (SQLite DLQ state plus its durable generation request) and does not alter the requeue transaction or the readiness definition.

---

## Keywords

- event-bus
- http-api
- publish
- subscribe
- dlq
- dead-letter-queue
- dlq-outbox
- background-loop
- safety-sweep
- optimistic-lock
- orphan-promotion
- requeue
- error-handling
- failure-behavior
- sse
- streaming
- consumer-offset
- idempotent
- json-schema
- pagination
