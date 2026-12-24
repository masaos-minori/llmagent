---
title: ACK/NACK Endpoints
tags: [api-reference, ack, nack, consumer]
area: eventbus
related:
  - eventbus_02_api-reference-index.md
  - eventbus_05_dlq_offsets_and_delivery_semantics.md
---

# ACK/NACK Endpoints

## Overview

Consumer-scoped endpoints for acknowledging successful processing (`POST /events/{event_id}/ack`) and negatively acknowledging failures (`POST /nack`).

## Authentication

**Consumer role required** for both endpoints.

Requires `Bearer ${CONSUMER_TOKEN}` in the Authorization header.

Additionally, the caller must be authorized for the `consumer_id` and the topic of the event. The authorization contract (allowlist, deny-all when empty, no token bypass, behavior for an unknown event) is defined once in [Consumer Authorization](eventbus_07_configuration-and-operations.md#consumer-authorization); a failed check is HTTP 403 in the tables below.

On ACK, the per-consumer delivery record and the consumer offset are updated in one transaction, and offset advancement is monotonic: acknowledging an older event never moves the stored offset backwards. NACK increments the per-consumer `consumer_delivery_failure_count`; per ADR-006 INV-13 the event is promoted to the DLQ only when every consumer that attempted delivery has reached `max_retry` on its own `(consumer_id, event_id)` count and none has ACKed.

## Acknowledge Event

`POST /events/{event_id}/ack?consumer_id=<id>`. Success returns HTTP 200 with `event_id`, `acked: true` and `seq`; a repeat ACK by the same consumer is idempotent and additionally carries `already_acked: true`.

| Condition | HTTP status |
|---|---|
| Event does not exist | 404 |
| Event already in the DLQ (`events.dlq_at` set); no delivery state or offset is written | 409 |
| `consumer_id` or event topic outside the caller's grants | 403 |
| `consumer_id` present but empty | 400 |
| `consumer_id` parameter missing | 422 (request validation) |

## Negatively Acknowledge Event

`POST /nack?event_id=<id>&consumer_id=<id>`. Success returns HTTP 200 with `event_id` and `consumer_delivery_failure_count`, which is the nacking consumer's per-consumer failure count after this NACK. `dlq_promoted: true` is added when the event was promoted.

### Idempotency Key

`POST /nack` accepts an `idempotency_key` query parameter identifying the
delivery attempt. The client generates and holds this key (for example derived
from `(consumer_id, event_id, attempt_number)`, or a client-stored UUID) and sends
it on **every** NACK for that attempt:

- A retry of the **same** failed attempt reuses the **same** key → the NACK is a
  **no-op** (counters unchanged), so network/proxy retries do not double-count. If that attempt promoted the event to the DLQ, the retry returns HTTP 409 instead.
- Advancing to a **new** attempt uses a **new** key → counted once.

The server treats the key opaquely. A NACK without a key is rejected with HTTP 400.

| Condition | HTTP status |
|---|---|
| Event does not exist | 404 |
| Requesting consumer already ACKed the event (`consumer_delivery.acked` set), or the event is already in the DLQ | 409 |
| `consumer_id` or event topic outside the caller's grants | 403 |
| `event_id` or `consumer_id` present but empty | 400 |
| `consumer_id` parameter missing | 422 (request validation) |
| `idempotency_key` parameter missing | 400 |

ACK state is per consumer; there is no event-level ACK column.

## ACK/NACK State Transition Table

| Scenario | HTTP Status | Side Effects on Persistence |
|---|---|---|
| Initial ACK | 200 | Sets `consumer_delivery.acked` and advances the consumer offset |
| Duplicate ACK | 200 (`already_acked: true`) | No new delivery state; the offset never moves backwards |
| Initial NACK | 200 | Per-consumer failure count increases; the event is promoted to the DLQ under the ADR-006 INV-13 rule |
| Duplicate NACK (same delivery attempt) | 200, or 409 if the event is in the DLQ | No-op: a NACK repeating the stored attempt key leaves counters unchanged. If the first NACK promoted the event, the repeat returns 409 |
| NACK followed by ACK | 200 | ACK succeeds because NACK does not set `acked`; the failure count keeps the value from the NACK |
| ACK followed by NACK (same consumer) | 409 `event already acknowledged` | NACK rejected; counters unchanged |
| Unknown event ID (ACK or NACK) | 404 | None |
| ACK or NACK on a DLQ event | 409 `event already in dead letter queue` | None: no delivery state or offset is written |
| Simultaneous ACK/NACK | 200, or 200 and 409 | Both are serialized under the DB lock; the second call observes the first call's committed state, so a NACK that runs after the ACK returns 409 and an ACK that runs after the NACK returns 200 |

DLQ promotion on NACK is a database transaction that stamps `dlq_at` and writes the `dlq_outbox` row; the dead-letter artifact is generated later by the outbox worker, so a NACK never fails on a DLQ file write. Outbox generation failures are recorded on the outbox row and reported through `/health` (see `eventbus_03_dlq_operations.md`).

**NACK/promotion transaction boundary.** The NACK's delivery-state update (failure count and attempt key) commits in its own transaction, independently of promotion. If promotion fails after that commit, the route returns a server error (500) while the committed NACK state is kept; the background sweep and the outbox repair the promotion on their next pass (re-evaluating an event whose promotion did not complete, and re-driving an interrupted DLQ artifact generation). A repeated NACK with the same attempt key during that recovery window stays a no-op.

**NACK idempotency key scope.** Deduplication keeps only the latest key: a single attempt key per `(consumer_id, event_id)` is stored and compared. A NACK whose key differs from that stored value counts as a new attempt and replaces it, so the key sequence A, B, A increments the failure count three times: the second A is no longer remembered. A client must therefore send the key of its current attempt on every retry of that attempt and must not resend an older key.

## Keywords

- ack endpoint
- nack endpoint
- consumer token
- delivery acknowledgement
