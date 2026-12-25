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
  - adr_02_05_008_db-sqlite-store-separation.md
  - adr_01_index.md
  - adr_02_01_018_platform-audit-writer-process-boundary.md
  - governance_03_issue-and-uncertainty-management.md
  - shared_00_document-guide.md
---

# Audit Store

The decision set for `audit.sqlite` is approved and recorded in
[ADR-018](../10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md), and this document is the
canonical source for the audit query interface, whose read path is current behavior. The event contract, the canonical DDL, store identity handling, the append-only connection, and the
Audit Writer process are current behavior in `scripts/audit_store/`. The Writer
(`scripts/audit_store/writer_main.py`) is a separate process and the only writer of the store. It serves a
Unix domain socket at a fixed path, authenticates callers by kernel peer credentials against an allow-list,
queues appends in a bounded queue, and acknowledges an event only after its commit (outcomes:
[Writer outage evidence](#writer-outage-evidence)). It reads its own
settings from `config/audit_writer.toml`, which no client reads. The bounded read path, the export writer,
the verified backup path, and the offline restore path are current behavior, described below.

This document owns the store-level architecture facts for `audit.sqlite`: DDL authority, store
identity handling, lifecycle, and the operator resolution runbook. The process-boundary decisions
(write owner, IPC contract, caller authentication, permission convention, availability, logging
separation) belong to
[ADR-018](../10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md) and are reached by link,
not restated here. The recovery-policy comparison stays in ADR-020's Recovery Policy Matrix, and the
recovery procedure itself is owned by [db_07](db_07_api_and_operations-recovery-and-reference.md)
section 9. Store inventory and per-store attributes: [db_08](db_08_active_databases.md).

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
| `error_code` | closed-vocabulary failure code; empty when no failure occurred; the emitter that produces each member is named with the vocabulary statement below |
| `details_json` | the only unstructured field: per-`event_type` allow-listed keys only |
| `previous_hash` | `record_hash` of the preceding row in the same stream |
| `record_hash` | hash-chain value computed by the store at append time |

`event_type`, `outcome`, `error_code`, and `write_outcome` are closed vocabularies frozen in the contract
module. The frozen values are the union of the values the live emitters produce, so the contract is never a
subset of what a caller can emit. `write_outcome` is the opaque closed enum defined in
`scripts/shared/write_outcome.py`, and its spelling stays there. The two audit-failure members answer
different conditions, so they cannot be read as one policy: `audit_unavailable` is the Writer that cannot be
reached at append time, and the shell call boundary is the emitter that produces it, reporting it on the
result contract when the append is refused; `audit_persist_failed` answers the other condition, a persist
refused after the call's work landed. The vocabulary is carried by the contract module and validated there,
and no persisted constraint carries it, so a new member needs no schema change.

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
head. The decision (owner, 2026-12-09) is one stream per `service_instance_id`. Every process start
generates its own instance id (a fresh random identifier in the Agent and in each MCP server), so a restart
begins a new stream with its own sequence and chain instead of continuing the previous one, and a chain
never spans more than one process lifetime. That keeps chain verification and the retention prefix local to
one producer lifetime: a gap or a truncation is attributed to one stream, and it does not invalidate the
verification of any other producer's stream. A single global stream was rejected for that reason. The
choice does not change the contract fields, only how `stream_id` is filled (the client stamps it with its
instance id).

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
the installation marker beside the store file. These are the same
parts the vocabulary above records for the dedup store, and a refusal changes no file.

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
   under the [runbook](#operator-resolution-runbook), recorded with the previous generation and the new generation.

The store is an authoritative record, so a lost file is not rebuilt from any source: resolution
creates an empty generation only when the operator runs the runbook, and the audit evidence in the
archived file is retained as the archived copy, not as recoverable rows.

### Capacity policy

The Writer samples the store on its own interval and classifies each reading into `ok`,
`warning`, or `critical`, the levels of the shared capacity vocabulary (`scripts/audit_store/capacity.py`). The classification is the single
decision for this store: the reply, the client, and the call boundary report what it decided, and no
other module re-decides it.

- What is sampled: the store file size, the `-wal` sidecar size, and free disk at the store
  directory decide the state, and the worst contributing measure wins. The queue depth, the last
  commit time, the latency percentiles, and the timeout and busy counters are reported but decide no
  state. A measure the sample cannot take is never `ok`, so an unreadable measure classifies as
  critical.
- Thresholds: each measure carries a warning and critical pair read from the Writer configuration, in
  the shared unit (megabytes for the sizes and for free disk), validated so each pair agrees with that
  measure's severity direction (warning below critical for a size, above critical for free disk; an
  equal pair is refused). The sampling interval is a configuration key in seconds. The values themselves
  are set in `config/audit_writer.toml` and are not restated here. A
  key the loader no longer reads is rejected by name.
- Vocabulary: the levels, the severity-direction rule, and the units follow the canonical vocabulary
  `scripts/shared/capacity_metrics.py` owns, so the monitoring vocabulary in
  [agent_10_05](../23_agent/agent_10_05_operations-and-observability-monitoring.md) describes this
  store's levels too. Two rules stay specific to this store: an unreadable measure is never `ok`, and
  the worst contributing measure decides the level.
- Recovery: the published level leaves `critical` only after two consecutive normal samples, the shared
  revalidation rule. Its integrity confirmation holds while the Writer serves, because a chain that
  fails the startup verification refuses to start.
- Fail-closed rule: at critical a new intent record is refused with the typed capacity code, while the
  completion record of an operation that already ran is still appended, so the audit trail stays
  complete for work that happened. A saturated queue keeps its own code, so a full queue and a
  critical store stay distinguishable. The rule is a state reported to the caller, not an action: no
  alert, escalation, or operator step is defined here, which keeps this section consistent with the
  monitoring document that only reports.

The state reaches the consumer through the `status` reply, which carries the state and the readings
with no path or identity in them, and through the client's decision on new operations that the call
boundary reads before a side-effecting handler runs.

### Writer outage evidence

An audit record proves only that the Writer appended an event with those fields. For a write call, the
completion record of the operation (the same `operation_id` or `request_id`, `outcome` `ok`, and an
applied-type `write_outcome`) is the only audit evidence that the write landed. An intent record alone
proves nothing about the effect, because it is appended before the write, and the absence of a record
proves nothing about the absence of an effect.

An append has three outcomes. `persisted` means the row is committed and the reply carries the stored
record hash. `refused` means a typed code was decided before the row was written. `unknown` means the
request was sent and no acknowledgement came, so the record may have committed after the caller gave up.

What the trail shows when the Writer cannot be reached depends on when the append is refused:

| State of the trail | What it shows |
|---|---|
| Intent append refused (tools with an intent phase: file delete, GitHub writes) | The write did not start; the caller receives the typed refusal. |
| Intent recorded, completion append refused | The write landed. The caller's `applied_audit_failed` response is the primary evidence, because the store holds no completion record. |
| Intent recorded, completion missing, and the caller's response also lost | The state is `outcome_unknown`; the audit trail alone cannot decide it. |
| Append sent with no acknowledgement | The outcome is unknown; the absence of a record does not prove the record is absent. |
| Tools with no intent phase (file write, git, shell) | A completion record is the only audit evidence; without it nothing is shown. |

A resend of an event whose contract content matches the stored row is answered as `persisted` with the
stored record hash, so the caller reads the same hash the first append would have returned. A resend with
different content is refused, which is what makes the at-most-once resend safe.

The audit-side reconcile result uses the reconcile vocabulary of the call-state contract. It is
produced by the audit reconciler from the query rows for one call: the reconciler reads `outcome` and
`write_outcome` and looks the call up by `idempotency_key_hash`. A completion record with an
applied-type outcome is `evidence_found`. An intent record only, or no record, is `no_evidence`.
Conflicting completion records for one operation are `ambiguous`. A state in which the
query cannot be made, such as an unreachable Writer or a period beyond the query bound, is
`unverifiable`. No result authorizes re-execution of a side-effecting tool. A call with no registered
reconciler, or whose tool declares no reconciliation, reports `not_reconcilable`; a reconciler that
fails reports `reconciler_failed`.

### Operator resolution runbook

The runbook step is the same shape the dedup store's runbook has, in the vocabulary above: record the
previous generation, archive the refused file with its sidecars, remove the identity marker, create a
new generation, and log the decision line. For the audit store two conditions are added:

- the archive is the audit evidence of record for the period the refused file covered, so the operator
  records the archive path as the evidence location before creating a new generation,
- no automatic action runs: an empty or missing file alone resolves nothing, and no process may create
  a generation on its own.

Runbook ownership: [db_08](db_08_active_databases.md) holds the inventory row for
this store and this section holds its runbook; the integrity-check and restoration sequence stays in
[db_07](db_07_api_and_operations-recovery-and-reference.md) section 9.

The commands that read, copy, and restore this store are the operator path for those operations: `query`,
`export`, and `backup` run against the maintenance socket, while `restore` runs with the Writer stopped,
because it changes the file the Writer owns. `resolve` is the one operator command that writes: it appends
one record on the maintenance socket rather than reading, copying, or restoring. The recovery drill is that
path run against a temporary store,
`tests/integration/test_audit_recovery_drill.py`, and the step sequence it follows is recorded in
[db_07](db_07_api_and_operations-recovery-and-reference.md) section 12.

The backup and restore rules the operator depends on are:

- the backup root is created by the deployment layout with owner-only permissions, and every generation inside
  it is written with owner-only permissions explicitly rather than through the process umask;
- `backup_generations` bounds how many generations the root holds, counted from the manifests, and a generation
  whose manifest cannot be read is neither removed nor counted, so retention cannot delete a generation it
  cannot identify;
- a restore validates the candidate before it moves anything: the manifest fields, the candidate's own identity
  row, and the lineage the manifest records as `source_store_path_hash`. A candidate that passes is activated
  by rename, and the file it replaces is kept beside it rather than removed;
- a restore refuses while the maintenance socket answers, and refuses a `-wal` sibling of the live store that
  predates the run, because those frames belong to the store being replaced. That refusal is the command's
  pre-open step: the connection the command opens to write its own completion record creates the sidecar
  itself, so the check cannot run after the open;
- the completion record of a restore is appended after activation, through the connection opened when the
  record is written, so it lands on the activated store rather than on the file that was moved aside.

#### Per-call resolution after a Writer outage

A no-auto-retry outcome (`applied_audit_failed`, `outcome_unknown`) is resolved by an operator, call by call:

1. Take the `request_id` from the caller's result and look the operation up with `query`, filtering on
   `request_id` or `operation_id` for the period of the call.
2. Classify the result with the table in [Writer outage evidence](#writer-outage-evidence). For a lost
   response, the audit reconciler answers this step from the query rows of the call.
3. When no completion record exists, check the target by the tool's declared `reconciliation_policy`:
   the local state for `local_state`, the external system's own records for `external_state`. A tool
   declared `not_required` has nothing to resolve.
4. A confirmed applied state is accepted without a retry. A replay is allowed only after the target is
   confirmed not applied.
5. Record the resolution with the `resolve` command, which appends one `maintenance_op` record carrying
   `op` `resolve` and the link key `resolved_operation` naming the original `operation_id`. The audit store
   is append-only and no code path rewrites a stored outcome: the resolution is a new record, not a change
   to the stored one.

The lookup is itself audited ([Maintenance socket](#maintenance-socket)).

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
- `previous_hash` is stored as the pointer the store resolves from the stream head in the same transaction,
  not as the value the event carried, so a row appended without a carried pointer is still verifiable from the
  chain. A carried value that disagrees with the head is replaced by the resolved pointer.
- Durability on the append connection is WAL, `synchronous=FULL`, `foreign_keys=ON`, and a bounded busy
  timeout; a committed event stays visible after the connection is reopened without a clean close.
- This store does not use the shared DB helper, which does not provide the durability, authorizer, and
  identity behavior the audit store requires.
- Retention, backup, restore, and integrity verification sit behind a separate authenticated maintenance
  connection and are outside this contract. That connection's authorizer grants `DELETE` on `audit_events`,
  writes on the retention tables, and reads on the audit tables plus `store_meta`, and refuses every DDL action;
  the runtime authorizer keeps its denials. The two connections are never shared
  ([Maintenance socket](#maintenance-socket)).
- The runtime connection is one of the instances that ship the documented cross-thread exception
  (see [db_04, Threading boundary](db_04_api_and_operations-module-boundaries-and-helper.md)): it is opened
  `check_same_thread=False` and used sequentially under one per-instance operation lock held for the whole
  append transaction, so the append path can reach it from `agent.tool_audit`'s dedicated append worker and
  two appends never interleave statements. Within the Writer process the append path still runs on one worker
  thread; that is the shipped posture, while serialization under the lock is the enforcement mechanism.
- The import-layer contract keeps the package a leaf: it is importable by `agent` and `mcp_servers` and
  imports nothing from them, from `rag`, or from `db`. `tests/audit_store/test_package_contract.py` reads the
  contract from `.importlinter` rather than restating it.

## Retention and verification

Retention is the only path that removes audit rows, and it runs on the maintenance connection rather than on a
runtime connection, so the guarantee above is not widened by it. `scripts/audit_store/retention.py` owns the run.

- Each run removes a contiguous prefix per stream. The start of that prefix is the stream's retention anchor:
  the last row the run deleted. The anchor is per stream rather than one store-wide counter because it is the
  proof of what was removed, and every retained row after it has to be contiguous. Rows before the anchor are
  gone by design and are not expected to be provable.
- The run stops at the first protected row, so a protected row in the middle of a stream freezes the prefix
  ahead of it. A row is protected when a legal hold covers its stream, when it is an intent record with no
  completion in the same stream, or when its `write_outcome` is `outcome_unknown`.
- `retention_days` bounds the window a run reads and `batch_rows` bounds how many rows a run removes. The
  bound is counted across the whole run, so a run restricted to one stream cannot widen it.
- The deletes, the anchor, and the counters in `audit_retention_state` share one transaction, so a failure
  leaves either the deletes and the anchor together or neither. The completion event for a batch is appended
  after the transaction commits through the normal append path, so the append path stays the only write owner.
- A legal hold is recorded as a hold row and read as coverage from the same table. The `legal_hold` flag column
  is not written: the hold rows are the source of truth, so the flag would be a copy that can go stale.

Verification is read-only and never a repair, the same rule as the refusal-not-upgrade policy in
`rules/persisted-schema-change.md`. `scripts/audit_store/integrity.py` owns the walk: it starts at the stream's
anchor, requires the first retained row to be the sequence after the anchor and its `previous_hash` to be the
stored anchor hash, checks each sequence step and each recomputed hash, and compares the last retained row with
`audit_stream_heads`. A stream with no anchor starts at sequence one with an empty previous hash. A gap in a
covered stream is named as a protected gap, because retention could not have produced it. Findings are data, so
one run reports every stream. Startup runs the bounded variant over the configured window before the process
serves, and a finding there stops the process with the integrity exit code.

### Maintenance socket

- The Writer serves a second Unix domain socket, and the request kinds on it are the maintenance vocabulary
  only. A maintenance kind on the runtime socket and a runtime kind on the maintenance socket are each refused,
  so the two vocabularies never share a connection.
- Callers on that socket are authenticated against its own allow-list, which is separate from the runtime one:
  a caller permitted on the runtime path is not therefore permitted on the maintenance path.
- The two connections are distinct, so the maintenance connection never shares the runtime connection's
  authorizer or its transaction: the runtime connection is used sequentially under its per-instance operation
  lock and the maintenance connection sequentially on its own worker, so the two paths cannot interleave
  statements.
- The maintenance socket reads and replies with its own configured frame limit (`maintenance_frame_bytes`), so
  the largest reply a bounded query can produce is deliverable on that socket. The runtime socket keeps
  `max_frame_bytes` in both directions.
- The operator commands are the client surface for this socket. The path is the runtime path with the shared
  suffix recorded in `scripts/audit_store/writer_server.py`, so a Writer started with a different maintenance
  path is not reachable from the command.
- A command whose job had not started when the Writer's `request_timeout_seconds` ran out is refused with
  `store_refused`. A job that had started keeps running and is answered with `append_unknown`. The operator
  command waits longer than the Writer, and prints `outcome unknown` (exit code 2) for that code and for a
  lost or unreadable reply. Check the result before repeating the command: query the audit trail for the
  run's record, run `verify`, or look in the backup or export directory. A missing record does not prove
  that the command did not run.
- A job that raises after it may have taken effect is also answered `append_unknown`: a purge after a
  committed batch, an export after it created its file, and a backup after it published its generation. A job
  that raises before any effect is answered `store_refused`.
- The read and copy kinds on that socket are `query`, `export` and `backup`. `query` and `export` require
  `period_start` and `period_end`, `export` also names its format from the closed set, `backup` takes no
  argument because its generation identifier is the job id the Writer assigns, and every argument is a named
  typed field, so no argument value can be read as SQL text.
- `resolve` requires `operation_id`, the operation it links to. Its record keeps `operation_id` and
  `idempotency_key_hash` empty, so retention does not read it as a completion: an intent record stays
  protected after a resolution, and each request appends its own record.
- The bounds a read runs under are configuration, not request fields: `query_max_period_days` bounds the
  period and `query_row_cap` bounds the rows, so a request argument cannot widen either. A reply that filled
  the cap says so through `truncated` rather than presenting itself as the whole period.
- A query reply carries the contract identification fields plus `outcome` and `write_outcome`:
  `details_json` and the hash-chain fields are not read, which is what keeps the largest bounded reply
  inside the configured maintenance frame limit. The filter columns sit outside that projection, so a
  caller can filter on a column the reply does not return.
- Export answers through `manifest` rather than `rows`: the export projection is the query projection plus
  `details_json`, which the reply contract's `rows` cannot carry, so the file is the evidence for the rows and
  the reply reports the same facts the audit record carries.
- The maintenance connection is granted read on `store_meta` as well as on the audit tables, because the
  identity row is what a backup generation and a restore candidate are compared against. The grant is read
  only, and it reaches `store_meta` through the identity read set rather than through the audit-table set the
  other grants use.
- Each completed read or copy run appends one `maintenance_op` record through the normal append path, so a
  query, an export, and a backup are auditable in the same stream as the writes. A refused request appends
  nothing, because the run never started.

## Verification references

The contract, DDL, identity handling, and the append path are covered by tests under
`tests/audit_store/`: closed vocabularies tested per value, the normalization map, validation refusal, DDL
creation, identity refusal and drift, duplicate and stream-sequence refusal, the insert and stream-head
transaction, the runtime authorizer, and the import-layer contract read from `.importlinter`. The behavior
above is owned by `scripts/audit_store/retention.py`, `scripts/audit_store/integrity.py`,
`scripts/audit_store/maintenance_protocol.py`, `scripts/audit_store/maintenance_store.py`,
`scripts/audit_store/writer_config.py`, `scripts/audit_store/maintenance_cli.py`, and the read and copy path:
`scripts/audit_store/maintenance_query.py`, `scripts/audit_store/maintenance_export.py`,
`scripts/audit_store/maintenance_backup.py`, and `scripts/audit_store/maintenance_restore.py`. Each is covered
under the same directory: the contiguous prefix rule and the batch bound, each protected-row condition, the anchor
and counters written in one transaction, each finding reason, the bounded startup window, the argument allow-list
per kind, the maintenance grants, the retention configuration values and their refusals, the operator commands
and their exit codes, and the socket-path rule. The real-process run, including the two cross-socket refusals,
the query reply shape, the export file inside its root with the asserted permissions, the backup generation and
its manifest, the reply read at the configured maintenance limit, and the `maintenance_op` record each run leaves
in the store, is under `tests/integration/` and is kept out of the default suite by the `integration` marker.

A non-`healthy` classification that refuses without changing the file is covered by
`tests/audit_store/test_identity.py`; the test that the archived copy is retained is still open, and the
invariant-matrix row for that evidence is added when the test exists.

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
- retention anchor
- legal hold
- maintenance socket
- operator runbook
- capacity policy
