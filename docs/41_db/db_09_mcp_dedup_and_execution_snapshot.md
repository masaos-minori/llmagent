---
title: "DB Architecture and Schema - MCP Dedup Store and Execution Snapshot Tables"
area: shared
tags:
  - shared
  - db
  - schema
  - mcp-dedup
  - tool-call-state
  - execution-snapshots
  - replay
  - retention
  - ai-reference
related:
  - db_01_architecture_and_schema-overview-and-config.md
  - db_02_architecture_and_schema-schema-reference.md
  - db_03_architecture_and_schema-migration-and-scaling.md
  - db_08_active_databases.md
  - adr_02_05_008_db-sqlite-store-separation.md
  - mcp_03_03_transport-and-health.md
  - agent_04_03_state-and-persistence-platform-databases.md
  - db_10_audit_store.md
---

# MCP Dedup Store and Execution Snapshot Tables

Two durable stores describe one logical tool call, under two owners:

- `mcp_dedup.sqlite` — the dedup store owned by the shared MCP dispatcher.
- `tool_call_state` in `workflow.sqlite` — the agent-side record of the same call.

This document owns their current contract: bootstrap, store identity, configuration,
acquisition, replay, reconciliation, result storage, retention, and the column contract.
Transport-facing semantics: [mcp_03_03](../22_mcp/mcp_03_03_transport-and-health.md).
Agent-facing semantics: [agent_04_03](../23_agent/agent_04_03_state-and-persistence-platform-databases.md).
The SQLite-store inventory and its per-store attributes are maintained by
[db_08](db_08_active_databases.md), which this document reaches by link.

## Purpose and ownership

- `mcp_dedup.sqlite` is one of the SQLite stores of ADR-008: a store outside the four platform
  databases in the scope [db_08](db_08_active_databases.md) defines.
  [ADR-008](../10_adr/adr_02_05_008_db-sqlite-store-separation.md) separates stores by
  owner: this file is owned by the shared MCP dispatcher layer
  (`scripts/shared/mcp_dedup.py`, `DedupStore`) and is never opened by the agent, the RAG
  pipeline, or the MDQ index. The dispatcher never writes into `mdq.sqlite` or `rag.sqlite`.
- Ownership of the durable rows: `workflow.sqlite` `tool_call_state` is the system of record,
  written by the agent executor path through the `StateStore` facade
  (`scripts/agent/workflow/tool_call_state_ops.py`). The dispatcher's `mcp_dedup.sqlite` is a
  disposable cache behind the dispatcher boundary. As [db_08](db_08_active_databases.md)
  classifies it, that role is qualified on the operational status axis: the store carries
  operational state (owner leases) and reconciliation evidence (`call_attempt_history`), and
  that evidence is archive-only because the store is never rebuilt from a source.
- The agent's view of the same call lives in `workflow.sqlite`, so one call can be matched
  across the two stores: the `idempotency_key` column holds the same logical call id the
  transport carries.
- `tool_call_state` is execution state, not audit evidence: its rows decide replay and
  reconciliation for a live call, while what happened to the call is recorded as an audit event
  under the event contract that [db_10](db_10_audit_store.md) owns. The two are correlated by the
  logical call id plus `args_hash`; `call` is `operation_id` in the contract
  (`scripts/audit_store/events.py`). The cross-layer reading procedure that joins them is owned by
  [mcp_06_06](../22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md).
- Contract details are owned by the `scripts/shared/mcp_dedup*.py` module family;
  `shared.mcp_dedup` is the public facade. The family splits by responsibility: lifecycle and
  identity (`mcp_dedup.py`), config loading (`mcp_dedup_config.py`), canonical DDL and state
  vocabularies (`mcp_dedup_schema.py`), row and result records (`mcp_dedup_rows.py`), the
  call-ledger state machine (`mcp_dedup_ledger.py`), and the read-only metrics payload
  (`mcp_dedup_metrics.py`).

## The `mcp_dedup.sqlite` store

File location: each MCP server process owns its store reference in the `[dedup]` table of its
own `config/{server}_mcp_server.toml` (ten tables, one shared store). At bootstrap the server
validates its table with `load_dedup_section()` (`scripts/shared/mcp_dedup_config.py`) and
injects the typed `DedupStoreConfig` into the dispatcher; there is no shared dedup config file
and no config discovery. A missing table raises `ConfigMissingError` and a bad value raises
`ConfigParseError`, both aborting startup before any socket is created. `dedup.db_path` is
pinned to `dedup_db_dir()/mcp_dedup.sqlite`, where `dedup_db_dir()` is `LLMAGENT_DB_DIR` or the
default `/opt/llm/db` — the same fallback-literal shape the other platform databases use. The
contract pins the filename too: the installation marker is directory-scoped.

Concurrency discipline: WAL journal mode (set only after a successful classification, so refused
opens stay strictly read-only), `PRAGMA busy_timeout` (default 5000 ms), `synchronous = NORMAL`,
one held connection guarded by a `threading.Lock`, and every write runs under `BEGIN IMMEDIATE`.
Cross-process writers rely on the busy timeout; a `sqlite3.Error` rolls back and is re-raised.
The store opens only through an injected `DedupStoreConfig`; the lifecycle module performs no
config discovery and keeps no cache.

### Store identity

The store creates its canonical tables and indexes on open (`scripts/shared/mcp_dedup_schema.py`)
and stamps its identity as a three-part handshake:

- a `store_meta` identity row (random `store_uuid` plus generation),
- `PRAGMA user_version`, as [db_08](db_08_active_databases.md) records it,
- an external installation marker file (`.mcp_dedup_installed`) next to the database.

Automatic migration is not supported: a schema change lands as a new canonical DDL and an
existing file matching the previous shape is archived and recreated (see Recovery below). The
fingerprint written at first initialization is compared on every reopen.

Every open classifies the file before any write:

| Start state | Meaning |
|---|---|
| `first_initialization` | genuinely new; writes the identity stamp |
| `healthy` | stamp, identity row, marker, and canonical fingerprint all agree |
| `lost` | a known generation's file is gone |
| `replaced` | the marker names a different store |
| `legacy_or_unverified` | pre-change shape, no identity row, or a missing marker |
| `schema_mismatch` | fingerprint or `user_version` drift |
| `identity_mismatch` | the injected config's validated fingerprint drifts from the installed store's identity |

Refusals raise `DedupStoreError` with the shared archive-and-recreate guidance; nothing is
migrated, stamped, or repaired automatically. For `identity_mismatch` the recovery is to correct
the server's `[dedup]` values (never the store file). Proven by
`tests/shared/test_mcp_dedup_identity.py`
(`test_creation_writes_identity_stamp_and_marker_atomically`,
`test_reopen_of_healthy_store_classifies_healthy`, `test_db_only_deletion_classifies_lost`,
`test_replaced_foreign_store_uuid_classifies_replaced`,
`test_legacy_db_without_identity_classifies_legacy_or_unverified`,
`test_drifted_ledger_shape_raises_typed_store_error`).

### Configuration

Keys in the `[dedup]` table of each `config/{server}_mcp_server.toml`: `db_path` (pinned to the
dedup database directory contract above), `retention_days` (14, accepted range 1..365),
`pending_timeout_minutes` (10, accepted range 1..1440), `lease_seconds` (30, accepted range
1..3600), `max_attempts` (3, accepted range 1..10), and the optional `legal_hold_states` list.
Zero, negative, boolean, and non-integer values are rejected, and an unknown key is rejected.
Optional capacity keys (`max_dedup_rows`, `max_dedup_growth_per_hour`, `max_dedup_wal_mb`) are
validation ranges only: their values are operator-supplied and an absent key stays unset, so no
default is invented for them, and they are not part of the config fingerprint — store identity is
unchanged by them.

Every shipped `[dedup]` table sets `pending_timeout_minutes` explicitly to the default; the key
is validated and part of the config fingerprint, and no server-side code reads it. The table is
read once per process at bootstrap and injected as an immutable `DedupStoreConfig`. The
stale-pending timeout that drives workflow-side classification is Agent-side only:
`pending_timeout_minutes` (10) in `config/agent.toml` via `AgentConfig.pending_timeout_minutes`
(see the `tool_call_state` section). The agent-side key accepts the same range, 1..1440, is validated
by the Agent's production config validator, and is a separate knob from the dedup key above.

### Acquisition and owner lease

The key is the caller-supplied logical call id, carried end to end (`X-Idempotency-Key` at the
transport; generated by `scripts/agent/tool_preparation.py::_new_logical_call_id`,
read through `scripts/agent/tool_call_identity.py::_logical_call_id`, passed as
`context.call_id`). Nothing is derived from the arguments. A call without a key is never cached
and always executes; a side-effecting call without a key is refused with
`idempotency_key_required`.

Exactly one caller owns a logical call at a time. `try_acquire_execution` gives the acquiring
caller an `owner_id` and a lease (`lease_expires_epoch = now + lease_seconds`); the owner can
heartbeat with `renew_lease`. Acquisition is the single decision point when the durable store is
available: the in-process overlay is neither read nor written, and serves the degraded
(storeless) path only.

Acquisition statuses, and the tags the dispatcher reports for them:

| Status | Condition | Tag |
|---|---|---|
| `acquired` | first attempt, or a permitted recovery attempt | `dedup_state=""` (owner-scoped), or `replayed` after reconciliation |
| `replay_completed` | terminal completed row with matching snapshot and intact payload | `duplicate_hit` |
| `in_progress` | live lease held by another owner | `in_progress` |
| `contract_mismatch` | stored `tool_name`/`args_hash` disagree with the incoming call | `idempotency_key_reused` |
| `reconciliation_required` | expired `pending` lease — classification only, never a new owner | `reconciliation_required`, or `interrupted` for a row already in that state |
| `outcome_unknown` | attempt cap reached | `outcome_unknown` |
| `replay_unavailable` | terminal row that cannot be safely replayed | `replay_unavailable` |

Read-time classification (`classify_interrupted`, `scripts/shared/mcp_dedup_rows.py`) reports an
old `pending` row as `interrupted` without mutating it: a lookup never advances any epoch, so a
lookup alone never re-authorizes execution. A finalization that loses ownership (a 0-row
owner-conditional UPDATE) raises `DedupLeaseConflict` and is reported as `dedup_state=lease_conflict`;
the dispatcher logs it and never re-dispatches the call. Proven by
`tests/shared/test_mcp_dedup.py` (`test_expired_lease_classifies_interrupted_without_mutation`,
`test_live_lease_stays_pending`, `test_terminal_rows_are_not_reclassified`) and
`tests/mcp_servers/test_mcp_dispatch_concurrency.py`
(`test_lost_lease_surfaces_without_redispatch`).

### Terminal states and replay

The state machine is `pending -> completed`, `pending -> failed`,
`pending -> pending -> interrupted` through the audited reconciliation transition, plus an
owner's explicit `mark_interrupted`. Terminal rows are immutable evidence and repeats append to
`call_attempt_history`. There is no force-reset path.

Branch labels below are the shipped `dedup_state` values on `DispatchResult` and the `error_type`
taxonomy in `scripts/mcp_servers/dispatch.py`. Write outcome is `execution_mode`: `no_op` when the
handler did not run, `applied` when it ran, `preview` for a preview call. `side_effect_applied` is
true only for an applied success on a side-effecting tool, and both fields are written by the
dispatcher, not derived from the branch.

Replay and re-execution are two different decisions. A row in the first table can only be served
from storage; a row in the second table can only re-run the handler.

Stored result replay (the handler does not run):

| Stored state | Declared `retry_policy` | Additional condition | Decision | `dedup_state` | Error code | Write outcome |
|---|---|---|---|---|---|---|
| `completed` | any | snapshot matches and the stored payload is intact | serve the stored result, no side effect | `duplicate_hit` | none | `no_op` |
| `completed` | any | snapshot mismatch, or the stored payload is the truncated sentinel | refused; no force-reset path | `replay_unavailable` | `dedup_unreplayable` | `no_op` |
| `failed` | any | — | refused; terminal rows are immutable | `replay_unavailable` | `dedup_unreplayable` | `no_op` |
| `pending` | any | live lease held by another owner | refused before dispatch | `in_progress` | `dedup_in_progress` | `no_op` |
| any | any | stored `tool_name`/`args_hash` disagree with the incoming call | rejected before dispatch | — | `idempotency_key_reused` | `no_op` |
| `outcome_unknown` | outside the replayable set | attempt cap reached | refused; stored-result replay is prohibited | `outcome_unknown` | `dedup_unreplayable` | `no_op` |

New handler execution (the handler runs, under the acquiring caller's lease):

| Stored state | Declared `retry_policy` | Additional condition | Decision | `dedup_state` | Error code | Write outcome |
|---|---|---|---|---|---|---|
| no row | any | — | acquire attempt 1; handler runs | `""` (owner-scoped) | none | `applied` |
| `pending` | `same_logical_call_only` or `reconcile_then_retry` | lease expired and attempts remain | audited `reconcile_execution`, then one reacquisition (`attempt_number + 1`); handler runs | `replayed` | none | `applied` |
| `pending` | outside the replayable set (`never`, `safe_read_retry`, or an undeclared tool) | lease expired | refused before dispatch; reconciliation is a classification, not a re-authorization | `reconciliation_required` | `dedup_unreplayable` | `no_op` |
| `interrupted` | `same_logical_call_only` or `reconcile_then_retry` | attempts remain | reacquire with `attempt_number + 1`; handler runs | `replayed` | none | `applied` |
| `interrupted` | outside the replayable set | attempts remain | refused; the refusal is the guarantee and the operator decides the next step | `interrupted` | `dedup_unreplayable` | `no_op` |
| `outcome_unknown` | `same_logical_call_only` or `reconcile_then_retry` | attempt cap reached | audited degraded dispatch (overlay-only marker), no ownership acquired | `store_error` | none | `applied` |

Store-side rows, when the durable store is unavailable or the open is refused by classification:

| Start state | Declared `retry_policy` | Decision | `dedup_state` | Error code | Write outcome |
|---|---|---|---|---|---|
| refused open or unavailable | `same_logical_call_only` or `reconcile_then_retry` | dispatch continues with the audited degraded marker; the in-process overlay is the only record | `store_error` | none | `applied` |
| refused open or unavailable | outside the replayable set | fail closed, call refused | `store_error` | `dedup_store_error` | `no_op` |
| `lost`, `replaced`, `legacy_or_unverified`, `schema_mismatch` | any | open refused as `DedupStoreError`; the operator resolves by archive-and-recreate | `store_error` | `dedup_store_error` | `no_op` |

The replayable set is the declared `retry_policy` field in each tool's `TOOL_LIST` metadata
(`scripts/shared/tool_metadata.py`, `RetryPolicy`, `retry_policy_is_retryable`):
`same_logical_call_only` and `reconcile_then_retry` map to the replayable class, and everything
else — including a tool with no policy entry — maps to non-replayable, fail closed. The
distinction between the two replayable values is a policy statement, not a separate code branch:
`same_logical_call_only` restricts replay to the same logical call, while
`reconcile_then_retry` requires the audited reconciliation step before the additional attempt.
`safe_read_retry` values live in the transport layer and are not dedup replay targets.
A tool declares a replayable `retry_policy` only when re-running the same call has no additional effect or is rejected by the tool itself; an edit whose replacement can match again, such as an anchor-preserving insertion, does not qualify.
`RETRYABLE_TOOLS` in `scripts/shared/tool_constants.py` remains reference data only,
drift-checked against the declarations in `tests/shared/test_tool_constants.py`; there is no
config-file `[retry_class]` mirror, and the declared policy is the sole authority.

Only real, successful, non-dry-run results are recorded. A dry-run outcome clears the key, so no
replayable state is left behind, and a preview call never acquires: no lease, no heartbeat, no
finalization, no overlay write.

### Reconciliation

`reconcile_execution()` (`scripts/shared/mcp_dedup_ledger.py`) proves ledger state only. It moves
an expired `pending` row to `interrupted` and appends the decision to `call_attempt_history`, and
it refuses a live lease, a non-pending row, and a row whose attempts are exhausted. Nothing else
changes: the stored snapshot is never rewritten, and reacquisition is gated by `max_attempts`.

A ledger transition is not proof about the outside world. It does not show whether an external
operation — a Git write, a file deletion, an API call — was applied before the lease expired. The
declared `reconciliation_policy` (`not_required`, `local_state`, `external_state`) records what
kind of state a tool's effect touches; it is metadata read by the approval path, not by the dedup
decision, so a tool declared `external_state` is not reconciled by this function. Reconciling
external state is a separate operator action, and the audited transition alone never authorizes
re-execution of a side-effecting tool.
The audit-side evidence that a write landed when the Audit Writer was unavailable, and the per-call
operator step, are defined in [db_10](db_10_audit_store.md#writer-outage-evidence).

Post-cap dispatch for a declared-retryable tool is the code's audited degraded path, and safety
evidence for it does not exist in the repository: no approval record establishes that degraded
dispatch is safe for any tool class. The behavior is stated as what the code does; treat it as a
policy gap, not as an approved guarantee.

### Result storage and redaction

Result metadata columns on `dedup_call_state`: `result_sha256`, `result_size_bytes`,
`result_class`, `result_code`, `external_ref`. All five are nullable and written only at terminal
finalization. `result_class` is one of:

- `complete` — the serialized result stored in full, replayed exactly,
- `secure_reference` — an external reference is recorded,
- `redacted_preview` — the truncated sentinel,
- `replay_unavailable` — a failed row, where `result_code` is the code reported for the failure.

`result_code` names the vocabulary value for the terminal state: the write outcome on a completed
row, and the code on a failed row. A completed row for which no outcome was classified keeps
`NULL`, so the value is read together with the row state. Both vocabularies are defined once in
[mcp_02_03](../22_mcp/mcp_02_03_audit-logging-and-errors.md#common-error-formats). The ledger
stores the value the caller reports without checking membership, so the closed-set refusal applies
to the audit record, not to this column.

`result_sha256` and `result_size_bytes` describe the full serialized result whatever the class.
These columns record facts only: they do not change the replay decision, and a row whose stored
payload is a truncated sentinel is still refused. How the classes reach a caller is described in
[mcp_02_01](../22_mcp/mcp_02_01_endpoints-and-transport.md).

A stored result larger than `RESULT_MAX_CHARS` (8000 serialized characters) is replaced by the
truncated sentinel `{"truncated": true, "sha256": <full-payload hash>, "preview": <first preview characters>}`.
Redaction runs before preview creation: bearer values, secret-like query parameters, and absolute
filesystem paths are masked, then the redacted text is sliced to `RESULT_PREVIEW_CHARS` (1000),
so the stored preview is not the first characters of the raw result. Only previews are redacted; a
`complete` result replays exactly. Redaction-before-slicing is code behavior from
`scripts/shared/mcp_dedup_rows.py`; no test covers that ordering, so it is recorded here as an
uncovered behavior rather than a proven one. Truncation itself is proven by
`tests/shared/test_mcp_dedup.py` (`test_result_truncation`), and a truncated stored payload is
never served as a replay result (`test_truncated_completed_is_replay_unavailable`).

### Retention and legal holds

`purge_expired(retention_days)` (`scripts/shared/mcp_dedup_ledger.py`) deletes terminal rows older
than the retention window, and separately deletes `call_attempt_history` entries recorded before
the same cutoff. It deletes rows only and never rewrites a row's state. The dispatcher purges at
most once per process on first use (`_purge_once` in `scripts/mcp_servers/dispatch.py`).

The legal hold protects matching parent state rows only. `legal_hold_states` is an optional
`[dedup]` entry listing stored state names excluded from the parent-row sweep; a held row is
reported as held rather than as retained at large (`held_past_retention`). Configuration-based
only: no schema change and no fingerprint change.

Attempt history has no legal-hold clause: entries past the cutoff are deleted regardless of the
parent row's state, including the history of a held parent row. Preserving attempt history under
legal hold would need a separate approved design change. Keeping the history rule
state-independent is the current specification; preserving it per state is not implemented.

Retention eligibility per stored state:

| State or table | Retention applies | Rule | Legal hold |
|---|---|---|---|
| `completed` | Yes | terminal row past the `retention_days` cutoff on `updated_epoch` | excluded when the state is listed in `legal_hold_states` |
| `failed` | Yes | same terminal rule | same |
| `interrupted` | Yes | same terminal rule | same |
| `pending` | No | never swept; its lifecycle is reconciliation | not applicable: no held row can exist in this state |
| `call_attempt_history` | Yes | deleted by `recorded_epoch` past the same cutoff, independently of the parent state | no hold clause |

Proven by `tests/shared/test_mcp_dedup.py` (`test_expired_terminal_rows_and_history_purged`,
`test_expired_terminal_states_all_purged`, `test_pending_rows_never_purged`,
`test_overdue_pending_never_purged`, `test_reconciled_row_becomes_sweepable`,
`test_held_terminal_row_not_purged`, `test_no_hold_purge_behaviour_unchanged`).

The per-state eligibility matrix covers stored states; `reconciliation_required`,
`outcome_unknown`, and `replay_unavailable` have no stored status, so they describe a row in
`pending` or `interrupted` rather than being swept states themselves, and behavior is asserted only
for what is observable.

### Capacity metrics

`collect_dedup_metrics()` (`scripts/shared/mcp_dedup_metrics.py`) is the read-only payload
contract published through the health `details` block: one read pass, no write, no migration, no
new service. A per-metric block appears only when its `[dedup]` threshold key is configured, and a
read that cannot acquire the store lock inside the view's deadline reports null values and never
raises, so `/health` still answers.

| Field | Meaning |
|---|---|
| `schema_version` | metrics payload contract version |
| `db_path`, `generated_epoch` | store path and read time |
| `row_states` | per-status row counts |
| `pending_overdue` | `pending` rows with `lease_expires_epoch` past the read time |
| `growth_rows_per_hour` | rows created within the last hour |
| `wal_size_bytes` | size of the store's `-wal` file |
| `lock_wait_ms` | elapsed milliseconds to acquire the store lock and run the reads |
| `legal_hold_states` | the configured held states |
| `held_past_retention` | held-state rows past the retention cutoff |
| `rows`, `growth`, `wal` | per-threshold blocks `value`, `threshold`, `status` (`ok`, `warning`, `fail`) |

A computed status never changes store or dispatcher behavior, and threshold values are
operator-supplied. The operator criteria for these fields are in
[agent_10_05](../23_agent/agent_10_05_operations-and-observability-monitoring.md); the payload
shape for the wired servers is in [mcp_02_02](../22_mcp/mcp_02_02_startup-modes-and-health.md);
the key inventory is in [mcp_06_01](../22_mcp/mcp_06_01_configuration-file-inventory.md).

## `workflow.sqlite.tool_call_state`

`tool_call_state` lives in `workflow.sqlite`, defined in the canonical create-path DDL
`scripts/db/schema_sql.py` (`build_workflow_schema_sql`) and created at database creation; the
fingerprint gate compares the database shape against that canonical DDL.

- Columns: `idempotency_key` (TEXT PK), `task_id` (TEXT NOT NULL), `tool` (TEXT NOT NULL),
  `state` (TEXT NOT NULL, CHECK `pending|dispatch_starting|dispatched|response_received|completed|failed|interrupted|outcome_unknown|reconciliation_required`,
  the vocabulary `TOOL_CALL_STATES` in `scripts/agent/workflow/models.py`), `retry_class`
  (TEXT NOT NULL), `args_hash` (TEXT NOT NULL, populated by the recording write path; it is the
  value replay-directive reconstruction matches a reissued call against at turn entry),
  `created_at` / `updated_at` (REAL NOT NULL).
- Index: `idx_tool_call_state_task_state` on `tool_call_state(task_id, state)`.

Operational notes:

- A dispatched call writes one row (a preview call writes none) that moves `pending` →
  `dispatch_starting` → `dispatched` → `response_received` → `completed` or `failed`.
  `response_received` is entered only when a response arrived. A request that was sent and ended in
  an error stays at its dispatch-stage state, and a call aborted by a `BaseException` stays at the
  last state it reached.
- Timestamps are REAL epoch seconds (wall-clock), unlike the ISO-8601 TEXT columns of the older
  workflow tables; consumers must not assume a single timestamp format across workflow tables
  (see db_02 section 7b).
- Stale-pending classification: `classify_stale_pending` covers the rows of every task that shares
  the current task's non-empty `session_id`, plus the current task's own rows. A row is stale when it
  is older than the Agent-side `AgentConfig.pending_timeout_minutes`, or at once when another,
  already ended task left it. A stale `pending` or `dispatch_starting` row becomes `interrupted`; a
  stale `dispatched` or `response_received` row becomes `outcome_unknown`, which is never replayed,
  unless the call-state resolver establishes another state. Each transition is a WHERE-guarded
  UPDATE, idempotent on re-run. An offered row still `interrupted` after a completed
  turn moves to `reconciliation_required`. The rows it transitions are surfaced to the next LLM
  turn as a control message (see
  [agent_04_03](../23_agent/agent_04_03_state-and-persistence-platform-databases.md)). This
  workflow-side classification is separate from the store-side read-time classification described
  above, and it is the agent-side timeout that `config/agent.toml` supplies.
- A `tool_call_state` row and a dedup-store row for one call describe the same in-flight fact
  from two owners: the workflow consumes the stale row, while the attempt history keeps
  the human- and LLM-facing account of the decision.

## Execution snapshot

Snapshot state is carried in the `execution_snapshot` component map (`scripts/shared/execution_snapshot.py`):
six component keys — `deployed_rev`, `git_sha`, `config_hash`, `schema_versions`, `dedup`, and
`mdq_schema`. The `dedup` component is read from the dedup store identity through a read-only
`read_store_identity()` lookup and renders as `gen=<generation>;schema=<schema-fingerprint>`, or
`absent` when the store is unconfigured, unopenable, or identity-less. Building a snapshot never
creates or mutates the store.

The `mdq_schema` component is the shape identity of the canonical mdq DDL text: SHA-256 over the
normalized text owned by `scripts/shared/mdq_schema.py`. It is computed from that text rather than
read from a live database header, which is what distinguishes it from `schema_versions` and makes
the component present for every configured build. The identity covers table and trigger
definitions, so formatting does not move the component while an added column or a changed trigger
body does. `mismatching_components` names `mdq_schema` when the identity changes; a snapshot
recorded before the component existed lacks the key, so the comparison names it for the missing-key
case rather than for an identity change. Proven by
`tests/mcp_servers/mdq/test_mdq_schema_identity.py` and `tests/shared/test_execution_snapshot.py`.

## Recovery

Recovery of this store is recreating it. `mcp_dedup.sqlite` is a disposable cache in the scope
[db_08](db_08_active_databases.md) classifies it: its operational state (owner leases) and
reconciliation evidence (`call_attempt_history`) are archive-only, so it is never rebuilt from a
source, and a fresh empty store only means the next call of each key runs for real.

A schema change lands as a new canonical DDL in `scripts/shared/mcp_dedup_schema.py`, and an
existing file matching the previous shape is refused and archived. Identity refusals (`lost`,
`replaced`, `legacy_or_unverified`, `schema_mismatch`, `identity_mismatch`) follow the same
operator resolution: `resolve_store` (`scripts/shared/mcp_dedup.py`) archives the file as
`<path>.corrupt-<ts>`, rolls the generation, and refreshes the marker. A healthy store refuses
resolution. For `identity_mismatch` the resolution is not a store action: correct the server's
`[dedup]` values. Proven by `tests/shared/test_mcp_dedup_identity.py`
(`test_resolution_rolls_generation_and_logs_decision`,
`test_resolution_archives_the_old_file`, `test_resolution_refused_for_healthy_store`).

## Verification references

Claims in this document are read from `scripts/`, `config/`, and the tests named beside them. Where
a claim has no test, it is stated as code behavior and marked as uncovered:

- Replay decision branches: `tests/mcp_servers/test_mcp_dispatch.py` covers the attempt-cap
  refusal and the degraded dispatch for a declared-retryable tool
  (`test_attempt_cap_outcome_unknown_matrix`) and the store-failure split between the replayable
  and non-replayable classes
  (`test_store_error_retryable_proceeds_non_retryable_fails_closed`);
  `tests/mcp_servers/test_mcp_dispatch_concurrency.py` covers exactly-once handler execution under
  concurrent callers (`test_100_concurrent_callers_execute_handler_exactly_once`) and lease
  conflicts (`test_lost_lease_surfaces_without_redispatch`).
- Ledger state machine and immutability: `tests/shared/test_mcp_dedup.py`
  (`test_terminal_rows_are_immutable`, `test_non_owner_finalization_raises`,
  `test_reconcile_then_reacquire_advances_attempt`, `test_max_attempts_gate_reaches_outcome_unknown`,
  `test_attempt_history_records_each_decision`).
- Retention and hold scope: `tests/shared/test_mcp_dedup.py`, listed in the retention section.
- Store identity and recovery: `tests/shared/test_mcp_dedup_identity.py`.
- Config contract: `tests/shared/test_mcp_dedup.py` config rows (`test_unknown_dedup_key_rejected`,
  the out-of-range tests), and `tests/shared/test_tool_constants.py` for the reference-data drift.
- Uncovered behavior: the redaction-before-preview ordering in
  `scripts/shared/mcp_dedup_rows.py` has no test; the safety of degraded dispatch for any tool
  class has no approval record, and no test asserts that a tool declared `external_state` was
  reconciled outside the ledger.

## Keywords

- shared
- db
- mcp_dedup
- tool_call_state
- execution_snapshots
- replay
- retention
