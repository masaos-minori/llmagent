---
title: "DB Architecture and Schema - Audit Store"
area: shared
tags:
  - shared
  - db
  - sqlite
  - audit-store
  - store-identity
  - lifecycle
  - operator-runbook
related:
  - db_08_active_databases.md
  - db_07_api_and_operations-recovery-and-reference.md
  - db_03_architecture_and_schema-migration-and-scaling.md
  - adr_02_05_008_db-six-sqlite-store-separation.md
  - adr_01_index.md
  - adr_02_01_018_platform-audit-writer-process-boundary.md
  - governance_03_issue-and-uncertainty-management.md
  - shared_00_document-guide.md
---

# Audit Store

The decision set for `audit.sqlite` is pending approval: it is recorded in
[ADR-018](../10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md) and tracked by `AAL-043`,
and `NC-004` stays open in
[Issue and Uncertainty Management](../00_governance/governance_03_issue-and-uncertainty-management.md)
Part 2. Nothing below is current behavior: the store does not exist in code, and the wording states
the design the later implementation issue realizes once the approval is recorded.

This document owns the store-level architecture facts for `audit.sqlite`: DDL authority, store
identity handling, lifecycle, and the operator resolution runbook. The process-boundary decisions
(write owner, IPC contract, caller authentication, permission convention, availability, logging
separation) belong to
[ADR-018](../10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md) and are reached by link,
not restated here. The recovery-policy comparison stays in ADR-008's Recovery Policy Matrix, and the
recovery procedure itself is owned by [db_07](db_07_api_and_operations-recovery-and-reference.md)
section 9. The store inventory and its per-store attributes are owned by
[db_08](db_08_active_databases.md), which this section reaches through a link.

## The `audit.sqlite` store

### DDL authority

One source is the canonical DDL for the audit store, and it is the only place the shape is written.
No other document restates the DDL: the inventory row in [db_08](db_08_active_databases.md) names the
Schema authority for this store, and every other document links to that row. The source is chosen by
the later implementation issue; this document records the ownership rule, not the file path, because
no DDL exists yet.

A schema change is decided as a new canonical shape with its own identity stamp, in the same shape the
migration policy in [db_03](db_03_architecture_and_schema-migration-and-scaling.md) records. A file
created with the previous shape is resolved by the operator runbook below, never upgraded where it
stands.

### Store identity

Identity handling uses the state vocabulary recorded in
[db_09](db_09_mcp_dedup_and_execution_snapshot.md); this document does not redefine those states, it
states how the audit store behaves in them:

- the store stamps its identity at first creation and compares that stamp on every open,
- a store whose identity stamp is missing, names a different store, or has drifted from the canonical
  shape is refused, and the refusal names the state and the file path,
- a refused store is never silently recreated empty and never migrated automatically; the states
  `lost`, `replaced`, `legacy_or_unverified`, `schema_mismatch`, and `identity_mismatch` all end in a
  refusal that only the operator runbook resolves.

The identity stamp, the generation, and the marker naming are the same three parts the vocabulary
above records for the dedup store, so one reader-facing rule applies to both stores: a state that is
not `healthy` is a refusal, and a refusal changes no file.

### Lifecycle

1. Creation: the store is created by the write owner named in
   [ADR-018](../10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md), stamped at creation,
   and reaches `healthy` on the next open. Clients never create it.
2. Refused states: every non-`healthy` classification is a refusal reported to the caller as a typed
   error, and the audit-required operation is treated as denied.
3. Resolution: archive-and-recreate is the only resolution path, and it runs as an operator action
   under the runbook, recorded with the previous generation and the new generation. The runbook entry
   belongs to the store inventory row in [db_08](db_08_active_databases.md), and the corruption
   boundary is owned by [db_07](db_07_api_and_operations-recovery-and-reference.md) section 9.

The store is an authoritative record, so a lost file is not rebuilt from any source: resolution
creates an empty generation only when the operator runs the runbook, and the audit evidence in the
archived file is retained as the archived copy, not as recoverable rows.

### Operator resolution runbook

The runbook step is the same shape the dedup store's runbook has, in the vocabulary above: record the
previous generation, archive the refused file with its sidecars, remove the identity marker, create a
new generation, and log the decision line. For the audit store two conditions are added:

- the archive is the audit evidence of record for the period the refused file covered, so the operator
  records the archive path as the evidence location before creating a new generation,
- no automatic action runs: an empty or missing file alone resolves nothing, and no process may create
  a generation on its own.

Runbook ownership: [db_08](db_08_active_databases.md) holds the inventory row and the runbook entry for
this store; the integrity-check and restoration sequence stays in
[db_07](db_07_api_and_operations-recovery-and-reference.md) section 9.

## Verification references

No automated test covers `audit.sqlite`: the store, its DDL, and its identity handling exist only as
the decision set awaiting approval. Expected evidence, once the implementation lands: a test that a non-`healthy`
classification refuses without changing the file, and a test that the archived copy is retained. The
invariant-matrix rows for that evidence are added when the tests exist; the ADR index carries no row
for this store today.

## Keywords

- audit store
- audit.sqlite
- DDL authority
- store identity
- refused state
- operator runbook
