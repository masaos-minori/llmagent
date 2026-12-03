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
| [Consumer Authorization](eventbus_07_configuration-and-operations.md#consumer-authorization) | POST /admin/topics/authorization — authorization updates, generations, TTL, restart baseline |
| [Retention participants](eventbus_06_persistence_schema_and_replay.md#retention-maintenance-state) | POST /admin/consumers/{consumer_id}/decommission — decommission a retention participant (ADMIN role; HTTP 404 for an unknown `consumer_id`, HTTP 422 for an invalid body, a repeated call returns HTTP 200 with `changed: false`) |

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
| ADMIN | `${ADMIN_TOKEN}` | Admin endpoints (`/admin/*`; see the two Admin rows in Endpoint Groups) |

Each per-role token grants only its own role. The shared `auth_token` and the `admin_token` are control-plane credentials: they hold only the OPERATOR, MONITORING, and ADMIN roles, hold no PUBLISHER or CONSUMER role, and receive HTTP 403 on `/publish`, `/subscribe`, `/events/{event_id}/ack`, and `/nack`. Consumer routes admit only a CONSUMER-role token with explicit `consumer_id` and topic authorizations; no token bypasses them. The contract is defined in [Consumer Authorization](eventbus_07_configuration-and-operations.md#consumer-authorization) (`scripts/eventbus/auth.py`; ADR-013).

## Common Patterns

- Error responses use the FastAPI standard `{"detail": "..."}` body.
- List endpoints paginate with `limit` (bounded by the route definition) and `offset` (`>= 0`) and return an envelope of `total`, `limit`, `offset` and `items`.

## Security Notes

- All examples use placeholder values (e.g., `"Bearer ${TOKEN}"`) — no real credentials or secrets.
- Consumer authorization: see [Consumer Authorization](eventbus_07_configuration-and-operations.md#consumer-authorization).
- Requeue semantics: see [DLQ Endpoint](eventbus_04_dlq_endpoint.md).

## Keywords

- api-reference
- index
- overview
