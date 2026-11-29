---
title: "Event Bus: System Overview"
area: eventbus
tags:
  - event-bus
  - system-overview
  - architecture
  - pub-sub
  - sse
  - security-model
  - authentication
related:
  - eventbus_00_document-guide.md
  - eventbus_03_dlq_operations.md
  - eventbus_07_configuration-and-operations.md
  - eventbus_02_api-reference-index.md
  - governance_03_issue-and-uncertainty-management.md
  - eventbus_05_dlq_offsets_and_delivery_semantics.md
---

# Event Bus: System Overview

## Purpose

The Event Bus provides an internal publish/subscribe infrastructure for LLM agent systems. Producers publish JSON events, and consumers subscribe to topics via SSE and can replay past events.

> **Note:** The Event Bus HTTP API is fully implemented as a standalone service and is operational.
> The Agent runtime does not publish to or subscribe from the Event Bus. This documentation describes the Event Bus as an independent component.
> The Event Bus is intentionally kept for a planned future integration; its producers and consumers are not yet defined (ADR-006, keep decision recorded 2026-11-09), and future clients use the Publisher/Consumer role model (`eventbus_02_api-reference-index.md`, ADR-013).

## Architecture

The Event Bus uses an in-memory pub/sub broker (`EventBroker`) for live event delivery. Each subscriber has its own dedicated `asyncio.Queue`, and the broker fans out events to relevant subscribers based on topic filters.

- **Live Delivery**: `EventBroker` provides topic-based fan-out via `asyncio.Queue`.
- **Replay**: Past events are replayed from SQLite through the `/replay` and `/subscribe` endpoints.
- **Persistence**: All events and DLQ state are stored in `eventbus.sqlite`, the only EventBus system of record (ADR-006); the EventBus keeps no event replica. Each DLQ event also has a per-event JSON file (`{event_id}.json`) in the dead-letter directory, which is derived from SQLite and can be reconstructed from it.
- **Audit Logs**: Structured security audit records are operational logs. They are not event persistence, a backup, a replay source, or a recovery source.
- **Retention**: Retention is state-aware and bounded (see `eventbus_05_dlq_offsets_and_delivery_semantics.md`): a dedicated task purges at most one Event per cycle once every active retention participant has acknowledged it or been decommissioned, no blocker (incomplete DLQ state, legal hold) applies, and the consumer delivery and outbox rows leave as one purge unit; a persisted replay floor makes expired positions detectable (ADR-006 Decision Details 18 to 20). No age criterion is applied: the `events` table stores no EventBus-generated event timestamp, so eligibility is the blocker set only, oldest-first.
- **Offset Management**: Offsets are persisted in SQLite (`consumer_offsets` table) to facilitate consumer recovery.

## Security Model

The Event Bus API uses Bearer-token authentication with role-based access (publisher, consumer, operator, monitoring, admin) and optional per-token `consumer_id` and topic allowlists. See `eventbus_02_api-reference-index.md` for the role model.

- **Design Assumption**: Intended for single-node operation on internal networks/trusted hosts.
- **Access Control**: In addition to token authentication, access should be restricted at the network boundary (firewall, Docker network).
- **Exposure Warning**: The Event Bus must NOT be directly accessible from the internet.
- **Startup Guard**: Binding to any non-loopback address (including wildcard addresses) is rejected unconditionally at config-load time (`EventBusConfig.__post_init__()`, `scripts/eventbus/config.py`) — `ValueError` is raised, and startup does not proceed. No configuration value can permit a public bind.

## Agent Integration Status

The Agent runtime does not use the Event Bus:

- **Event publishing by Agents**: No event producer exists on the Agent side. The Event Bus HTTP API accepts publishing from any HTTP client.
- **SSE subscription by Agents**: No Agent-side subscriber consumes events via `/subscribe` SSE.
- **Agent event topics**: No topics are defined by the Agent. This status is intentional, pending the producer/consumer definition recorded in ADR-006 and ADR-013.

## Known Issues

Known issues for this area are tracked in `docs/00_governance/governance_03_issue-and-uncertainty-management.md` (Part 1, Area: EventBus): EVENTBUS-001 (the code still appends `events.jsonl`, which ADR-006 no longer permits). Offset and resume semantics, including the ACK-order obligation, are described in `eventbus_05_dlq_offsets_and_delivery_semantics.md`.

## Keywords

- event bus
- system overview
- SQLite
- SSE
- DLQ
- loopback binding
- authentication roles
