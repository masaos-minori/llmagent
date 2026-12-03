---
title: "Event Bus: Document Guide"
area: eventbus
tags:
  - eventbus
  - document-guide
related:
  - eventbus_01_system-overview.md
  - eventbus_02_api-reference-index.md
  - eventbus_03_dlq_operations.md
  - eventbus_04_dlq_endpoint.md
  - eventbus_09_publish_durability.md
  - eventbus_10_health_endpoint.md
  - eventbus_11_replay_endpoint.md
  - eventbus_12_ack_nack_endpoints.md
  - eventbus_06_persistence_schema_and_replay.md
  - eventbus_05_dlq_offsets_and_delivery_semantics.md
  - eventbus_07_configuration-and-operations.md
  - eventbus_08_reference_api.md
  - governance_03_issue-and-uncertainty-management.md
  - governance_01_documentation-policy.md
  - governance_02_documentation-metadata.md
  - governance_04_documentation-checks.md
---
# Event Bus: Document Guide

## Purpose

These documents describe the implementation of `scripts/eventbus/`. Use them when implementing, debugging, or extending the Event Bus functionality.

## Reading Order

| Category | File |
|---|---|
| Overview & Architecture | `eventbus_01_system-overview.md` |
| Publish, subscribe and DLQ promotion | `eventbus_03_dlq_operations.md` |
| Publish durability | `eventbus_09_publish_durability.md` |
| HTTP API index and authentication model | `eventbus_02_api-reference-index.md` |
| Endpoint references: DLQ, health, replay, ACK/NACK | `eventbus_04_dlq_endpoint.md`, `eventbus_10_health_endpoint.md`, `eventbus_11_replay_endpoint.md`, `eventbus_12_ack_nack_endpoints.md` |
| Persistence & Schema | `eventbus_06_persistence_schema_and_replay.md` |
| Delivery Semantics & Consumer Responsibilities | `eventbus_05_dlq_offsets_and_delivery_semantics.md` |
| Configuration, Security Constraints & Operations | `eventbus_07_configuration-and-operations.md` |
| Reference API (for detailed verification) | `eventbus_08_reference_api.md` |
| Known Issues & Pending Items | `governance_03_issue-and-uncertainty-management.md` (Part 1, Area: EventBus) |

## AI Query Routing

| Question | Rule |
|---|---|
| Event Bus design intent & architecture | `eventbus_01` |
| Publishing / subscribing, subscribe start position, DLQ promotion | `eventbus_03` |
| Publish durability | `eventbus_09` |
| Retention, purge blockers, DLQ artifact and archive lifecycle | `eventbus_05` (canonical), `eventbus_07` (operator view) |
| Replay floor and HTTP 410 for expired positions | `eventbus_11` (canonical) |
| Consumer authorization (allowlist, generations, TTL, restart baseline) | `eventbus_07` (canonical), `eventbus_12`, `eventbus_02` |
| Capacity and readiness signals | `eventbus_10`, `eventbus_07` |
| Replay endpoint | `eventbus_11` |
| ACK / NACK endpoints and state transitions | `eventbus_12` |
| DLQ list / requeue endpoints | `eventbus_04` |
| Health endpoint | `eventbus_10` |
| API index, roles and authentication | `eventbus_02` |
| Persistence layer & canonical data | `eventbus_06` |
| Delivery semantics & consumer responsibilities | `eventbus_05` |
| Configuration, bind address, health checks & operations | `eventbus_07` |
| API details, types & schemas | `eventbus_08` |
| Known issues & specification inconsistencies | `governance_03_issue-and-uncertainty-management.md` (Part 1, Area: EventBus) |

## Canonical Sources

See EventBus runtime-behavior and EventBus persistence-schema in the Canonical Source Registry. `eventbus.sqlite` is the only EventBus system of record (ADR-006); structured security audit logs are separate operational logs, and dead-letter JSON files are derived artifacts reconstructable from SQLite.

## Known Issues / Deferred Items

Known limitations, specification gaps, and pending items are centrally managed in `governance_03_issue-and-uncertainty-management.md` (Part 1, Area: EventBus). Do not duplicate them in individual chapters; the chapters cite the Known Issue ID where current code differs from the documented contract.

## Reference API

`eventbus_08_reference_api.md` is the Reference API containing detailed API specifications (type definitions, schemas, endpoint specifications). Refer to it as needed after verifying design decisions, but it is separate from the core design documentation.

## Governance

Cross-cutting documentation rules and policies:

- [Documentation Policy](../00_governance/governance_01_documentation-policy.md)
- [Documentation Metadata](../00_governance/governance_02_documentation-metadata.md)
- [Issue and Uncertainty Management](../00_governance/governance_03_issue-and-uncertainty-management.md)
- [Documentation Checks](../00_governance/governance_04_documentation-checks.md)

## Keywords

- eventbus
- document-guide
