## Goal
- Add the Audit Writer's maintenance path: a second owner-only socket, a separate maintenance connection, bounded prefix retention with per-stream anchors and legal holds, hash-chain verification (full and bounded at startup), and operator commands, so `audit.sqlite` stays bounded and tampering or loss is detectable without any raw SQL.

## Priority
Medium

## Scope
- **In-Scope**: The canonical DDL and event vocabulary changes the retention design needs, the maintenance protocol, connection, retention and integrity modules, the second socket in the Writer server and entry point, the configuration keys, the operator commands, and their tests and documents.
- **Out-of-Scope**: Capacity monitoring and health mapping, backup, restore, query and export (the sibling Issues for capacity and for backup and query); the runtime socket's request set; the audit event contract beyond the `retention_purged` type; the legacy cutover; deploying; scheduling retention automatically (an operator runs the command).
- **Dependencies**: Blocks the backup, restore and query work (id `auditops003`), which serves its requests on this maintenance socket, and the legacy cutover (id `auditsql006`). Shares files with the capacity and health work (id `auditops002`): `scripts/audit_store/writer_server.py`, `scripts/audit_store/writer_config.py`, `config/audit_writer.toml`, `tests/audit_store/test_writer_server.py` and `tests/audit_store/test_writer_config.py`; this Plan lands first and the other re-reads those files. The Writer itself is done and in the repository.

## Background
- Re-verification at HEAD `b6761166f` (adversarial, against the Issue's claims):
  - `Confirmed`: the Writer exists (`scripts/audit_store/writer_server.py`, `writer_main.py`, `socket_writer.py`) and its runtime socket serves `hello`, `status` and `append` only; `scripts/audit_store/store.py` opens an insert-only runtime connection and its docstring says the retention connection is out of scope.
  - `Confirmed`: the canonical DDL already has `audit_events`, `audit_stream_heads`, `audit_retention_state`, `audit_legal_holds` and `store_meta`; no purge, verify or hold code exists.
  - `Corrected (design finding)`: `audit_retention_state` holds one global `earliest_available_seq`, but events are chained per stream (`UNIQUE (stream_id, event_seq)`, `audit_stream_heads` per stream), so a single number cannot anchor a purged prefix. The Issue's own question (a new column for the anchor) is answered yes, and the anchor is a per-stream table.
  - `Corrected (design finding)`: the Issue's intent protection cannot rely on a `phase` key. The Agent's intent record has none (it is `tool_exec` with `outcome` `allowed`), while the MCP delete and GitHub writers add one; the common discriminator is `outcome` `allowed` on a `tool_exec` or `mcp_tool_exec` row, and `tool_approval` rows also carry `allowed` and are not intents.
  - `Corrected (design finding)`: deleting rows that merely match "older than the cutoff and not protected" would leave interior gaps that verification cannot tell from tampering. Deletion is therefore restricted to a contiguous prefix of each stream, stopping at the first protected row.
  - `Corrected`: appending a `retention_purged` event needs a contract vocabulary member: `EVENT_TYPES` has twelve members and none for retention.
  - `Confirmed`: no audit store is deployed anywhere, so the canonical shape can change now with a version bump and no migration (the repository has no migration runner and a shape deviation is refused, never upgraded).
  - `Confirmed`: `registry/manifests/db_schema_versions.yaml` is generated from `scripts/audit_store/ddl.py`, so it is regenerated, not edited; `tests/audit_store/test_ddl.py` and `tests/audit_store/test_identity.py` pin version 1.
- Owner decisions of 2026-12-07: `retention_days` 365 and `batch_rows` 1000.
- Re-verification 2026-12-07 at HEAD `9b1245a9c40d62ed2de2660eeca8e93c36d0f57f` (adversarial, `plan-to-implementation-procedure` Step 3a). Every cited file is unchanged since the evidence revision except `rules/skill-runtime.md`, which gained a `Report language` subsection; no claim here depends on that section, so all the claims below hold. `check_plan_citations.py` reports no drifted citation. Findings that required a correction:
  - `Corrected`: `scripts/audit_store/writer_main.py` and `tests/audit_store/test_writer_main.py` are listed as `Create` in `Affected areas`, but both exist in the repository and were present at the evidence revision. They are Modify targets with one commit in the last 30 days each (`tools/fill_affected_areas.py` reports Modify for both); the row's work is to add code to an existing module, not to create it.
  - `Corrected`: the Step 8b overlap assumption is superseded. `tools/check_plan_target_overlaps.py` now reports `config/audit_writer.toml` targeted by this Plan and by `plans/20261207-112511_auditops002_audit-capacity-health.md` at once. The designs do not contradict: this Plan adds `retention_days`, `batch_rows`, `startup_verify_events` and `maintenance_allowed_uids`; the capacity Plan adds threshold and sampling-interval keys, and both land in the same `_KEYS` allow-list with no key-name collision. The capacity Plan lands after this one, as its Dependency section states.
  - `Corrected`: `docs/41_db/db_10_audit_store.md` does not describe only the runtime path. Its `Append-only guarantees` section already reserves the maintenance boundary in the abstract ("Retention, backup, restore, and integrity verification sit behind separate authenticated maintenance connections ... must not share the runtime connection", line 208); the row's work is to record the concrete mechanism (the anchor, verification, the second socket), not to introduce the concept. Its `Lifecycle` section statement holds.
  - `Confirmed`: no purge, verify, hold or release code exists in `scripts/audit_store/`; the maintenance modules named in this Plan are absent. `EVENT_TYPES` has 12 members and no retention member; `validate_event` is at line 257 and its unknown-type check at line 262. `AUDIT_USER_VERSION` is 1 (line 22) and no `audit_retention_anchors` table exists. `REQUEST_KINDS` is the three-kind set at `scripts/audit_store/ipc_protocol.py:34`, pinned by `tests/audit_store/test_ipc_protocol.py:142`. `WriterConfig` has five keys (line 30) and the file is 4170 B; `config/audit_writer.toml` holds those five keys. No `audit.sqlite` exists on this host, so nothing is deployed.
  - `Corrected`: `tests/audit_store/test_writer_config.py` is a primary row (row 20), so it cannot be a companion, yet rows 15 and 16 both named it in `Related Tests`, which `tools/check_workitem_traceability.py` reports as `companion-multi-row`. Both cells now read `N/A` with the reason, and the procedure documents for rows 15 and 16 carry no `### Companion test files` section; the assertions for the shipped values are the procedure document of row 20. The frozen table's row order is unchanged.

## Problem
- `audit.sqlite` grows without bound, no process can purge it safely, and missing or modified events cannot be detected, although it is the system of record.

## Reason for Change
- Bounded retention and integrity verification are prerequisites for production use, and a separate maintenance socket lets deletion exist without giving the runtime socket a delete request.

## Implementation Intent
- Keep retention and verification inside the Writer domain: a second socket, a separate maintenance connection, one store worker thread that owns both connections so purges and appends are serialized.
- Retention deletes a contiguous prefix per stream and records a per-stream anchor (last deleted sequence and `record_hash`) in the same transaction; verification starts from the anchor, so a purge never looks like tampering and an interior deletion always does.
- Legal holds and incomplete operations stop a stream's purge at the first protected row. Holds are created and released through maintenance commands, never by SQL.
- Fail closed: a bounded verification before serving refuses to serve on a broken tail; the store is never recreated.

## Requirements
- `REQ-001`: The maintenance connection MUST be separate from the runtime connection, MUST allow `DELETE` only on `audit_events` and the retention tables, and MUST leave the runtime authorizer unchanged (insert-only).
- `REQ-002`: A second Unix socket, owner-only with its own allow-list, MUST accept only maintenance requests; the runtime socket MUST refuse every maintenance kind and the maintenance socket MUST refuse `append`; both sockets are served through the one store worker thread.
- `REQ-003`: Retention MUST delete in bounded batches (at most `batch_rows`) a contiguous prefix of each stream whose rows are older than the cutoff, stopping at the first row that is covered by a legal hold, is an intent without a completion, or is a terminal `outcome_unknown`; each batch MUST update the per-stream anchor and the counts in the same transaction and append a `retention_purged` event.
- `REQ-004`: Verification MUST walk each stream from its retention anchor, recomputing every `record_hash`, and report sequence gaps, hash mismatches and a stream head that disagrees with the last row; a bounded recent-events check MUST run before the Writer serves and a failure MUST refuse to serve with a typed state.
- `REQ-005`: The canonical DDL MUST gain the per-stream anchor table and the revised retention state, `AUDIT_USER_VERSION` MUST be 2, and the generated schema manifest MUST agree; no migration step is added because no store is deployed.
- `REQ-006`: `retention_purged` MUST be a member of `EVENT_TYPES` with its own detail keys; every other contract field, `OUTCOMES`, `ERROR_CODES` and `MAX_EVENT_BYTES` MUST be unchanged.
- `REQ-007`: The Writer configuration MUST carry `retention_days` (365), `batch_rows` (1000), the startup verification depth and the maintenance allow-list, with unknown keys still refused.
- `REQ-008`: Operator commands `purge`, `verify`, `hold` and `release` MUST reach the Writer only through the maintenance socket with fixed typed arguments and no raw SQL.
- `REQ-009`: The documents MUST describe the maintenance behavior in current-behavior wording; the layer contract MUST hold; the Plan MUST NOT deploy.

## Implementation Target Files
**Freeze status**: Frozen (2026-12-07, `issue-to-plan` Step 8; all rows `Verified`).
Amended 2026-12-07 (fallout): added tools/check_db_separation.py — Row 1 adds a new audit table to the canonical DDL; the tool inventory must name it or the DB-separation gate and its live-repository test fail

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/audit_store/ddl.py` | Modify the canonical DDL: replace `audit_retention_state` (drop the single `earliest_available_seq`, add deleted, blocked and failed totals), add `audit_retention_anchors`, and bump `AUDIT_USER_VERSION` to 2 | Chains are per stream, so one global `earliest_available_seq` cannot record a purge anchor; no store is deployed yet, so the shape can change now without a migration | REQ-005; AC-5 | `audit_retention_state` has one `earliest_available_seq` column and no anchor, while `UNIQUE (stream_id, event_seq)` and `audit_stream_heads` are per stream; `AUDIT_USER_VERSION = 1`; no store file exists on any host (checked in Step 3) | `tests/audit_store/test_ddl.py` | Verified |
| `scripts/audit_store/events.py` | Add `retention_purged` to `EVENT_TYPES` and an entry for it in `DETAILS_ALLOW_LIST` (deleted, blocked, failed counts, batches) | A purge appends an event and `validate_event` refuses a type outside the closed set | REQ-006; AC-6 | `EVENT_TYPES` holds twelve members and none for retention; `validate_event` refuses an unknown type (line 262) (checked in Step 3) | `tests/audit_store/test_events.py` | Verified |
| `registry/manifests/db_schema_versions.yaml` | Regenerate with `uv run python tools/generate_reference_table.py` so the audit schema entry carries the new content hash and version 2; never edit by hand | The manifest is generated from `scripts/audit_store/ddl.py` and `generate_reference_table.py --check` fails on drift | REQ-005; AC-5 | the `audit` entry has `version: 1`, a `content_hash` and `source: scripts/audit_store/ddl.py`; the file is marked `generated_by: tools/generate_reference_table.py` (checked in Step 3) | `tools/generate_reference_table.py` (run with `--check`) | Verified |
| `tests/audit_store/test_ddl.py` | Update the pinned user version and the retention table expectations | The test pins `AUDIT_USER_VERSION == 1` and the old retention table | REQ-005; AC-5 | line 90 asserts `AUDIT_USER_VERSION == 1` and line 96 reads it back (checked in Step 3) | itself | Verified |
| `tests/audit_store/test_events.py` | Cover `retention_purged` in the event type and details checks | The vocabulary gains a member | REQ-006; AC-6 | `test_event_types_accept_every_enumerated_value` iterates `EVENT_TYPES` (checked in Step 3) | itself | Verified |
| `tests/audit_store/test_identity.py` | Update the pinned user version of 1 and the drift case that sets version 2 | After the bump, 2 is the valid version and 1 is drift | REQ-005; AC-5 | lines 32 and 36 pin version 1 and line 75 uses 2 as the drift value (checked in Step 3) | itself | Verified |
| `scripts/audit_store/maintenance_protocol.py` | Create the maintenance request kinds (`purge`, `verify`, `hold`, `release`) and their reply fields, reusing the frame codec of the runtime protocol; add the hold and release count reply fields `created` and `released` (amendment 2026-12-07) | The runtime protocol must keep its three-kind closed set (a test pins it), so maintenance kinds live in their own module | REQ-002, REQ-008; AC-2 | `REQUEST_KINDS` is pinned to `hello`, `append`, `status` by `tests/audit_store/test_ipc_protocol.py::test_request_kinds_are_append_only` (checked in Step 3) | `tests/audit_store/test_maintenance_protocol.py` | Verified |
| `scripts/audit_store/maintenance_store.py` | Create the maintenance connection to the store with an authorizer that allows `DELETE` on `audit_events` and `INSERT`, `UPDATE` and `DELETE` on the retention tables only | Deletion must exist on a separate connection so the runtime authorizer stays insert-only | REQ-001; AC-1 | the runtime `_authorizer` in `scripts/audit_store/store.py` denies `DELETE` and `UPDATE` on `audit_events`, and its docstring states the maintenance connection is out of its scope (checked in Step 3) | `tests/audit_store/test_maintenance_store.py` | Verified |
| `scripts/audit_store/retention.py` | Create the retention purge: bounded batches of a contiguous prefix per stream, hold and incomplete-operation protection, anchor update and counts in the same transaction, and the `retention_purged` event; execute legal holds: create one hold row and release one by identifier, and restrict a run to the stream the request names (amendment 2026-12-07) | Purge logic is new; it is the only code that deletes audit rows | REQ-003, REQ-008; AC-3, AC-4 | an intent record is a `tool_exec` or `mcp_tool_exec` row with `outcome` `allowed` and its completion carries `ok` or `error` (owner convention of 2026-12-05; the Agent intent record has no `phase` key, `scripts/agent/tool_result_audit.py` `record_tool_intent`), joined within one stream by `idempotency_key_hash` or, when that is empty, by `operation_id`; `write_outcome` carries `outcome_unknown` (checked in Step 3) | `tests/audit_store/test_retention.py` | Verified |
| `scripts/audit_store/integrity.py` | Create hash-chain verification: full walk from the retention anchor, sequence gaps, hash mismatches, stream-head consistency, and the bounded recent-events variant for startup | Missing or modified events must be detectable | REQ-004; AC-4 | `compute_record_hash` and `recompute_from_stored_row` in `scripts/audit_store/store.py` recompute a stored row's hash from its stored values (checked in Step 3) | `tests/audit_store/test_integrity.py` | Verified |
| `tests/audit_store/test_maintenance_protocol.py` | Create tests for the maintenance request kinds and replies | Verifies REQ-002 and REQ-008 | REQ-002; AC-2 | `tests/audit_store/test_ipc_protocol.py` is the model (checked in Step 3) | itself | Verified |
| `tests/audit_store/test_maintenance_store.py` | Create tests for the maintenance authorizer allow-list and the unchanged runtime authorizer | Verifies REQ-001 | REQ-001; AC-1 | `tests/audit_store/test_store.py` already asserts the runtime denials (checked in Step 3) | itself | Verified |
| `tests/audit_store/test_retention.py` | Create tests for bounded batches, prefix-only deletion, holds, incomplete intents, anchors and counts, and the purge event | Verifies REQ-003 | REQ-003; AC-3 | the store test helpers build valid events in `tests/audit_store/test_store.py` (checked in Step 3) | itself | Verified |
| `tests/audit_store/test_integrity.py` | Create tests for gaps, mismatches, anchored verification and the bounded variant | Verifies REQ-004 | REQ-004; AC-4 | `recompute_from_stored_row` is the verification primitive (checked in Step 3) | itself | Verified |
| `scripts/audit_store/writer_config.py` | Add `retention_days`, `batch_rows`, `startup_verify_events` and `maintenance_allowed_uids` to `WriterConfig` and the loader | Approved values for retention and the maintenance allow-list live in the Writer configuration | REQ-007; AC-7 | `WriterConfig` and `_KEYS` hold five keys and unknown keys are refused; the file is 4170 B (checked in Step 3) | N/A: the test is its own row (row 20), so no row owns it as a companion | Verified |
| `config/audit_writer.toml` | Add the new keys with the approved values (`retention_days` 365, `batch_rows` 1000) and the startup verification depth | Owner decision of 2026-12-07 | REQ-007; AC-7 | the file has five keys and a header comment block; `tools/check_config_comment_length.py` allows blocks of at most 5 comment lines (checked in Step 3) | N/A: the test is its own row (row 20), so no row owns it as a companion | Verified |
| `scripts/audit_store/writer_server.py` | Add the second listener on the maintenance socket with its own allow-list, route maintenance jobs through the same store worker thread, open the maintenance connection in that worker, and run the bounded verification before serving | One worker owns both connections so purge and appends never run concurrently and the connection thread rule holds | REQ-001, REQ-002, REQ-004; AC-1, AC-2, AC-4 | `AuditWriterServer._run_worker` creates the only store connection and `_dispatch` serves `hello`, `status`, `append`; the file is 10246 B, so the added code needs a split if it nears the 32768 B gate (checked in Step 3) | `tests/audit_store/test_writer_server.py` | Verified |
| `scripts/audit_store/writer_main.py` | Create the maintenance socket directory entry and stale-socket handling for the second socket, a `--maintenance-socket` option, and the exit code for a failed startup verification | The entry point owns socket lifecycle and refusal reporting | REQ-002, REQ-004; AC-2, AC-4 | `prepare_socket_dir`, `remove_stale_socket` and `main` handle one socket; exit codes 0 to 3 are documented in the module docstring (checked in Step 3) | `tests/audit_store/test_writer_main.py` | Verified |
| `scripts/audit_store/maintenance_cli.py` | Create the operator commands (`purge`, `verify`, `hold`, `release`) that connect to the maintenance socket; no raw SQL | Operators need a controlled way to run maintenance | REQ-008; AC-8 | no maintenance client exists; the runtime client `scripts/audit_store/socket_writer.py` is the pattern for a blocking socket client (checked in Step 3) | `tests/audit_store/test_maintenance_cli.py` | Verified |
| `tests/audit_store/test_writer_config.py` | Cover the new keys, defaults and refusals | The loader gains keys | REQ-007; AC-7 | the module covers the five existing keys (checked in Step 3) | itself | Verified |
| `tests/audit_store/test_writer_server.py` | Cover the maintenance socket separation (runtime refuses maintenance kinds, maintenance refuses append) and startup verification refusal | Verifies REQ-002 and REQ-004 | REQ-002, REQ-004; AC-2, AC-4 | the module drives the server over a real socket with an injected peer reader (checked in Step 3) | itself | Verified |
| `tests/audit_store/test_writer_main.py` | Cover the second socket lifecycle and the new exit code | Keeps the diff-coverage gate for the entry point | REQ-002, REQ-004; AC-2 | the module calls the entry-point functions in process (checked in Step 3) | itself | Verified |
| `tests/audit_store/test_maintenance_cli.py` | Create tests for the four operator commands against a stand-in maintenance server | Verifies REQ-008 | REQ-008; AC-8 | `tests/audit_store/test_socket_writer.py` uses a threaded stand-in server (checked in Step 3) | itself | Verified |
| `tests/integration/test_audit_maintenance_roundtrip.py` | Create the real-process test: append, purge, verify across the purge boundary, tamper with a row and detect it, restart with startup verification | End-to-end evidence for the maintenance path | REQ-003, REQ-004, REQ-002; AC-3, AC-4, AC-2 | `tests/integration/test_audit_writer_roundtrip.py` starts a real Writer subprocess (checked in Step 3) | itself | Verified |
| `docs/41_db/db_10_audit_store.md` | Describe retention, the anchor, verification and the maintenance socket, and the new canonical shape | The store architecture owner | REQ-009; AC-9 | the Lifecycle and Append-only sections describe only the runtime path (checked in Step 3) | `tools/check_docs_consistency.py` (run with `--domain db`) | Verified |
| `docs/41_db/db_08_active_databases.md` | Update the audit store Lifecycle and Permissions lines for retention and the maintenance socket | The inventory owner | REQ-009; AC-9 | the audit entry says nothing about deletion or a second socket (checked in Step 3) | `tools/check_docs_consistency.py` (run with `--domain db`) | Verified |
| `tools/check_db_separation.py` | Add audit_retention_anchors to the audit table ownership inventory | Row 1 adds a new audit table to the canonical DDL; the tool inventory must name it or the DB-separation gate and its live-repository test fail | REQ-005 / AC-5 | TABLE_OWNERSHIP audit set (tools/check_db_separation.py:108-116) lists five audit tables and does not include the new table; tests/tools/test_check_db_separation.py::test_live_repository_has_no_violations runs run_checks against the live DDL | `tests/tools/test_check_db_separation.py` | Verified |

Rules (see `rules/workflow-lifecycle.md` Implementation Target Files Validation (Plan
Freeze) for the full validation procedure):
- One row per file. A directory, glob pattern (`*`, `**`), component/module name, file
  group, or a vague phrase (e.g. "related files", "as necessary", "etc.") MUST NOT
  appear as a row — list each file individually by its exact repository-relative path.
- Record a test, configuration, schema, migration, deployment, or documentation file as
  its own row when it requires modification — do not fold it into the row for the
  source file it accompanies.
- `Validation Status` is `Verified` or `Needs confirmation` per row; every row must be
  `Verified` before this section may be marked `Frozen`.
- Write every `File Path` cell, every `tests/...py` path in `Related Tests`, and every path in
  `Implementation steps` in backticks: `tools/close_procedures_batch.py` and the companion check read
  only backticked paths. `uv run python tools/backtick_plan_related_tests.py plans/{filename}.md`
  normalizes a Plan, and `tools/check_workitem_structure.py` reports a plain path
  (`plain-path-citation`).
- Order rows by implementation sequence: row N is the Nth implementation unit, and
  `plan-to-implementation-procedure` derives each procedure's `seq` from this 1-indexed
  position, so the rows of a `Frozen` table MUST NOT be reordered. Canonical
  implementation order lives in this table.

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified. Same
one-file-per-row discipline as `Implementation Target Files` above — no directories,
glob patterns, components, file groups, or vague phrases.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/audit_store/store.py` | Runtime connection, authorizer and hash functions the new modules reuse and MUST NOT change | REQ-001, REQ-004 |
| `scripts/audit_store/identity.py` | Refusal states and the install marker the startup verification reports through | REQ-004 |
| `scripts/audit_store/ipc_protocol.py` | Frame codec the maintenance protocol reuses; its pinned three-kind set MUST NOT change | REQ-002 |
| `scripts/audit_store/socket_writer.py` | Pattern for the blocking client of the operator commands | REQ-008 |
| `rules/persisted-schema-change.md` | Checklist for the DDL change; outcome recorded in Design | REQ-005 |
| `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md` | Fixes the single write owner and the runtime socket; the maintenance socket is outside it (Unknown UNK-01) | REQ-002 |

## Acceptance Criteria
- AC-1 (REQ-001): The maintenance connection deletes from `audit_events` and the retention tables and from no other table, the runtime connection still refuses `DELETE` and `UPDATE`.
- AC-2 (REQ-002): A maintenance request on the runtime socket and an `append` on the maintenance socket are each refused with `bad_request`; a peer outside the maintenance allow-list is refused.
- AC-3 (REQ-003): A purge never exceeds `batch_rows`, deletes only a contiguous prefix, keeps held and incomplete-operation rows and everything after them, records the anchor and counts, and appends `retention_purged`.
- AC-4 (REQ-004): Before a purge `verify` reports a deleted-in-the-middle or modified row with its stream and sequence; after a purge `verify` passes from the anchor; a corrupted tail makes the Writer refuse to serve.
- AC-5 (REQ-005): `ddl.py` defines the anchor table and `AUDIT_USER_VERSION` 2, `uv run python tools/generate_reference_table.py --check` reports no drift, and an old-shape file is refused as `schema_mismatch`.
- AC-6 (REQ-006): `validate_event` accepts `retention_purged` with its detail keys and still refuses unknown types; `git diff` shows no other vocabulary change.
- AC-7 (REQ-007): The shipped file loads with the approved values and an unknown or invalid key is refused.
- AC-8 (REQ-008): Each command works against a real Writer and none accepts SQL.
- AC-9 (REQ-009): `lint-imports`, the docs checkers, the full suite, `diff-cover` at 90% and `uv run python tools/run_validation_gates.py` pass.

## Tests
- REQ-001: `tests/audit_store/test_maintenance_store.py`. REQ-002: `tests/audit_store/test_maintenance_protocol.py`, `tests/audit_store/test_writer_server.py`, `tests/audit_store/test_writer_main.py`. REQ-003: `tests/audit_store/test_retention.py`. REQ-004: `tests/audit_store/test_integrity.py`, `tests/audit_store/test_writer_server.py`. REQ-005: `tests/audit_store/test_ddl.py`, `tests/audit_store/test_identity.py` and `generate_reference_table.py --check`. REQ-006: `tests/audit_store/test_events.py`. REQ-007: `tests/audit_store/test_writer_config.py`. REQ-008: `tests/audit_store/test_maintenance_cli.py`. REQ-003, REQ-004 end to end: `tests/integration/test_audit_maintenance_roundtrip.py`. REQ-009: documentation checkers, `lint-imports` and the gates.

## Documentation Impact
- Yes: `docs/41_db/db_10_audit_store.md` and `docs/41_db/db_08_active_databases.md` (REQ-009), each in its `docs/00_index.md` row; state intent, boundaries, failure behavior and operational notes, no implementation-reference duplication.

## Assumptions
- Hold scope grammar: a hold's `scope` is `all` or `stream:<stream_id>`; the Issue leaves the format open. Falsifiable by the owner naming another grammar before the procedure for the retention module is written.
- The maintenance allow-list defaults to the Writer's own uid, like the runtime allow-list, and the maintenance socket is a sibling of the runtime socket in the same owner-only run directory. Amendment 2026-12-07 (owner decision): the default name is the runtime path with the `.maintenance` suffix, not a fixed constant, because `--socket` can name any path and the entry point and the server must derive the same default from it; `--maintenance-socket` overrides the derived path.
- Startup verification checks the last 1000 events per stream plus head consistency (the Issue's recommended depth, configuration key `startup_verify_events`).
- Retention is run by an operator command only; scheduling is left out.
- An `allowed` intent row that carries neither an `idempotency_key_hash` nor an `operation_id` cannot be joined; it is treated as protected (never purged), the conservative reading. Falsifiable by finding such rows in a deployed store.
- The Plan changes the persisted shape and the event vocabulary on the strength of the Issue's own requirements (a purge event; an anchor); no store is deployed so no migration is written. `rules/persisted-schema-change.md` items on migration steps are historical context here (see Design).
- Overlap judgment (Step 8b): superseded by the re-verification in Background. `tools/check_plan_target_overlaps.py` now reports `config/audit_writer.toml` targeted by this Plan and by `plans/20261207-112511_auditops002_audit-capacity-health.md`, which is now a Frozen Plan and lands after this one. Its keys (thresholds and the sampling interval) do not collide with this Plan's four keys; both write into the same `_KEYS` allow-list. No other file is shared with another Frozen Plan.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether ADR-018 must be amended to record the maintenance socket (the ADR fixes a runtime socket and puts retention outside its scope) | An owner decision on whether the maintenance socket is a new decision | Document it in `docs/41_db/db_10_audit_store.md` now; a follow-up ADR amendment if the owner requires one | False |
| UNK-02 | Whether the owner wants retention scheduled automatically | No scheduling convention for the Writer exists | A follow-up Issue; this Plan delivers the command | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/audit_store/ddl.py` | Modify | High (canonical persisted shape; moves the fingerprint) | 1 | High (100% single author) | not applicable (rsynced) |
| `scripts/audit_store/events.py` | Modify | Medium (closed event vocabulary) | 2 | High (100% single author) | not applicable (rsynced) |
| `registry/manifests/db_schema_versions.yaml` | Modify | Low (generated) | 13 | High (100% single author) | not applicable (rsynced) |
| `tests/audit_store/test_ddl.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/audit_store/test_events.py` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/audit_store/test_identity.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `scripts/audit_store/maintenance_protocol.py` | Create | Low | N/A (new) | N/A (new) | not applicable (rsynced) |
| `scripts/audit_store/maintenance_store.py` | Create | High (the deleting connection) | N/A (new) | N/A (new) | not applicable (rsynced) |
| `scripts/audit_store/retention.py` | Create | High (the only code that deletes audit rows) | N/A (new) | N/A (new) | not applicable (rsynced) |
| `scripts/audit_store/integrity.py` | Create | Medium (evidence checks) | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tests/audit_store/test_maintenance_protocol.py` | Create | Low | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tests/audit_store/test_maintenance_store.py` | Create | Low | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tests/audit_store/test_retention.py` | Create | Low | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tests/audit_store/test_integrity.py` | Create | Low | N/A (new) | N/A (new) | not applicable (rsynced) |
| `scripts/audit_store/writer_config.py` | Modify | Medium (Writer settings) | 1 | High (100% single author) | not applicable (rsynced) |
| `config/audit_writer.toml` | Modify | Medium (read by the Writer at start) | 1 | High (100% single author) | existing cp line at deploy/deploy.sh:168; no change needed |
| `scripts/audit_store/writer_server.py` | Modify | High (the single write owner of the audit store; both sockets) | 1 | High (100% single author) | not applicable (rsynced) |
| `scripts/audit_store/writer_main.py` | Modify | Medium (process entry point) | 1 | High (100% single author) | not applicable (rsynced) |
| `scripts/audit_store/maintenance_cli.py` | Create | Low | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tests/audit_store/test_writer_config.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/audit_store/test_writer_server.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/audit_store/test_writer_main.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/audit_store/test_maintenance_cli.py` | Create | Low | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tests/integration/test_audit_maintenance_roundtrip.py` | Create | Low | N/A (new) | N/A (new) | not applicable (rsynced) |
| `docs/41_db/db_10_audit_store.md` | Modify | Low | 5 | High (100% single author) | not applicable (rsynced) |
| `docs/41_db/db_08_active_databases.md` | Modify | Low | 16 | High (100% single author) | not applicable (rsynced) |
| `tools/check_db_separation.py` | Modify | Not assessed (amendment 2026-12-07) | N/A | N/A | Not assessed (amendment 2026-12-07) |

## Design
Path B (new modules, a persisted shape change, a second runtime socket). Steps 3 and 5 analysis:
- Architecture: `.importlinter` lets `audit_store` import `shared` only; the new modules use the standard library, `orjson` and other `audit_store` modules. `scripts/audit_store/writer_server.py` is 10246 B and gains a second listener and a job dispatch, so the maintenance dispatch lives in the new modules and the server only routes to them, keeping it under the 32768 B gate.
- Design decisions (narrow `python-design` use):
  - One worker, two connections: the existing store worker thread also opens the maintenance connection and runs maintenance jobs taken from the same bounded queue as appends. Purge, verify and appends are therefore serialized, the thread-bound connection rule holds, and the runtime socket cannot starve a purge because maintenance jobs share the queue order.
  - Maintenance authorizer: allows `SELECT`, `DELETE` on `audit_events`, `INSERT` and `UPDATE` and `DELETE` on `audit_retention_state`, `audit_retention_anchors` and `audit_legal_holds`, `INSERT` on `audit_events` for the purge event and on `audit_stream_heads` with its update, and denies DDL and every other table; the runtime authorizer is not edited.
  - Purge algorithm: per stream, in `BEGIN IMMEDIATE` batches of at most `batch_rows` rows in total, take the oldest contiguous rows after the stream's anchor whose `occurred_at` is before the cutoff; stop at the first row that is covered by a hold (`all` or `stream:<id>`), is an intent (a `tool_exec` or `mcp_tool_exec` row with `outcome` `allowed`) with no later row in the same stream that shares its `idempotency_key_hash` (or, when that is empty, its `operation_id`) and carries another outcome, or has `write_outcome` `outcome_unknown`; delete them, then write the new anchor (last deleted `event_seq` and `record_hash`) and add to the totals in the same transaction. The `retention_purged` event is appended by the same worker through the normal append path after the batch commits, so its own chain stays valid.
  - Anchor and verification: the anchor row is `(stream_id, anchor_seq, anchor_record_hash)`. Verification takes the first retained row of a stream and requires its `event_seq` to be `anchor_seq + 1` and its `previous_hash` to equal `anchor_record_hash` (a stream with no anchor starts at sequence 1 with an empty previous hash), then walks forward recomputing each hash and checking each `previous_hash` and sequence step, and finally compares the last row with `audit_stream_heads`.
  - Startup check: the same walk limited to the last N rows per stream plus head consistency; a failure raises a typed integrity error, the entry point prints it and exits with the refusal code before the sockets exist.
  - Maintenance protocol: kinds `purge`, `verify`, `hold`, `release`; arguments are typed fields (stream, hold identifier, scope), replies carry counts and findings; there is no field that could carry SQL.
  - Persisted shape: `audit_retention_state` loses `earliest_available_seq` (misleading with per-stream chains) and gains deleted, blocked and failed totals; `audit_retention_anchors` is new; `AUDIT_USER_VERSION` becomes 2. Persisted schema check (`rules/persisted-schema-change.md`): item 1 (version storage) is the user version in `ddl.py` and the install marker, both unchanged in mechanism; item 2 (fingerprint) the shape change moves it and the generated manifest is regenerated, there is no migration step because the repository has none and no store is deployed; items 3 to 5 (rebuild, NOT NULL, write path) do not apply because no table is rebuilt and the new columns have defaults; a store with the old shape is refused as `schema_mismatch` by the existing identity check and resolved by the operator runbook.
- Consumer scan (text search): `audit_retention_state`, `earliest_available_seq` and `AUDIT_USER_VERSION` are read by `scripts/audit_store/ddl.py`, `scripts/audit_store/identity.py` (reads the constant, not the shape), `tests/audit_store/test_ddl.py` and `tests/audit_store/test_identity.py` (target rows); `tests/eventbus/` matches on `earliest_available_seq` belong to the Event Bus store (`not affected: a different store and function`). `EVENT_TYPES` is read by `scripts/audit_store/events.py` and `tests/audit_store/test_events.py`.
- Predictable fallout check: module size: see Architecture; skill size: `not affected: no skill, rule, prompt or template change`; pinned counts: `tests/audit_store/test_ddl.py`, `test_identity.py` and `test_events.py` (target rows); tool inventory: affected, corrected by the fallout amendment of 2026-12-07 (row 27, `tools/check_db_separation.py`); generated blocks: the schema manifest row of this Plan.
- Operational dependency inspection: no process holds the audit store because none is deployed; the maintenance socket is new and its single listener is checked with `ss -lx` in the verification phase; `pip-audit` not applicable.

Validation quality baseline (`workflow.md` Step 5), Path B scope `scripts/`: `radon cc` on the modified Python files reports no block above grade B in `ddl.py`, `writer_config.py`, `writer_main.py` or `writer_server.py`, and one pre-existing grade C block, `validate_event` (13) in `events.py`, which the new event type does not touch (it adds a set member, not a branch); `vulture scripts/ --min-confidence 80` reports only the pre-existing unused variables in `scripts/rag/ingestion/document_manager.py` and `scripts/shared/runtime_paths.py`; `bandit -r scripts/ -c pyproject.toml` severity totals Low 43, Medium 4, High 0 (no finding in `scripts/audit_store/`); the new modules MUST add none. diff-cover baseline: `N/A: no diff yet`; the Plan requires 90% on changed lines.

## Implementation steps
Each step cites rows of `Implementation Target Files` in 1-indexed row order.
1. **Phase 1: Persisted shape and vocabulary**
   - [x] Change `scripts/audit_store/ddl.py` and `scripts/audit_store/events.py`, regenerate `registry/manifests/db_schema_versions.yaml`, and update `tests/audit_store/test_ddl.py`, `tests/audit_store/test_events.py` and `tests/audit_store/test_identity.py` (REQ-005, REQ-006; rows 1, 2, 3, 4, 5, 6)
   - [x] Add audit_retention_anchors to the audit table ownership inventory (REQ-005; `tools/check_db_separation.py`) — amendment 2026-12-07
2. **Phase 2: Maintenance building blocks**
   - [x] Create `scripts/audit_store/maintenance_protocol.py`, `scripts/audit_store/maintenance_store.py`, `scripts/audit_store/retention.py` and `scripts/audit_store/integrity.py` with `tests/audit_store/test_maintenance_protocol.py`, `tests/audit_store/test_maintenance_store.py`, `tests/audit_store/test_retention.py` and `tests/audit_store/test_integrity.py` (REQ-001, REQ-002, REQ-003, REQ-004, REQ-008; rows 7, 8, 9, 10, 11, 12, 13, 14)
3. **Phase 3: Writer integration and operator commands**
   - [x] Add the configuration keys in `scripts/audit_store/writer_config.py` and `config/audit_writer.toml`, route the second socket in `scripts/audit_store/writer_server.py` and `scripts/audit_store/writer_main.py`, create `scripts/audit_store/maintenance_cli.py`, and update or create `tests/audit_store/test_writer_config.py`, `tests/audit_store/test_writer_server.py`, `tests/audit_store/test_writer_main.py`, `tests/audit_store/test_maintenance_cli.py` and `tests/integration/test_audit_maintenance_roundtrip.py` (REQ-002, REQ-004, REQ-007, REQ-008; rows 15, 16, 17, 18, 19, 20, 21, 22, 23, 24)
4. **Phase 4: Documentation**
   - [x] Update `docs/41_db/db_10_audit_store.md` and `docs/41_db/db_08_active_databases.md` (REQ-009; rows 25, 26)
5. **Phase 5: Verification and hand-off**
   - [x] Run the targeted tests, the single full parallel suite with the coverage gate, `uv run lint-imports`, `uv run bandit -r scripts/ -c pyproject.toml`, `uv run python tools/generate_reference_table.py --check`, the docs checkers for the `db` domain and `uv run python tools/run_validation_gates.py`; confirm the runtime socket's request set is unchanged (REQ-009; rows 1-26). Deploy hand-off: `scripts/` and `config/` change, so after the change is committed and pushed, deploying is the user's decision through `skills/deploy/SKILL.md`; a deployed store of the old shape would be refused, so none may exist.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/audit_store/ddl.py`, `scripts/audit_store/events.py` | Unit | `uv run pytest tests/audit_store/test_ddl.py tests/audit_store/test_events.py tests/audit_store/test_identity.py -q` | Passes with the new shape and vocabulary |
| New maintenance modules | Unit | `uv run pytest tests/audit_store -q` | Authorizer, retention, integrity and protocol cases pass |
| Writer server, entry point and CLI | Unit and integration | `uv run pytest tests/audit_store tests/integration/test_audit_maintenance_roundtrip.py tests/integration/test_audit_writer_roundtrip.py -q` | Both sockets behave as specified |
| All changed Python files | Static | `uv run ruff format`, `uv run ruff check`, `uv run mypy`, `uv run lint-imports`, `uv run bandit -r scripts/ -c pyproject.toml` | No new finding versus the Step 5 baseline |
| Whole repository | Full suite and coverage | `uv run pytest tests/ -n logical --cov=scripts --cov-report= -m "not integration and not production_paths_allowed and not repo_scan"`, `uv run coverage xml`, `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` | No new failure; diff-cover at least 90% |
| Documents and manifest | Documentation consistency | `uv run python tools/check_docs_consistency.py --domain db`, `uv run python tools/generate_reference_table.py --check`, `uv run python tools/run_validation_gates.py` | All pass |

## Risks
- **Risk**: A purge deletes evidence an investigation still needs (likelihood: low at 365 days) → **Mitigation**: legal holds stop a stream's purge, the anchor records what was removed, a `retention_purged` event records each run, and the operator runs it by command.
- **Risk**: A bug lets deletion leave an interior gap (likelihood: low) → **Mitigation**: the algorithm deletes only a contiguous prefix after the stored anchor and stops at the first protected row; the retention and verification tests cover mid-stream protected rows and tampering.
- **Risk**: The shape change surprises an existing store (likelihood: very low) → **Mitigation**: no store is deployed; an old-shape file is refused as `schema_mismatch`, never upgraded.
- **Risk**: The maintenance socket widens the attack surface (likelihood: low) → **Mitigation**: owner-only, its own allow-list, fixed typed commands with no SQL, the runtime socket refuses maintenance kinds, and both are tested.
- **Risk**: Startup verification slows or blocks Writer start (likelihood: low) → **Mitigation**: bounded to the last 1000 events per stream; the depth is configuration.
- **Risk**: A long purge delays appends because both use one worker (likelihood: medium during a purge) → **Mitigation**: batches are bounded by `batch_rows` and each batch is its own queue job, so appends interleave between batches.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. Default rows for a freshly generated Plan (replace
with the Plan's actual steps once Implementation steps are broken down):

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: Persisted shape and vocabulary in `scripts/audit_store/ddl.py`, `scripts/audit_store/events.py` and `registry/manifests/db_schema_versions.yaml` | Completed | — | 20261207-182051 |  |
| 2 | Phase 2: Maintenance building blocks in `scripts/audit_store/maintenance_protocol.py`, `scripts/audit_store/maintenance_store.py`, `scripts/audit_store/retention.py` and `scripts/audit_store/integrity.py` | Completed | — | 20261207-182051 |  |
| 3 | Phase 3: Writer integration and operator commands in `scripts/audit_store/writer_config.py`, `config/audit_writer.toml`, `scripts/audit_store/writer_server.py`, `scripts/audit_store/writer_main.py` and `scripts/audit_store/maintenance_cli.py` | Completed | — | 20261207-223242 |  |
| 4 | Phase 4: Documentation in `docs/41_db/db_10_audit_store.md` and `docs/41_db/db_08_active_databases.md` | Completed | — | 20261207-223242 |  |
| 5 | Phase 5: Verification and hand-off (deploy is the user's decision) | Completed | 20261208-161944 | 20261208-161944 | Targeted runs: 311 passed for tests/audit_store, 16 passed for the two audit roundtrip files. Single full parallel suite with the marker filter and --cov: 17901 passed, 4 skipped; `diff-cover --fail-under=90` reports 97% (writer_server.py 97.1%, the worker-loop guard line and the maintenance handler's peer-closed lines are uncovered defensive branches). `lint-imports` keeps 10 contracts, bandit `-ll` reports no finding, `generate_reference_table.py --check` reports no drift, the db-domain docs checkers pass, `check_test_taxonomy.py` reports no findings, `check_db_separation.py` exits 0, `run_validation_gates.py` passes. The runtime socket request set is unchanged: `scripts/audit_store/ipc_protocol.py` is not in the diff and its pinned `REQUEST_KINDS` test passes. Two observations reported, not changed: `tests/eventbus/test_eventbus_health.py` failed once in a parallel random-order run because the shared app state (`subscriber_count`) is not restored by the fixture, and one worker hung 41 minutes on `tests/eventbus/test_eventbus_dlq_index.py::test_dlq_index_plan_matches_production_sql` (same file passes alone; no default pytest timeout is configured). Deploy hand-off: nothing deployed; deploying is the user's decision through `skills/deploy/SKILL.md` and no store of the old shape may exist. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| Phase 1 (row 1) | `tools/check_db_separation.py` `TABLE_OWNERSHIP["audit"]` lists five audit tables; the new anchor table is not listed, so the gate reports `[table-ownership]` after row 1 lands. The Design section's Predictable fallout check records `tool inventory: not affected: no tools/*.py change`, which is wrong for this change. The file is not a target row of this Frozen Plan, so no procedure was generated for it. Countermeasure: add `tools/check_db_separation.py` and its test as target rows by reopening the Plan, or record the entry as an owner-approved exception in the tool's inventory before row 1 is implemented. Resolution: the owner decided on 2026-12-07 to move this Plan from `plans/done/` back to `plans/` and amend it as a fallout row (row 27), whose procedure ran before row 1. | Yes | 2026-12-07 |
| Phase 2 (rows 7, 9) | The write side of legal holds was assigned to no row. REQ-008 requires `hold` and `release`, and the purge reads `audit_legal_holds`, but no row creates or releases a hold: row 9 reads the scopes, row 8 grants `INSERT` and `DELETE` on the table, row 7 defines the kinds and arguments, row 19 sends the request. `REPLY_FIELDS` also had no field that could carry the result of those two kinds. `amend_plan.py` refuses a file that is already a target row, so this is recorded by editing rows 7 and 9 rather than by appending a row. Resolution: the owner decided on 2026-12-07 that `create_hold` and `release_hold` live in `scripts/audit_store/retention.py` (row 9), that `created` and `released` are added to `REPLY_FIELDS` (row 7), that `audit_retention_state.legal_hold` is not written by this path because the hold rows are the source of truth for coverage, that `run_purge` takes the optional stream restriction the `purge` argument implies (row 9), and that `writer_config.py` gains `effective_uids` so the maintenance allow-list is resolved by the same rule as the runtime one (row 15). | Yes | 2026-12-07 |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261207-151253_1_scripts_audit_store_ddl.py.md | 1 | Procedure | Completed | — | 2026-12-07 |
| implementations/20261207-151253_2_scripts_audit_store_events.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261207-151253_3_registry_manifests_db_schema_versions.yaml.md | 1 | Procedure | Completed | — | 2026-12-07 |
| implementations/20261207-151253_6_tests_audit_store_test_identity.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261207-151253_7_scripts_audit_store_maintenance_protocol.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261207-151253_8_scripts_audit_store_maintenance_store.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261207-151253_9_scripts_audit_store_retention.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261207-151253_10_scripts_audit_store_integrity.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261207-151253_15_scripts_audit_store_writer_config.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261207-151253_16_config_audit_writer.toml.md | 3 | Procedure | Completed | — | — |
| implementations/20261207-151253_17_scripts_audit_store_writer_server.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261207-151253_18_scripts_audit_store_writer_main.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261207-151253_19_scripts_audit_store_maintenance_cli.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261207-151253_20_tests_audit_store_test_writer_config.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261207-151253_24_tests_integration_test_audit_maintenance_roundtrip.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261207-151253_25_docs_41_db_db_10_audit_store.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261207-151253_26_docs_41_db_db_08_active_databases.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261207-151253_27_tools_check_db_separation.py.md | 1 | Procedure | Completed | — | 2026-12-07 |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261207-100130_auditops001_audit-retention-integrity.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261207-112218
- **Evidence revision**: 516fb4f1d0980d9a6a0feaf14861ec6c7b0fcfca
- **Related target files**: `scripts/audit_store/ddl.py`, `scripts/audit_store/events.py`, `registry/manifests/db_schema_versions.yaml`, `tests/audit_store/test_ddl.py`, `tests/audit_store/test_events.py`, `tests/audit_store/test_identity.py`, `scripts/audit_store/maintenance_protocol.py`, `scripts/audit_store/maintenance_store.py`, `scripts/audit_store/retention.py`, `scripts/audit_store/integrity.py`, `tests/audit_store/test_maintenance_protocol.py`, `tests/audit_store/test_maintenance_store.py`, `tests/audit_store/test_retention.py`, `tests/audit_store/test_integrity.py`, `scripts/audit_store/writer_config.py`, `config/audit_writer.toml`, `scripts/audit_store/writer_server.py`, `scripts/audit_store/writer_main.py`, `scripts/audit_store/maintenance_cli.py`, `tests/audit_store/test_writer_config.py`, `tests/audit_store/test_writer_server.py`, `tests/audit_store/test_writer_main.py`, `tests/audit_store/test_maintenance_cli.py`, `tests/integration/test_audit_maintenance_roundtrip.py`, `docs/41_db/db_10_audit_store.md`, `docs/41_db/db_08_active_databases.md`, `tools/check_db_separation.py`
  `Implementation Target Files` above, once `Frozen`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-005 | Unresolved Questions: new column for the anchor; per-stream chains in `ddl.py` (Step 3) | `scripts/audit_store/ddl.py` | 1 | AC-5 | `tests/audit_store/test_ddl.py` | Confirmed by repository evidence |
| REQ-006 | Required Changes: a `retention_purged` event; `EVENT_TYPES` has no such member (Step 3) | `scripts/audit_store/events.py` | 1 | AC-6 | `tests/audit_store/test_events.py` | Confirmed by repository evidence |
| REQ-005 | Unresolved Questions: new column for the anchor; per-stream chains in `ddl.py` (Step 3) | `registry/manifests/db_schema_versions.yaml` | 1 | AC-5 | `uv run python tools/generate_reference_table.py --check` | Confirmed by repository evidence |
| REQ-005 | Unresolved Questions: new column for the anchor; per-stream chains in `ddl.py` (Step 3) | `tests/audit_store/test_ddl.py` | 1 | AC-5 | `uv run pytest tests/audit_store/test_ddl.py -q` | Confirmed by repository evidence |
| REQ-006 | Required Changes: a `retention_purged` event; `EVENT_TYPES` has no such member (Step 3) | `tests/audit_store/test_events.py` | 1 | AC-6 | `uv run pytest tests/audit_store/test_events.py -q` | Confirmed by repository evidence |
| REQ-005 | Unresolved Questions: new column for the anchor; per-stream chains in `ddl.py` (Step 3) | `tests/audit_store/test_identity.py` | 1 | AC-5 | `uv run pytest tests/audit_store/test_identity.py -q` | Confirmed by repository evidence |
| REQ-002 | Required Changes: Maintenance socket; `ipc_protocol.py` pinned request set (Step 3) | `scripts/audit_store/maintenance_protocol.py` | 2 | AC-2 | `tests/audit_store/test_maintenance_protocol.py` | Explicit in issue |
| REQ-008 | Unresolved Questions: how the operator invokes purge and verify; legal holds need a way to be created (Step 3) | `scripts/audit_store/maintenance_protocol.py` | 2 | AC-2 | `tests/audit_store/test_maintenance_protocol.py` | Derived from confirmed evidence |
| REQ-001 | Required Changes: Maintenance connection; runtime authorizer in `store.py` (Step 3) | `scripts/audit_store/maintenance_store.py` | 2 | AC-1 | `tests/audit_store/test_maintenance_store.py` | Explicit in issue |
| REQ-003 | Required Changes: Retention; Implementation Intent purge batch; prefix finding (Step 2/3) | `scripts/audit_store/retention.py` | 2 | AC-3, AC-4 | `tests/audit_store/test_retention.py` | Derived from confirmed evidence |
| REQ-008 | Unresolved Questions: how the operator invokes purge and verify; legal holds need a way to be created (Step 3) | `scripts/audit_store/retention.py` | 2 | AC-3, AC-4 | `tests/audit_store/test_retention.py` | Derived from confirmed evidence |
| REQ-004 | Required Changes: Integrity; `compute_record_hash` primitives (Step 3) | `scripts/audit_store/integrity.py` | 2 | AC-4 | `tests/audit_store/test_integrity.py` | Explicit in issue |
| REQ-002 | Required Changes: Maintenance socket; `ipc_protocol.py` pinned request set (Step 3) | `tests/audit_store/test_maintenance_protocol.py` | 2 | AC-2 | `uv run pytest tests/audit_store/test_maintenance_protocol.py -q` | Explicit in issue |
| REQ-001 | Required Changes: Maintenance connection; runtime authorizer in `store.py` (Step 3) | `tests/audit_store/test_maintenance_store.py` | 2 | AC-1 | `uv run pytest tests/audit_store/test_maintenance_store.py -q` | Explicit in issue |
| REQ-003 | Required Changes: Retention; Implementation Intent purge batch; prefix finding (Step 2/3) | `tests/audit_store/test_retention.py` | 2 | AC-3 | `uv run pytest tests/audit_store/test_retention.py -q` | Derived from confirmed evidence |
| REQ-004 | Required Changes: Integrity; `compute_record_hash` primitives (Step 3) | `tests/audit_store/test_integrity.py` | 2 | AC-4 | `uv run pytest tests/audit_store/test_integrity.py -q` | Explicit in issue |
| REQ-007 | Required Changes: Configuration; owner decisions of 2026-12-07 | `scripts/audit_store/writer_config.py` | 3 | AC-7 | `tests/audit_store/test_writer_config.py` | Explicit in issue |
| REQ-007 | Required Changes: Configuration; owner decisions of 2026-12-07 | `config/audit_writer.toml` | 3 | AC-7 | `tests/audit_store/test_writer_config.py` | Explicit in issue |
| REQ-001 | Required Changes: Maintenance connection; runtime authorizer in `store.py` (Step 3) | `scripts/audit_store/writer_server.py` | 3 | AC-1, AC-2, AC-4 | `tests/audit_store/test_writer_server.py` | Explicit in issue |
| REQ-002 | Required Changes: Maintenance socket; `ipc_protocol.py` pinned request set (Step 3) | `scripts/audit_store/writer_server.py` | 3 | AC-1, AC-2, AC-4 | `tests/audit_store/test_writer_server.py` | Explicit in issue |
| REQ-004 | Required Changes: Integrity; `compute_record_hash` primitives (Step 3) | `scripts/audit_store/writer_server.py` | 3 | AC-1, AC-2, AC-4 | `tests/audit_store/test_writer_server.py` | Explicit in issue |
| REQ-002 | Required Changes: Maintenance socket; `ipc_protocol.py` pinned request set (Step 3) | `scripts/audit_store/writer_main.py` | 3 | AC-2, AC-4 | `tests/audit_store/test_writer_main.py` | Explicit in issue |
| REQ-004 | Required Changes: Integrity; `compute_record_hash` primitives (Step 3) | `scripts/audit_store/writer_main.py` | 3 | AC-2, AC-4 | `tests/audit_store/test_writer_main.py` | Explicit in issue |
| REQ-008 | Unresolved Questions: how the operator invokes purge and verify; legal holds need a way to be created (Step 3) | `scripts/audit_store/maintenance_cli.py` | 3 | AC-8 | `tests/audit_store/test_maintenance_cli.py` | Derived from confirmed evidence |
| REQ-007 | Required Changes: Configuration; owner decisions of 2026-12-07 | `tests/audit_store/test_writer_config.py` | 3 | AC-7 | `uv run pytest tests/audit_store/test_writer_config.py -q` | Explicit in issue |
| REQ-002 | Required Changes: Maintenance socket; `ipc_protocol.py` pinned request set (Step 3) | `tests/audit_store/test_writer_server.py` | 3 | AC-2, AC-4 | `uv run pytest tests/audit_store/test_writer_server.py -q` | Explicit in issue |
| REQ-004 | Required Changes: Integrity; `compute_record_hash` primitives (Step 3) | `tests/audit_store/test_writer_server.py` | 3 | AC-2, AC-4 | `uv run pytest tests/audit_store/test_writer_server.py -q` | Explicit in issue |
| REQ-002 | Required Changes: Maintenance socket; `ipc_protocol.py` pinned request set (Step 3) | `tests/audit_store/test_writer_main.py` | 3 | AC-2 | `uv run pytest tests/audit_store/test_writer_main.py -q` | Explicit in issue |
| REQ-004 | Required Changes: Integrity; `compute_record_hash` primitives (Step 3) | `tests/audit_store/test_writer_main.py` | 3 | AC-2 | `uv run pytest tests/audit_store/test_writer_main.py -q` | Explicit in issue |
| REQ-008 | Unresolved Questions: how the operator invokes purge and verify; legal holds need a way to be created (Step 3) | `tests/audit_store/test_maintenance_cli.py` | 3 | AC-8 | `uv run pytest tests/audit_store/test_maintenance_cli.py -q` | Derived from confirmed evidence |
| REQ-003 | Required Changes: Retention; Implementation Intent purge batch; prefix finding (Step 2/3) | `tests/integration/test_audit_maintenance_roundtrip.py` | 3 | AC-3, AC-4, AC-2 | `uv run pytest tests/integration/test_audit_maintenance_roundtrip.py -q` | Derived from confirmed evidence |
| REQ-004 | Required Changes: Integrity; `compute_record_hash` primitives (Step 3) | `tests/integration/test_audit_maintenance_roundtrip.py` | 3 | AC-3, AC-4, AC-2 | `uv run pytest tests/integration/test_audit_maintenance_roundtrip.py -q` | Explicit in issue |
| REQ-002 | Required Changes: Maintenance socket; `ipc_protocol.py` pinned request set (Step 3) | `tests/integration/test_audit_maintenance_roundtrip.py` | 3 | AC-3, AC-4, AC-2 | `uv run pytest tests/integration/test_audit_maintenance_roundtrip.py -q` | Explicit in issue |
| REQ-009 | Constraints; Documentation Impact; Acceptance Criteria | `docs/41_db/db_10_audit_store.md` | 4 | AC-9 | `uv run python tools/check_docs_consistency.py --domain db` | Explicit in issue |
| REQ-009 | Constraints; Documentation Impact; Acceptance Criteria | `docs/41_db/db_08_active_databases.md` | 4 | AC-9 | `uv run python tools/check_docs_consistency.py --domain db` | Explicit in issue |
| REQ-009 | Constraints; Acceptance Criteria (layer contract, gates) | N/A: verification across all target files | 5 | AC-9 | `uv run lint-imports`; `uv run python tools/run_validation_gates.py`; full suite and `diff-cover` | Explicit in issue |
| REQ-005 | Amendment 2026-12-07: Row 1 adds a new audit table to the canonical DDL; the tool inventory must name it or the DB-separation gate and its live-repository test fail | tools/check_db_separation.py | Phase 1 | AC-5 | tests/tools/test_check_db_separation.py | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261207-151253 -->
