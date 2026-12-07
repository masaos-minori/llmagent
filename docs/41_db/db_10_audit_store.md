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
  - adr_02_05_008_db-seven-sqlite-store-separation.md
  - adr_01_index.md
  - adr_02_01_018_platform-audit-writer-process-boundary.md
  - governance_03_issue-and-uncertainty-management.md
  - shared_00_document-guide.md
---

# Audit Store

The decision set for `audit.sqlite` is approved and recorded in
[ADR-018](../10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md), and `NC-004` stays open for
the audit query interface in
[Issue and Uncertainty Management](../00_governance/governance_03_issue-and-uncertainty-management.md).
The event contract, the canonical DDL, store identity handling, the append-only connection, and the
Audit Writer process are current behavior in `scripts/audit_store/`. The Writer
(`scripts/audit_store/writer_main.py`) is a separate process and the only writer of the store. It serves a
Unix domain socket at a fixed path, authenticates callers by kernel peer credentials against an allow-list,
queues appends in a bounded queue, and acknowledges an event only after its commit. It reads its own
settings from `config/audit_writer.toml`, which no client reads. The audit query interface is not
implemented.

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
Schema authority for this store, and every other document links to that row. The canonical source is
`scripts/audit_store/ddl.py`.

A schema change is decided as a new canonical shape with its own identity stamp, in the same shape the
migration policy in [db_03](db_03_architecture_and_schema-migration-and-scaling.md) records. A file
created with the previous shape is resolved by the operator runbook below, never upgraded where it
stands.

### Event contract

`scripts/audit_store/events.py` is the single authority for the event shape, and no consumer decides the
record shape locally. Field meanings are the same for an Agent event and an MCP event.

| Field | Meaning |
|---|---|
| `event_id` | caller-supplied event identifier; a duplicate is refused |
| `schema_version` | contract version the row was written under |
| `event_type` | closed-vocabulary name of the event kind |
| `occurred_at` | UTC epoch seconds of the event |
| `recorded_at` | UTC epoch seconds stamped by the store at append time |
| `service` | emitting service or process |
| `service_instance_id` | one run of a service, so a restart is distinguishable from the same service name |
| `stream_id` | hash-chain stream the event belongs to |
| `event_seq` | per-stream sequence allocated by the store during the append transaction |
| `source` | origin of the record within the emitting service |
| `actor_type` | kind of actor the event is attributed to |
| `actor_id_hash` | actor identifier carried as a hash, never raw |
| `session_id` | conversation or connection session the event belongs to |
| `turn_id` | turn identifier |
| `workflow_id` | workflow the event belongs to |
| `task_id` | workflow task, never a turn identifier |
| `operation_id` | one operation across its intent and completion records |
| `request_id` | request correlation identifier shared by Agent and MCP events |
| `idempotency_key_hash` | hash of the idempotency key, never the raw key |
| `args_hash` | hash of the tool arguments |
| `tool_name` | tool the event is about |
| `target_type` | kind of object the operation acts on |
| `target_id` | identifier of that object |
| `outcome` | closed-vocabulary outcome of the event |
| `write_outcome` | write-phase outcome aligned with `scripts/shared/write_outcome.py`; empty for a non-write event |
| `error_code` | closed-vocabulary failure code; empty when no failure occurred |
| `details_json` | the only unstructured field: per-`event_type` allow-listed keys only |
| `previous_hash` | `record_hash` of the preceding row in the same stream |
| `record_hash` | hash-chain value computed by the store at append time |

`event_type`, `outcome`, `error_code`, and `write_outcome` are closed vocabularies frozen in the contract
module. The frozen values are the union of the values the live emitters produce, so the contract is never a
subset of what a caller can emit. `write_outcome` is the opaque closed enum defined in
`scripts/shared/write_outcome.py`, and its spelling stays there.

`details_json` accepts only the keys allow-listed for its `event_type`; a truncated preview keeps original
length, content hash, and a truncation flag. An absolute path or URL in any value is refused, which is the
compensation for the missing secrets-masker defense recorded in the plan. Validation names the field and the
offending value, and an event above the contract's size limit is refused.

#### Normalization map

Legacy names are not carried alongside the contract names; the contract holds only the normalized name.

| Former name | Contract field | Change in meaning |
|---|---|---|
| `event` | `event_type` | closed vocabulary instead of a free-text label |
| `ts` | `occurred_at` | UTC epoch seconds instead of a per-emitter timestamp |
| `error_type` | `error_code` | closed vocabulary instead of an exception name |
| `mcp_request_id` | `request_id` | one request correlation field for Agent and MCP events |
| `task_linkage` | `task_id` | the workflow task instead of a turn identifier |

`turn_id` stays the turn identifier, and `task_id` no longer carries one. The code comments in
`scripts/audit_store/events.py` cite this table as the source of the map, and emission migration happens in
the next issue.

### Stream choice

A stream is the sequence `stream_id` names, and the store allocates `event_seq` per stream from the stream
head. The working assumption for the DDL shape is one stream per `service_instance_id`, so a restart of the
same instance continues its own chain. Whether the store instead uses a single global stream is PENDING
(Needs confirmation; NC-005): no owner decision is recorded in the repository. The choice does not change
the contract fields, only how `stream_id` is filled.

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

The identity parts are the store UUID, the generation, `PRAGMA user_version`, the schema fingerprint, and
the installation marker beside the store file. The stamp, the generation, and the marker naming are the same
parts the vocabulary above records for the dedup store, so one reader-facing rule applies to both stores: a
state that is not `healthy` is a refusal, and a refusal changes no file.

- the stamp is written only at creation, and `PRAGMA user_version` holds the first stamped value; there is no
  migration runner for this store, so any other value is `schema_mismatch`,
- the schema fingerprint is accepted only through the shared comparison in
  `scripts/shared/schema_fingerprint.py`, never through a recomputed hash,
- the installation marker and the identity row must name the same store UUID; a marker that names a different
  store is `replaced`,
- a file that carries tables but no identity row is `legacy_or_unverified`, and it is never recreated empty.

### Lifecycle

1. Creation: the store is created by the Audit Writer, the write owner named in
   [ADR-018](../10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md), when it first opens the
   path and no installation marker exists; the store is stamped at creation and reaches `healthy` on the
   next open. Clients never create it. A missing file whose installation marker still exists is the
   `lost` state: the Writer refuses to start and never recreates the store.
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

## Append-only guarantees

- `append(event)` is the only write path on a runtime connection, and a caller has no arbitrary-SQL surface.
- The runtime connection runs under an authorizer that denies DDL, `DELETE`, and `UPDATE` on the audit event
  rows; the canonical DDL alone does not enforce append-only, so the authorizer is the enforcement point.
- The stream-head bookkeeping row is the only row the store itself mutates, because the allocated sequence
  has to move with the inserted event in the same transaction.
- The event insertion and the stream-head update share one short write transaction, so the stored sequence is
  never ahead of the row.
- A duplicate `event_id` is refused, and a `event_seq` that is not the allocated next value for its stream is
  refused.
- `record_hash` is SHA-256 over the canonical JSON serialization of the event without `record_hash`,
  concatenated with `previous_hash`, with keys sorted so the chain is recomputable from the stored rows.
- Durability on the append connection is WAL, `synchronous=FULL`, `foreign_keys=ON`, and a bounded busy
  timeout; a committed event stays visible after the connection is reopened without a clean close.
- This store does not use the shared DB helper, which does not provide the durability, authorizer, and
  identity behavior the audit store requires.
- Retention, backup, restore, and integrity verification sit behind separate authenticated maintenance
  connections and are outside this contract; they must not share the runtime connection.
- The import-layer contract keeps the package a leaf: it is importable by `agent` and `mcp_servers` and
  imports nothing from them, from `rag`, or from `db`. `tests/audit_store/test_package_contract.py` reads the
  contract from `.importlinter` rather than restating it.

## Verification references

The contract, DDL, identity handling, and the append path are covered by tests under
`tests/audit_store/`: closed vocabularies tested per value, the normalization map, validation refusal, DDL
creation, identity refusal and drift, duplicate and stream-sequence refusal, the insert and stream-head
transaction, the runtime authorizer, and the import-layer contract read from `.importlinter`. The expected
writer-process evidence is still open: a test that a non-`healthy` classification refuses without changing
the file, and a test that the archived copy is retained. The invariant-matrix rows for that evidence are
added when the tests exist.

## Keywords

- audit store
- audit.sqlite
- DDL authority
- event contract
- normalization map
- stream choice
- store identity
- refused state
- append-only
- hash chain
- operator runbook
