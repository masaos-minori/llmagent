---
title: "EventBus: Persistence, Schema, and Replay"
area: eventbus
tags:
  - event-bus
  - sqlite
  - schema
  - wal
  - replay
  - consumer-offset
related:
  - eventbus_00_document-guide.md
  - eventbus_01_system-overview.md
  - eventbus_03_dlq_operations.md
  - eventbus_05_dlq_offsets_and_delivery_semantics.md
  - eventbus_02_api-reference-index.md
  - governance_03_issue-and-uncertainty-management.md
  - eventbus_11_replay_endpoint.md
  - adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md
  - adr_02_05_008_db-seven-sqlite-store-separation.md
---

# EventBus: Persistence, Schema, and Replay

The persistence decisions (single system of record, publish success is the SQLite commit, no `events.jsonl`, retention and replay-floor rules) are owned by [ADR-006](../10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md). EventBus DB recovery separation is owned by [ADR-008](../10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md). This document describes the current table roles and the operating constraints that follow from them.

## SQLite Database

Primary store for all events. WAL mode is enabled to allow concurrent reads. Database operations are serialized within the process by a database lock, with one known gap: `/subscribe` reads the resume position and the replay floor from the shared connection without it.

## Schema

`events` holds one row per event, keyed by a monotonic `seq` with a UNIQUE `event_id`. The per-consumer failure count and last NACK attempt live in `consumer_delivery`, not in `events`. `scripts/eventbus/schema.sql` is the only DDL definition; the EventBus service and its tool read it. A partial unique constraint on `events.redelivered_from` allows at most one redelivery descendant per original event; the database, not application code, enforces this.

The schema is created from the canonical DDL when the database is new. An existing database is validated against the canonical shape before any mutation, and an accepted database receives no DDL. Any shape deviation is refused (fail-closed): the refused file is left unchanged, and automatic migration and version stamping are not supported. A database created before the retention tables and `dlq_outbox` existed does not match and is refused in the same way. `events.published_at` is `TEXT NOT NULL` with no database default; every insert path passes the column explicitly.

- Identity contract: canonical identity is the structural fingerprint of the DDL (tables, views, columns, indexes including partial-index predicates, table-level constraints, foreign keys, triggers); any shape deviation is refused before any write.
- EventBus-generated timestamps are UTC strings in the form `YYYY-MM-DDTHH:MM:SSZ`; examples are `dlq_at` (events) and `requested_at` (dlq_outbox). `published_at` is publisher-supplied and stored unchanged, so it may carry any valid RFC 3339 offset, not necessarily `Z`.

### Per-consumer delivery state

`consumer_delivery` has a composite key on `(consumer_id, event_id)` and tracks per-consumer delivery state; `acked` is a boolean set on the first ACK and never lowered.

### Per-consumer offset

`consumer_offsets` holds the last-committed sequence offset per consumer; an update applies only when the new offset is greater than the stored one (monotonic).

### Retention maintenance state

`retention_participants` is the purge-blocker registry: `consumer_id` is the primary key, and `status` is `active` or `decommissioned`. A Consumer gains its row in the transaction of its first successful ACK; the ADMIN operation `POST /admin/consumers/{consumer_id}/decommission` updates `status` to `decommissioned` and never inserts, so an unknown `consumer_id` is a 404.

`retention_state` is the single-row maintenance table: `earliest_available_seq` is the persisted replay floor (`0` while no purge has ever run, so no position is expired), `legal_hold` is the flag that blocks every purge, and `last_retention_result` and `last_retention_at` record the outcome and time of the most recent retention cycle.

## No Event Replica

`eventbus.sqlite` is the only EventBus system of record (ADR-006). The EventBus keeps no event replica: structured security audit records are separate operational logs and are not a backup, replay source, or recovery source, and the dead-letter JSON files are derived artifacts that can be reconstructed from SQLite.

### Idempotency Contract

- **Insert outcomes**: a publish ends in one of three outcomes:
  - `inserted`: new event, `seq` returned
  - `duplicate`: identical content retry, original `seq` returned
  - `conflict`: conflicting content, rejected with HTTP 409
- **Canonical equality**: Two events are considered identical when their canonical fields match: `topic`, `payload` (compared in canonical JSON form), and `producer`. `published_at` is excluded because it is supplied by the client and may differ between retries.
- **published_at ownership**: `published_at` is publisher-supplied and stored unchanged; the column is `NOT NULL` with no database default. The publish route validates it as an RFC 3339 `date-time`, so a malformed value is rejected with HTTP 422. The check is format-only: no clock-skew or future-value limit. Retention decisions never use `published_at`; any age condition uses an EventBus-generated timestamp, and the `events` table stores no such receive time yet.

## Consumer ID Stability

See [Consumer Identity](eventbus_05_dlq_offsets_and_delivery_semantics.md#consumer-identity) in the DLQ, offsets and delivery semantics document.

## Retention

A bounded retention task purges at most one Event per cycle, oldest first by `seq`. Age alone never qualifies an Event. The blocker set and how requeue lineage is evaluated are defined once in Purge Eligibility and Blockers of `eventbus_05_dlq_offsets_and_delivery_semantics.md`; the purge rules themselves are owned by ADR-006.

A stored offset is not acknowledgement evidence. Promotion writes `dlq_at` and the outbox row in one transaction, and a `done` outbox row is the durable generation record that leaves with its Event.

The purge unit is one Event plus its dependent rows, deleted in one transaction with a single commit; a failure rolls the whole transaction back and records `failed` for the cycle. `consumer_offsets` rows are never deleted. The floor-advance rule is defined once in `eventbus_11_replay_endpoint.md` (Retained History and Expired Positions).

## Replay Behavior

`GET /replay?since_seq=N` returns events where `seq > N` in ascending order of `seq`. SSE format provides sequential streaming; JSON format provides a `{total, limit, offset, items}` pagination object. `total` is available only in JSON format. The replay floor, the HTTP 410 condition, and boundary examples are defined in `eventbus_11_replay_endpoint.md`.

## SQLite Consistency Check and Recovery Procedure

### Recovery Conditions

No event replica exists, so a lost or corrupt `eventbus.sqlite` loses events unless a verified archive exists. The recovery contract is set by ADR-008 and does not change here:

- Automatic restore of `eventbus.sqlite` is prohibited. Restoring an archive is a manual operator action.
- A database whose shape does not match the canonical DDL is refused at startup (fail-closed). The operator archives the refused file, removes or renames it, and recreates it from the current schema; the old events and delivery state are not carried over. For such a file `db_tools rotate` writes the archive copy and then exits non-zero, because the copy fails the same shape check; keep that copy after confirming that `PRAGMA integrity_check` on it reports `ok`.
- Take a verified archive before any action that changes the database file; the archive can be taken while the service runs.
- `db_tools rotate` checkpoints the WAL (`PRAGMA wal_checkpoint(TRUNCATE)` on the source) before taking the verified backup copy, so the archive includes data still in the `-wal` sidecar; a busy or partial checkpoint does not fail the rotation.
- Before recreating, check the archive for an original event that has more than one redelivery descendant. Such duplicates predate the constraint and recreation would hide them, so stop and escalate instead of recreating.

The step-by-step commands (archive, recreate, manual restore) are in the DB operations documents: [db_03 section 8b](../41_db/db_03_architecture_and_schema-migration-and-scaling.md#8b-startup-validation-for-eventbussqlite), [db_06 section 7.1](../41_db/db_06_api_and_operations-maintenance-and-rotation.md#71-manual-restoration-of-workflowsqlite-and-eventbussqlite-from-a-rotation-archive), and [db_07 section 11](../41_db/db_07_api_and_operations-recovery-and-reference.md#11-db-recreation-procedure). The checks below are read-only; act on them as follows:

| Finding | Action |
|---|---|
| `PRAGMA integrity_check` is not `ok` | Stop the service, keep the file untouched, and let an operator restore the latest verified archive manually; a restart does not repair corruption. Without an archive the events are lost. |
| The service refuses to open the file for its shape | Archive and recreate as stated above. |
| `consumer_offsets` above `MAX(seq)`, or DLQ directory differences | Investigate first. DLQ file differences are repaired by reconciliation (`eventbus_03_dlq_operations.md`); a controlled restart is not needed for them. |
| Checks pass but the WAL file is large | Controlled restart (Step 5) flushes the WAL. |

### Step 1: Verify database integrity

Run `PRAGMA integrity_check` against `eventbus.sqlite`. The expected result is `ok`. If it is not `ok`, stop and follow Recovery Conditions above.

### Step 2: Validate sequence continuity

`seq` is an `AUTOINCREMENT` key and is not guaranteed to be contiguous: a rolled-back insert or a removed row leaves a gap. A gap in `seq` MUST NOT be treated as event loss, and `MAX(seq) - MIN(seq) != COUNT(*) - 1` is not a valid check.

The replay floor `earliest_available_seq` (`eventbus_11_replay_endpoint.md`) is at most `MIN(seq)` of the retained events, so a floor above 1 is retention progress, not event loss.

### Step 3: Check consumer progress

For each consumer, compare its stored offset with the maximum `seq` in `events`. A consumer offset greater than the maximum `seq` indicates a potential inconsistency.

### Step 4: Verify DLQ state consistency

Compare the event IDs with `dlq_at` set against the files in the dead-letter directory. A file that is missing for a recently promoted event is expected while its `dlq_outbox` row is still `pending`; other differences are reported and repaired by reconciliation (`eventbus_03_dlq_operations.md`).

### Step 5: Controlled restart procedure

Use this procedure when Recovery Conditions call for a controlled restart. It restarts the process and flushes the WAL; it does not repair a corrupt database or a refused schema shape:

1. Stop the EventBus process gracefully and wait until it has stopped.
2. Checkpoint the WAL into the main database (`PRAGMA wal_checkpoint(TRUNCATE)`).
3. Start the EventBus process through its `eventbus.app` entry point, as the service deployment does. Do not invoke `uvicorn` directly, because that bypasses the post-start check that the bound socket is a loopback address (`eventbus_07_configuration-and-operations.md`).
4. Verify the process started through `/health`. `/health` requires the `monitoring` role; a request without a valid Bearer token receives HTTP 401, which does not indicate an unhealthy process.
5. Re-run Steps 1-4 to confirm consistency.

## Keywords

- sqlite
- wal
- schema
- idempotency
- replay
- consumer offsets
- consistency check
- controlled restart
- retention
