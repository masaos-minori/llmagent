---
title: "DLQ Endpoint"
tags: [api-reference, dlq, dead-letter]
area: eventbus
related:
  - eventbus_03_dlq_operations.md
  - eventbus_01_system-overview.md
  - eventbus_05_dlq_offsets_and_delivery_semantics.md
---

# DLQ Endpoint

Two endpoints manage the EventBus Dead Letter Queue: listing entries (`GET /dlq`) and requeuing individual events (`POST /dlq/{event_id}/requeue`).

## Authentication

**Operator role required** for both endpoints.

Requires `Bearer ${OPERATOR_TOKEN}` in the Authorization header.

## List DLQ Entries

### Endpoint

```
GET /dlq
```

### Behavior

- Query parameters `limit` (bounded by the route definition) and `offset` (`>= 0`) paginate the result. Out-of-range values return HTTP 422.
- The response is a pagination envelope (`total`, `limit`, `offset`) plus an `items` array. Each item carries event identity and `dlq_at` (the time the event was promoted to the DLQ).
- Items are ordered by event `seq` ascending (oldest event first), not by the time of DLQ promotion. An empty DLQ returns `total: 0` and an empty `items` array.
- Consistency is request-local: within a single `/dlq` response the `total` count and the `items` array are read under one database lock and are internally consistent; two separate `/dlq` requests are not guaranteed to reflect the same state, because each request acquires its own lock.

## Requeue DLQ Entry

### Endpoint

```
POST /dlq/{event_id}/requeue
```

This operation creates a new event row with `redelivered_from` pointing to the original `event_id`. The original row's `dlq_at` is intentionally left set so only one redelivery succeeds per original event; the database enforces this with a partial unique constraint on `events.redelivered_from` (see [Persistence, Schema, and Replay](eventbus_06_persistence_schema_and_replay.md)). The DLQ state model, retention blockers, and requeue lineage are in `eventbus_05_dlq_offsets_and_delivery_semantics.md`.

### Success Response

HTTP 200 with `event_id` (the original), `requeued: true`, `new_event_id` and `new_seq` of the newly inserted row, and `"delivery": "replay"`.

### Requeue effects

- Database: one new `events` row is inserted (fresh `event_id`, copied `topic`, `payload`, and `producer`, a new `published_at`, `redelivered_from` set to the original `event_id`); the original row, including its `dlq_at`, is unchanged.
- Broker: no notification. The requeued row reaches consumers through the replay path of `/subscribe`; see `eventbus_09_publish_durability.md`.
- Files: the original DLQ JSON file is left in place. No requeue path moves or archives it, so `{deadletter_dir}/requeued/` is never written by the service. If the original `{event_id}.json` is later lost, background reconciliation rebuilds it from the SQLite row like any other promoted event (see `eventbus_03_dlq_operations.md`).

### Error Responses

- HTTP 409 (`event is not in DLQ`): the event exists but is not currently in the DLQ (for example `dlq_at IS NULL`), or it was already requeued.
- HTTP 404 (`event not found`): the event does not exist.

### Concurrency guarantee

Concurrent requeue attempts on the same event produce exactly one successful redelivery. The partial unique constraint on `redelivered_from` allows at most one descendant row per source, so a racing second request fails the insert and is reported as HTTP 409; for sequential requests the already-redelivered case is classified before the insert.

## Keywords

- dlq
- dead-letter queue
- requeue
- redelivery
- lineage model
- concurrency
