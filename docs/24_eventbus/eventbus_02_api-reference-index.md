---
title: EventBus API Reference
area: eventbus
tags: [api-reference, index, overview]
related:
  - eventbus_00_document-guide.md
  - eventbus_10_health_endpoint.md
  - eventbus_11_replay_endpoint.md
  - eventbus_04_dlq_endpoint.md
  - eventbus_12_ack_nack_endpoints.md
  - eventbus_03_dlq_operations.md
---

# EventBus API Reference

## Overview

This directory contains the API reference documentation for the EventBus HTTP service. Each endpoint group has its own document with its contract, authentication requirements and failure semantics.

## Endpoint Groups

| Document | Description |
|----------|-------------|
| [Health Endpoint](eventbus_10_health_endpoint.md) | GET /health — Service health monitoring |
| [Replay Endpoint](eventbus_11_replay_endpoint.md) | GET /replay — Replay events via SSE or JSON; HTTP 410 `replay_position_expired` on expired replay positions |
| [Publish and Subscribe](eventbus_03_dlq_operations.md) | POST /publish + GET /subscribe — Publishing and SSE delivery; a below-floor resume returns HTTP 410 `replay_position_expired` |
| [DLQ Endpoint](eventbus_04_dlq_endpoint.md) | GET /dlq + POST /dlq/{event_id}/requeue — Dead-letter queue management |
| [ACK/NACK Endpoints](eventbus_12_ack_nack_endpoints.md) | POST /events/{event_id}/ack + POST /nack — Consumer acknowledgments |

## Authentication Model

All endpoints require role-based authentication via the `Authorization` header:

```
Authorization: Bearer ${ROLE_TOKEN}
```

The available roles are:

| Role | Token Variable | Access |
|------|---------------|--------|
| PUBLISHER | `${PUBLISHER_TOKEN}` | Publish events |
| CONSUMER | `${CONSUMER_TOKEN}` | Subscribe, ACK, NACK |
| OPERATOR | `${OPERATOR_TOKEN}` | Replay, DLQ management |
| MONITORING | `${MONITORING_TOKEN}` | Health checks |
| ADMIN | `${ADMIN_TOKEN}` | Admin endpoints (`/admin/*`, e.g. `POST /admin/topics/authorization` — required `consumer_authorization`: a body without it returns HTTP 422, not a no-op. Required `expected_generation` and optional `ttl_seconds` are validated next, and an invalid `ttl_seconds` returns HTTP 422 before the `expected_generation` comparison is acted on, so HTTP 409 `generation_conflict` occurs only for a structurally valid request with a stale `expected_generation`. Rejected requests change nothing; an effective update carries `previous_generation`/`new_generation`; the TTL bound is described in `eventbus_07_configuration-and-operations.md`; and `POST /admin/consumers/{consumer_id}/decommission` — transitions a retention participant to `decommissioned`, HTTP 404 for an unknown consumer id, an invalid body HTTP 422, and a repeated call `changed: false` with HTTP 200) |

Each per-role token grants only its own role. The shared `auth_token` and the `admin_token` are control-plane credentials: they hold only the OPERATOR, MONITORING, and ADMIN roles, hold no PUBLISHER or CONSUMER role, and receive HTTP 403 on `/publish`, `/subscribe`, `/events/{event_id}/ack`, and `/nack`. Consumer routes admit only a CONSUMER-role token with explicit `consumer_id` and topic authorizations; no token bypasses them. (Explicit in code — `scripts/eventbus/auth.py`; see ADR-013)

## Common Patterns

- Error responses use the FastAPI standard `{"detail": "..."}` body.
- List endpoints paginate with `limit` (bounded by the route definition) and `offset` (`>= 0`) and return an envelope of `total`, `limit`, `offset` and `items`.

## Security Notes

- All examples use placeholder values (e.g., `"Bearer ${TOKEN}"`) — no real credentials or secrets.
- Consumer authorization requires the caller's principal to hold a grant for the requested `consumer_id` and each requested topic; a subscribe request without `topic` is narrowed to the granted topics.
- Requeue operations use a lineage model where each requeue creates a new event; the original event's `dlq_at` timestamp is preserved to prevent duplicate redeliveries.

## Keywords

- api-reference
- index
- overview
