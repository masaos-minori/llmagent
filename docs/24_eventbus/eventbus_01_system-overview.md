---
title: "EventBus: System Overview"
area: eventbus
tags:
  - eventbus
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

# EventBus: System Overview

## Purpose

The EventBus provides an internal publish/subscribe infrastructure for LLM agent systems. Producers publish JSON events, and consumers subscribe to topics via SSE and can replay past events.

The EventBus runs as a standalone, operational HTTP service. It is intentionally kept for a planned future integration; its producers and consumers are not yet defined (ADR-006), and future clients use the Publisher/Consumer role model (`eventbus_02_api-reference-index.md`, ADR-013).

## Architecture

The EventBus separates live delivery from the durable record:

- **Live delivery**: an in-memory broker fans each published event out to the matching subscribers, each with its own dedicated queue. Live delivery is a low-latency channel, not the record.
- **Persistence**: events, DLQ state, and consumer offsets live in `eventbus.sqlite`, the only EventBus system of record; the EventBus keeps no event replica. Dead-letter JSON files are derived from SQLite and can be reconstructed from it (ADR-006; behavior in `eventbus_09_publish_durability.md` and `eventbus_06_persistence_schema_and_replay.md`).
- **Replay**: past events are served from SQLite through `/replay` and `/subscribe`. A persisted replay floor makes an expired position detectable instead of silently skipped (`eventbus_11_replay_endpoint.md`).
- **Retention**: retention is state-aware and never deletes by event age alone. An event is purged only after the retention rules in ADR-006 are met (blocker and participant behavior: `eventbus_05_dlq_offsets_and_delivery_semantics.md`).
- **Offsets**: consumer offsets are persisted in SQLite so a consumer can recover after a restart (resume semantics: `eventbus_05_dlq_offsets_and_delivery_semantics.md`).
- **Audit logs**: structured security audit records are operational logs. They are not event persistence, a backup, a replay source, or a recovery source.

## Security Model

The EventBus API uses Bearer-token authentication with role-based access. The role model is in `eventbus_02_api-reference-index.md`; consumer authorization is decided by ADR-013 and operated as described in `eventbus_07_configuration-and-operations.md`.

- **Design assumption**: single-node operation on internal networks or trusted hosts.
- **Access control**: in addition to token authentication, restrict access at the network boundary (firewall, Docker network).
- **Exposure warning**: the EventBus must NOT be directly accessible from the internet.
- **Startup guard**: a non-loopback bind address (including a wildcard address) is rejected unconditionally at configuration validation, and startup does not proceed. No configuration value can permit a public bind (ADR-006).

## Agent Integration Status

The Agent runtime does not use the EventBus. This is intentional, pending the producer/consumer definition recorded in ADR-006 and ADR-013:

- **Event publishing by Agents**: no event producer exists on the Agent side. The HTTP API accepts publishing from any HTTP client that holds a PUBLISHER-role token.
- **SSE subscription by Agents**: no Agent-side subscriber consumes events via `/subscribe`.
- **Agent event topics**: the Agent defines no topics.

## Known Issues

Known issues for this area are tracked in `docs/00_governance/governance_03_issue-and-uncertainty-management.md` (Part 1, Area: EventBus). Offset and resume semantics, including the ACK-order obligation, are described in `eventbus_05_dlq_offsets_and_delivery_semantics.md`.

## Keywords

- eventbus
- system overview
- SQLite
- SSE
- DLQ
- loopback binding
- authentication roles
