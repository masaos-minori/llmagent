---
title: "EventBus Publish Durability"
area: eventbus
tags:
  - publish
  - durability
  - recovery
  - metrics
related:
  - eventbus_03_dlq_operations.md
  - eventbus_04_dlq_endpoint.md
  - eventbus_11_replay_endpoint.md
  - eventbus_01_system-overview.md
  - eventbus_05_dlq_offsets_and_delivery_semantics.md
  - eventbus_07_configuration-and-operations.md
---
# EventBus Publish Durability

## Canonical Store

**`eventbus.sqlite` is the only EventBus system of record** (ADR-006). The EventBus keeps no event replica; structured security audit records are separate operational logs, and the dead-letter JSON files are derived artifacts (see Recovery Procedure).

Authority model:

- SQLite is canonical for events and for DLQ state.
- A committed DLQ state is paired with a durable DLQ outbox request committed in the same transaction; the dead-letter JSON files are fulfilled by a background worker after that commit (see `eventbus_03_dlq_operations.md`).
- Broker notification is best-effort and recoverable through SQLite replay.
- The publish guarantee is the database commit.

## Publish Success Criterion

A publish succeeds when the database commit completes successfully. Broker notification after the commit is a best-effort side effect: it is real-time delivery, not part of the durable record.

The publish flow:

1. Validate the envelope against the configured schema; an invalid envelope returns HTTP 422.
2. Persist the event in one SQLite commit under the database lock.
3. If the `event_id` already exists with conflicting content, return HTTP 409. If it exists with identical content (topic, payload, producer), the original `seq` is returned and nothing is inserted.
4. If a new event was inserted, attempt broker notification (best-effort).
5. Return HTTP 200 with `event_id` and `seq`.

Step 2 is the only step that determines publish success. Step 4 may fail without affecting the committed event.

## Failure Scenarios

### Broker Notification Failure

When the broker notification fails after a successful database commit:

- **Event status**: published (the database commit succeeded).
- **Observable signal**: the structured exception log line `"publish broker notify error seq={seq}"` is the operator-visible signal.
- **Subscriber recovery**: subscribers recover missed notifications by reconnecting to `/subscribe` with `since_seq` (SQLite-backed replay). `/replay` is restricted to the operator role.

### Disk-Full Scenario

- If the disk is full before the SQLite commit, the commit fails and the publish returns a non-success response; no event is committed.
- If the commit succeeds and the broker notification fails, the event is still published; the failure is logged and counted, and subscribers recover through SQLite replay.
- A disk shortage is a capacity signal reported by `/health`; its readiness effect is defined in `eventbus_10_health_endpoint.md`.

### Permission Failure Scenario

A permission failure on the database file fails the SQLite commit, so the publish returns a non-success response. A retry of the same event is idempotent in SQLite: an identical retry returns the original `seq`.

## Recovery Procedure

No event replica exists, so recovery of event data means reading from SQLite (via `/subscribe` with `since_seq`, or `/replay` with the operator role). Dead-letter JSON files are derived and are rebuilt from SQLite by the background reconciliation (see `eventbus_03_dlq_operations.md`).

## Requeue Delivery Semantics

Requeue delivers an event through consumer replay, not through the broker: the requeued event is inserted into SQLite and becomes available to consumers through `/subscribe` with `since_seq`. The endpoint contract and the lineage model are in `eventbus_04_dlq_endpoint.md`.

## Metrics

The failure counters, including the broker notification failure counter, are registered in-process only. The service exposes no scrape endpoint and `/health` does not report them, so operators rely on the log lines and the `/health` signals.

## Keywords

- publish
- durability
- recovery
- sqlite
- metrics
