---
title: "EventBus: Document Guide"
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
# EventBus: Document Guide

## Purpose

These documents describe the intent, boundaries, constraints, and operating notes of the EventBus service. Use them when implementing, debugging, extending, or operating the EventBus. Design decisions are owned by the ADRs listed under Canonical Sources; the chapters state current behavior and refer to those ADRs instead of restating the decisions.

## Reading Order

| Category | File |
|---|---|
| Overview and architecture | `eventbus_01_system-overview.md` |
| Publish, subscribe and DLQ promotion | `eventbus_03_dlq_operations.md` |
| Publish durability | `eventbus_09_publish_durability.md` |
| HTTP API index and authentication model | `eventbus_02_api-reference-index.md` |
| Endpoint references: DLQ, health, replay, ACK/NACK | `eventbus_04_dlq_endpoint.md`, `eventbus_10_health_endpoint.md`, `eventbus_11_replay_endpoint.md`, `eventbus_12_ack_nack_endpoints.md` |
| Persistence and schema | `eventbus_06_persistence_schema_and_replay.md` |
| Delivery semantics and consumer responsibilities | `eventbus_05_dlq_offsets_and_delivery_semantics.md` |
| Configuration, security constraints and operations | `eventbus_07_configuration-and-operations.md` |
| Reference API (detailed verification) | `eventbus_08_reference_api.md` |
| Known issues and pending items | `governance_03_issue-and-uncertainty-management.md` (Part 1, Area: EventBus) |

## AI Query Routing

| Question | Rule |
|---|---|
| EventBus design intent and architecture | `eventbus_01` |
| Publishing, subscribing, subscribe start position, DLQ promotion | `eventbus_03` |
| Publish success condition and publish failure behavior | `eventbus_09` |
| Retention, purge blockers, DLQ artifact and archive lifecycle | `eventbus_05` (canonical behavior), `eventbus_07` (operator view); decision: ADR-006 |
| Replay floor and HTTP 410 for expired positions | `eventbus_11` (canonical behavior); decision: ADR-006 |
| Consumer authorization (allowlist, generations, TTL, restart baseline) | ADR-013 (decision), `eventbus_07` (operator view), `eventbus_12`, `eventbus_02` |
| Health, readiness, liveness and capacity signals | `eventbus_10` (canonical), `eventbus_07` (operator view) |
| Replay endpoint | `eventbus_11` |
| ACK / NACK endpoints and state transitions | `eventbus_12` |
| DLQ list and requeue endpoints | `eventbus_04` |
| API index, roles and authentication | `eventbus_02` |
| Persistence layer, canonical data and database recovery contract | `eventbus_06`; decisions: ADR-006 (persistence), ADR-008 (store separation), ADR-020 (recovery) |
| Delivery semantics and consumer responsibilities | `eventbus_05` |
| Configuration, bind address and operations | `eventbus_07` |
| API details, types and schemas | `eventbus_08` |
| Known issues and specification inconsistencies | `governance_03_issue-and-uncertainty-management.md` (Part 1, Area: EventBus) |

## Canonical Sources

Document-level canonical sources are defined in the [Canonical Source Registry](../00_governance/governance_01_documentation-policy.md#canonical-source-registry). The EventBus design decisions are owned by these ADRs, and an EventBus chapter does not redefine them:

| Decision area | Owner |
|---|---|
| Persistence, `eventbus.sqlite` as the only system of record, publish success, DLQ state, retention, replay floor, loopback bind | [ADR-006](../10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md) |
| Authentication and consumer authorization | [ADR-013](../10_adr/adr_02_04_013_eventbus-authentication-authorization.md) |
| Database store separation and the recovery policy of the EventBus database | [ADR-008](../10_adr/adr_02_05_008_db-sqlite-store-separation.md), [ADR-020](../10_adr/adr_02_05_020_db-sqlite-store-recovery.md) |

Structured security audit logs are separate operational logs, and dead-letter JSON files are derived artifacts reconstructable from SQLite (ADR-006).

## Known Issues / Deferred Items

Known limitations, specification gaps, and pending items are centrally managed in `governance_03_issue-and-uncertainty-management.md` (Part 1, Area: EventBus). Do not duplicate them in individual chapters; the chapters cite the Known Issue ID where current code differs from the documented contract.

## Reference API

`eventbus_08_reference_api.md` holds the detailed API specifications (type definitions, schemas, endpoint specifications). Consult it after verifying design decisions; it is separate from the core design documentation.

## Governance

Cross-cutting documentation rules and policies:

- [Documentation Policy](../00_governance/governance_01_documentation-policy.md)
- [Documentation Metadata](../00_governance/governance_02_documentation-metadata.md)
- [Issue and Uncertainty Management](../00_governance/governance_03_issue-and-uncertainty-management.md)
- [Documentation Checks](../00_governance/governance_04_documentation-checks.md)

## Keywords

- eventbus
- document-guide
