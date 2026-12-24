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

This index lists the endpoint documents of the EventBus HTTP service and states the authentication model they share. Each endpoint group has its own document with its contract, authentication requirements, and failure semantics; type definitions and schemas are in `eventbus_08_reference_api.md`.

## Endpoint Groups

| Document | Description |
|----------|-------------|
| [Health Endpoint](eventbus_10_health_endpoint.md) | GET /health — service health, readiness, and liveness (GET /metrics serves the counters; see the configuration and operations page) |
| [Replay Endpoint](eventbus_11_replay_endpoint.md) | GET /replay — replay events via SSE or JSON; HTTP 410 `replay_position_expired` for an expired position |
| [Publish and Subscribe](eventbus_03_dlq_operations.md) | POST /publish + GET /subscribe — publishing, SSE delivery, and DLQ promotion; a below-floor resume returns HTTP 410 `replay_position_expired` |
| [DLQ Endpoint](eventbus_04_dlq_endpoint.md) | GET /dlq + POST /dlq/{event_id}/requeue — dead-letter queue management |
| [ACK/NACK Endpoints](eventbus_12_ack_nack_endpoints.md) | POST /events/{event_id}/ack + POST /nack — consumer acknowledgments |
| [Consumer Authorization](eventbus_07_configuration-and-operations.md) | POST /admin/topics/authorization — authorization updates, generations, TTL, restart baseline (decision: ADR-013) |
| [Retention participants](eventbus_06_persistence_schema_and_replay.md) | POST /admin/consumers/{consumer_id}/decommission — decommission a retention participant (ADMIN role; HTTP 404 for an unknown `consumer_id`, HTTP 422 for an invalid body; a repeated call returns HTTP 200 with `changed: false`) |

## Authentication Model

All endpoints require role-based authentication via the `Authorization` header:

```
Authorization: Bearer ${ROLE_TOKEN}
```

The available roles are:

| Role | Access |
|------|--------|
| PUBLISHER | Publish events |
| CONSUMER | Subscribe, ACK, NACK |
| OPERATOR | Replay, DLQ management |
| MONITORING | Health checks |
| ADMIN | Admin endpoints (`/admin/*`; see the two admin rows in Endpoint Groups) |

Each per-role token grants only its own role. The shared `auth_token` and the `admin_token` are control-plane credentials: they hold only the OPERATOR, MONITORING, and ADMIN roles, hold no PUBLISHER or CONSUMER role, and receive HTTP 403 on `/publish`, `/subscribe`, `/events/{event_id}/ack`, and `/nack`. Consumer routes admit only a CONSUMER-role token with explicit `consumer_id` and topic authorizations; no token bypasses them. The decision is ADR-013; the operating contract is in `eventbus_07_configuration-and-operations.md`.

## Common Patterns

- Error responses use the FastAPI standard `{"detail": "..."}` body, except the HTTP 410 `replay_position_expired` response and the HTTP 409 `generation_conflict` response of the authorization update, which return an `error` field.
- List endpoints paginate with `limit` (bounded by the route definition) and `offset` (`>= 0`) and return an envelope of `total`, `limit`, `offset` and `items`.
- All examples use placeholder values (for example `"Bearer ${TOKEN}"`); no document contains real credentials.
- Requeue semantics are defined in `eventbus_04_dlq_endpoint.md`.

## Keywords

- api-reference
- index
- overview
