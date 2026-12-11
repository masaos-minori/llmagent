---
title: Replay Endpoint
tags: [api-reference, replay, sse]
area: eventbus
related:
  - eventbus_02_api-reference-index.md
  - eventbus_06_persistence_schema_and_replay.md
  - adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md
---

# Replay Endpoint

## Overview

The `/replay` endpoint replays events from a given sequence number. Supports both Server-Sent Events (SSE) streaming and JSON response formats.

## Endpoint

```
GET /replay
```

## Authentication

**Operator role required.**

Requires `Bearer ${OPERATOR_TOKEN}` in the Authorization header.

## Parameters

| Parameter | Required | Default | Constraints | Description |
|-----------|----------|---------|-------------|-------------|
| `since_seq` | No | `0` | `>= 0` | Replay events with `seq` greater than this value (exclusive). `0` starts from the beginning only while no purge has advanced the replay floor; otherwise it is an expired position (HTTP 410, see Retained History and Expired Positions) |
| `format` | No | `sse` | `sse`, `json` | Response format: SSE stream or JSON |
| `limit` | No | route default | bounded (see route definition) | Maximum number of events to return |
| `offset` | No | `0` | `>= 0` | Offset into the event set for pagination |

## Success Response

### SSE Format (default)

**HTTP 200 OK** with `Content-Type: text/event-stream`

Each event is emitted as an SSE message:

```
id:{seq}
data:{json_event}

```

The SSE stream covers only the requested page (`limit`/`offset`); it closes after the page is streamed and does not wait for new events. When no events exist after `since_seq`, the connection closes without sending any event.

### JSON Format

**HTTP 200 OK** with `Content-Type: application/json`

A pagination envelope (`total`, `limit`, `offset`) plus an `items` array of event objects. `total` counts all events after `since_seq`, and is available only in this format.

When no events exist after `since_seq`, the JSON response has `total: 0` and an empty `items` array.

## Invalid Parameters

- Missing parameters use the defaults in the Parameters table.
- `since_seq` below 0, `limit` below 1 or above the maximum bound, `offset` below 0, or an unknown `format` value: HTTP 422 (FastAPI validation).

## Retained History and Expired Positions

This section is the canonical definition of the replay floor; other EventBus documents refer to it.

`earliest_available_seq` is the persisted replay floor; it is `0` when no purge has ever run. Every `seq` below the floor has been purged; the floor is the lowest `seq` that can still be retained, and an event with `seq` equal to the floor exists only if it was never purged. A purge advances the floor to the purged `seq + 1` only when nothing below it remains, so the floor never claims that a retained event is gone. `latest_available_seq` is the highest `seq` in `events`; both values are reported through the `/health` `retention` snapshot. The decision that a position below the floor is refused and that no offset is advanced silently is owned by [ADR-006](../10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md) (Replay Contract, INV-20).

Both routes enforce the floor. The two routes compare different values, because `since_seq` is an exclusive cursor:

| Route | Compared value | HTTP 410 `replay_position_expired` when |
|---|---|---|
| `GET /replay` | the request cursor `since_seq` | `since_seq < earliest_available_seq` |
| `GET /subscribe` | the resolved start position, the first event the subscription would deliver (`since_seq + 1`, the stored resume position itself, or `Last-Event-ID + 1`) | `start position < earliest_available_seq` |

Boundary examples with `earliest_available_seq = 100`:

| Request | Result |
|---|---|
| `/replay?since_seq=0` | 410 (`requested_seq` 0) |
| `/replay?since_seq=99` | 410, although `seq` 100 may be retained |
| `/replay?since_seq=100` | 200, events with `seq > 100`; the event with `seq` 100 is not returned |
| `/subscribe?since_seq=98` | 410 (start position 99) |
| `/subscribe?since_seq=99` | delivers from `seq` 100 (start position 100 equals the floor) |
| `/subscribe` with a stored resume position of 100 | delivers from `seq` 100 |
| `/subscribe?since_seq=0`, no `consumer_id` offset, floor 100 | 410 (start position 1) |
| any request while the floor is `0` | no position is expired |

Consequently the event at exactly the floor can be reached through `/subscribe` but not through `/replay`, whose smallest accepted cursor is the floor itself. A literal `since_seq=0` is accepted on `/replay` only while the floor is `0`; on `/subscribe` it starts at `seq` 1 (unless a resume position or `Last-Event-ID` applies) and is accepted only while the floor is at most 1.

The `/replay` behavior above is the approved contract (ADR-006, Replay Contract): once the floor is above `0`, `since_seq=0` is expired.

A 410 is a retention condition, not a parameter error, so it is not part of the HTTP 422 cases above. The check runs before any fetch, count, delivery, or offset write, so a rejected request has no side effect and the whole response body is exactly `{"error": "replay_position_expired", "requested_seq": <n>, "earliest_available_seq": <floor>}`. Neither route advances a consumer offset to the floor. A consumer whose position is below the floor must re-establish it from the reported `earliest_available_seq`. A below-floor position means the Events below the floor are gone from the live database; recovering them is possible only from a verified archive, and the recovery contract is in `eventbus_06_persistence_schema_and_replay.md` (Recovery Conditions). A position above the current maximum `seq` on `/subscribe` through `Last-Event-ID` is HTTP 412, not 410.

## Ordering and Consistency

Events are ordered by `seq` ascending (insertion order). Within a single `/replay` response the events and the `total` count are read under one database-lock acquisition and are internally consistent; consistency is request-local — successive `/replay` requests are not guaranteed to reflect the same state.

## Keywords

- replay endpoint
- since_seq
- SSE replay
- JSON pagination
