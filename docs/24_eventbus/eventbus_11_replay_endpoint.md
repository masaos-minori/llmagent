---
title: Replay Endpoint
tags: [api-reference, replay, sse]
area: eventbus
related:
  - eventbus_02_api-reference-index.md
  - eventbus_06_persistence_schema_and_replay.md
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
| `since_seq` | No | `0` | `>= 0` | Replay events with `seq` greater than this value (exclusive); `0` replays from the earliest retained event |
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

`earliest_available_seq` is the lowest `seq` still retained and `latest_available_seq` is the highest (`get_latest_available_seq` in `scripts/eventbus/retention.py`, reported through the `/health` `retention` snapshot); the event store keeps only the retained history (ADR-006). A `since_seq` before `earliest_available_seq` fails with HTTP 410 and the error code `replay_position_expired`. It is a retention condition, not a parameter error, so it is not part of the HTTP 422 cases above. `/replay` advances no consumer offset, so nothing is advanced to the retention floor. The same rule applies to a `/subscribe` resume (see `eventbus_03_dlq_operations.md`).

The floor is enforced by both routes (`get_earliest_available_seq` in `scripts/eventbus/retention.py`, read in `replay_route.py` and `subscribe_route.py`): `/replay` compares the request `since_seq` with the floor, and `/subscribe` compares the resolved start position (`since_seq + 1`, the stored resume position itself, or `Last-Event-ID + 1`). The check runs before any fetch, count, delivery, or offset write, so a rejected request has no side effect and the whole 410 response body is exactly `{"error": "replay_position_expired", "requested_seq": <n>, "earliest_available_seq": <floor>}`. A Consumer whose position is below the floor must re-establish it from the reported `earliest_available_seq`: positions at or above it behave exactly as before, and the oldest retained Event is reachable through a `/subscribe` start position equal to the floor.

## Ordering and Consistency

Events are ordered by `seq` ascending (insertion order). Within a single `/replay` response the events and the `total` count are read under one database-lock acquisition and are internally consistent; consistency is request-local — successive `/replay` requests are not guaranteed to reflect the same state.

## Keywords

- replay endpoint
- since_seq
- SSE replay
- JSON pagination
