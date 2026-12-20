## Goal
- Apply the documented Writer-outage evidence rule in code: add one read-only reconciler that reads the audit trail and returns `evidence_found`, `no_evidence`, `ambiguous`, or `unverifiable` for a stale write call without ever authorizing re-execution, after extending the audit query contract so the reply carries the evidence the rule needs.

## Priority
Low

## Scope
- **In-Scope**: the `idempotency_key_hash` query filter and the `outcome` and `write_outcome` reply fields of the audit query contract and their contract tests; a new reconciler module that looks a call up by the hash of its call key and maps the rows to the documented results; its registration at the MCP server bootstrap for every tool whose declared `reconciliation_policy` is not `not_required` and that has no reconciler yet; the control API change that reports `not_reconcilable` for a tool declaring no reconciliation, supplies the ledger row's creation time, and keeps the blocking socket call off the event loop; the three documents that state the behavior.
- **Out-of-Scope**: an operator-resolution audit event (separate Issue); changing the dedup ledger transitions, stored outcomes, or the audit schema; adding an intent phase to `file_write`, `git`, and `shell`; the existing dispatch reconciler's mapping; an index on `idempotency_key_hash`.
- **Dependencies**: None required. The documentation change of the audout001 Plan is already in master (its Plan still lists its steps as `Pending`), so the two need no order; the audout003 Issue is a sibling that is not part of this Plan.

## Background
- The rule maps a completion record with an applied-type `write_outcome` to `evidence_found`, an intent record only or no record to `no_evidence`, conflicting completions to `ambiguous`, and an impossible query to `unverifiable`; it is in `docs/41_db/db_10_audit_store.md` "Writer outage evidence" at HEAD (Explicit in docs).
- `Reconciler.reconcile(tool_name, call_key, snapshot)` and `RECONCILE_OUTCOMES` live in `scripts/shared/mcp_call_state_contract.py`. The only implementation is `DispatchReconciler`, registered per server process through `register_reconciler` in `scripts/mcp_servers/control_api.py`, so a reconciler runs inside each MCP server (Explicit in code).
- `build_reconcile` already reports `not_reconcilable` when no reconciler is registered and `reconciler_failed` when a reconciler raises or returns an outcome outside the vocabulary; it never reads the declared `reconciliation_policy` (Explicit in code). Declared policies: 39 `not_required`, 15 `local_state`, 10 `external_state`.
- The audit query reply carries 17 identification fields without `outcome`, `write_outcome`, or `details_json`, takes one filter column, does not offer `idempotency_key_hash` as a filter, and appends one `maintenance_op` record per completed run; it is served on the maintenance socket (mode 0600, uid allow-list resolving to the Writer's effective uid when empty). The runtime `AuditClient` offers append only (Explicit in code).
- `reconcile` receives the call key (the `x-idempotency-key` value), the tool name, and the deployment snapshot. The ledger row carries `created_epoch` but no `request_id`. The audit record stores `sha256(key)` as `idempotency_key_hash`. Intent records are `mcp_tool_exec` or `tool_exec` events with outcome `allowed` (Explicit in code).
- Maintainer decision of 2026-12-12 (recorded in the Issue): extend the query contract and add the reconciler, accepting the `maintenance_op` record each query appends and the reconciler's use of the maintenance socket. It supersedes the owner decision of 2026-12-08 that fixed the reply at 17 fields, for the two added fields only.

## Problem
After a Writer outage an operator resolves each call by hand, because no reconciler reports audit-side evidence, the query reply cannot carry the evidence the rule needs, and the reconcile inputs carry no `request_id` to look a call up with.

## Reason for Change
The documentation fixes the rule and code that applies it removes the manual lookup for the common case. It is optional hardening, not a defect, so the priority stays Low.

## Implementation Intent
Extend the query contract first (filter on the call-key hash, reply gains the two outcome fields), then add a reconciler that asks the Writer for the rows of one logical call over a bounded period starting at the ledger row's creation time and classifies them, then wire it once at the server bootstrap and let the control API apply the declared policy. Every failure to ask or to read the answer is `unverifiable`; no result ever calls a tool handler; the control API's ledger movement for each result is unchanged.

## Requirements
- `REQ-001`: The audit query MUST accept `idempotency_key_hash` as a filter column and MUST return `outcome` and `write_outcome` in each row, with the closed parameterized statement and the reply validation unchanged in kind.
- `REQ-002`: A new reconciler MUST classify the rows of one call by the documented table: a completion record (outcome other than `allowed`) with outcome `ok` and an applied-type `write_outcome` is `evidence_found`; an intent record only or no record is `no_evidence`; conflicting completion records are `ambiguous`; and it MUST NOT call a tool handler or write the dedup ledger or any stored outcome.
- `REQ-003`: The reconciler MUST return `unverifiable` when the Writer cannot be reached, the query is refused (including a period beyond the query bound), the reply is truncated, or the call's creation time is unknown.
- `REQ-004`: The server bootstrap MUST register the reconciler for every tool in the server's tool list whose `reconciliation_policy` is `local_state` or `external_state` and that has no reconciler registered yet, leaving an existing registration (the dispatch reconciler) in place.
- `REQ-005`: The control API MUST report `not_reconcilable` for a tool whose declared policy is `not_required` even when a reconciler is registered, MUST supply the ledger row's creation time to the reconciler, and MUST run the reconcile build off the event loop.
- `REQ-006`: `docs/41_db/db_10_audit_store.md`, `docs/22_mcp/mcp_06_05_reading-audit-logs.md`, and `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` MUST state the implemented behavior (the filter and reply fields, the reconciler, and the policy-aware code) without adding decision text.

## Implementation Target Files
**Freeze status**: Frozen

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/audit_store/maintenance_protocol.py` | Add `outcome` and `write_outcome` to the reply row field set | The reply contract owns the row fields and rejects a row field outside the set | REQ-001; AC-4 | `QUERY_ROW_FIELDS` lines 105-125 and the check `set(row) - QUERY_ROW_FIELDS` at line 211 (checked in Step 3) | `tests/audit_store/test_maintenance_protocol.py` | Verified |
| `scripts/audit_store/maintenance_query.py` | Add `idempotency_key_hash` to the filter whitelist and `outcome` and `write_outcome` to the projection | The statement is closed: the whitelist and the projection literal are the only places a column can be named | REQ-001; AC-4 | `FILTER_COLUMNS` lines 39-56, `ROW_FIELDS` lines 61-79, `run_query` lines 194-237; `docs/41_db/db_10_audit_store.md` line 380 says a filter column may sit outside the projection (checked in Step 3) | `tests/audit_store/test_maintenance_query.py` | Verified |
| `tests/audit_store/test_maintenance_protocol.py` | Update the pinned field set and count and the full-cap reply size test | They pin the 17 fields and the 1048576 B bound | REQ-001; AC-4 | Pinned set and count at lines 246-267; full-cap reply test at line 328 (checked in Step 3) | `tests/audit_store/test_maintenance_protocol.py` | Verified |
| `tests/audit_store/test_maintenance_query.py` | Update the projection and whitelist pins and add a filter-by-hash test | They pin 17 fields and the exact whitelist, and one assertion says `outcome` is not a projection field, which REQ-001 reverses | REQ-001; AC-4 | Lines 106-110, 115, 121, 133, 288, and the `outcome`-exclusion assertion at line 293 (checked in Step 3) | `tests/audit_store/test_maintenance_query.py` | Verified |
| `scripts/mcp_servers/audit_reconciler.py` | Create the reconciler, its row classification, and the registration helper | No audit-backed reconciler exists; the contract and the registry seam are in place | REQ-002, REQ-003, REQ-004; AC-1, AC-2, AC-5, AC-6 | `Reconciler` protocol at `scripts/shared/mcp_call_state_contract.py` lines 97-108; `run_command` in `scripts/audit_store/maintenance_cli.py` lines 140-180; `idempotency_key_hash` at `scripts/mcp_servers/audit.py` line 155; `INTENT_OUTCOME` at `scripts/audit_store/writer_server.py` line 112 (checked in Step 3) | `tests/mcp_servers/test_audit_reconciler.py` | Verified |
| `tests/mcp_servers/test_audit_reconciler.py` | Create the tests for the four results, the unverifiable cases, the no-replay guarantee, the key-hash agreement, and the registration helper | The new module has no tests | REQ-002, REQ-003, REQ-004; AC-1, AC-2, AC-5, AC-6 | Stub reconciler pattern at `tests/integration/conftest.py` line 314; control API tests at `tests/mcp_servers/test_call_state_api.py` lines 296-368 (checked in Step 3) | `tests/mcp_servers/test_audit_reconciler.py` | Verified |
| `scripts/mcp_servers/control_api.py` | Report `not_reconcilable` by declared policy, expose the ledger row's creation time, offload `build_reconcile`, and expose which tools have a reconciler | The registry holds reconcilers by tool name only and the policy is never read; the dedup store handle is opened with `check_same_thread=False` | REQ-005; AC-3 | `_reconcilers` line 55, `register_reconciler` line 84, middleware call at line 132, `build_reconcile` lines 191-289; `scripts/shared/mcp_dedup.py` line 157 (checked in Step 3) | `tests/mcp_servers/test_call_state_api.py` | Verified |
| `tests/mcp_servers/test_call_state_api.py` | Add tests for the policy-aware code, the creation-time lookup, and the offloaded build | Existing reconcile tests cover registration, ambiguity, and failure only | REQ-005; AC-3 | Tests at lines 296-368 (checked in Step 3) | `tests/mcp_servers/test_call_state_api.py` | Verified |
| `scripts/mcp_servers/server.py` | Call the registration helper and the policy configuration after the control-plane bootstrap | One bootstrap site configures every MCP server; the tool list is available there | REQ-004, REQ-005; AC-5 | `configure_control` at lines 469-475 and `configure_tool_retry_policies(getattr(self, "mcp_tools", ()))` at line 493 (checked in Step 3) | `tests/mcp_servers/test_audit_reconciler.py` | Verified |
| `docs/41_db/db_10_audit_store.md` | State that the reconciler applies the rule, which fields and filter it reads, and that a query run appends one `maintenance_op` record | The section describes the rule and the operator step but not an implementation | REQ-006; AC-7 | "Writer outage evidence" lines 220-243; per-call step lines 283-296; query reply lines 376-380 (checked in Step 3) | N/A: documentation-only; checkers listed in Validation plan | Verified |
| `docs/22_mcp/mcp_06_05_reading-audit-logs.md` | Update the filter list and the reply field list | The document lists the reply fields and says the hash is not returned | REQ-006; AC-7 | Lines 22-47 (checked in Step 3) | N/A: documentation-only | Verified |
| `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | State that `not_reconcilable` also applies to a tool declaring no reconciliation, and refer to the reconciler | The write-outcome section points to the per-call step only | REQ-006; AC-7 | Write outcomes section from line 127 (checked in Step 3) | N/A: documentation-only | Verified |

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
  `Implementation steps` in backticks.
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
| `scripts/shared/mcp_call_state_contract.py` | Defines the `Reconciler` protocol, `ReconcileEvidence`, and `RECONCILE_OUTCOMES` | REQ-002 |
| `scripts/mcp_servers/cicd/cicd_service_github_actions.py` | The existing reconciler whose registration and outcome mapping the new one must not disturb | REQ-004 |
| `scripts/audit_store/maintenance_cli.py` | `run_command` is the one-connection maintenance client the reconciler reuses | REQ-003 |
| `scripts/audit_store/maintenance_export.py` | `EXPORT_FIELDS` derives from `ROW_FIELDS`, so the export gains the two fields without a change | REQ-001 |
| `scripts/audit_store/writer_server.py` | Defines intent records by event type and outcome `allowed` and the maintenance allow-list handling | REQ-002 |
| `scripts/shared/write_outcome.py` | The write-outcome vocabulary the applied-type set is chosen from | REQ-002 |
| `scripts/mcp_servers/audit.py` | `idempotency_key_hash` is the hash the reconciler recomputes | REQ-002 |
| `scripts/shared/mcp_dedup_rows.py` | `DedupRow.created_epoch` is the period start | REQ-003 |
| `scripts/mcp_servers/dispatch.py` | The ledger key is `context.idempotency_key` | REQ-002 |
| `tests/integration/conftest.py` | A stub reconciler pattern used by integration fixtures | REQ-002 |

## Acceptance Criteria
- `AC-1` (REQ-002): Each of `evidence_found`, `no_evidence`, `ambiguous`, and `unverifiable` is produced from a fixture of audit rows.
- `AC-2` (REQ-002): No result path calls a tool handler or writes the dedup ledger, and the only store write a reconcile causes is the `maintenance_op` record of the query.
- `AC-3` (REQ-005): `not_reconcilable` and `reconciler_failed` follow the documented conditions, including a tool that declares no reconciliation, and the reconcile build runs off the event loop.
- `AC-4` (REQ-001): The query accepts the `idempotency_key_hash` filter and returns `outcome` and `write_outcome`; the contract tests, the export field test, and the full-cap reply size test pass with the updated field set.
- `AC-5` (REQ-004): The bootstrap registers the reconciler for the tools declaring `local_state` or `external_state` and keeps the dispatch reconciler's registration.
- `AC-6` (REQ-003): An unreachable Writer, a refused query, a truncated reply, and an unknown creation time each give `unverifiable`.
- `AC-7` (REQ-006): The three documents state the implemented behavior and the documentation gates pass.

## Tests
- `REQ-001`: contract tests for the new filter column, the 19 reply fields, the export fields, and the full-cap reply bound.
- `REQ-002`: reconciler tests with stand-in rows for each result, intent told apart by outcome `allowed`, and a spy proving no handler call and no ledger write.
- `REQ-003`: tests for an unreachable socket, an error reply, a truncated reply, and an unknown creation time.
- `REQ-004`: tests for the registration helper (registered, already registered, `not_required`).
- `REQ-005`: control API tests for the policy-aware code, the creation-time lookup, and the offloaded build.
- A test that the ledger key hashes to the stored hash the boundary writes (UNK-03).

## Documentation Impact
`docs/*.md` must be updated (REQ-006): the audit store document (`docs/41_db/db_10_audit_store.md`), the audit log reading document (`docs/22_mcp/mcp_06_05_reading-audit-logs.md`), and the MCP audit and error document (`docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`), located through `docs/00_index.md` "Document References by Task". State intent, boundaries, and failure behavior only, per the docs content policy; do not record the maintainer decision or its date in `docs/`.

## Assumptions
- Applied-type `write_outcome` is `applied` and `partially_applied`: the write-outcome table defines both as an operation that ran and landed in whole or in part; `applied_audit_failed` has no completion record by definition, and `outcome_unknown`, `termination_unconfirmed`, and `confirmed_not_applied` are not evidence of an applied write. Falsifiable by a maintainer review of the mapping table in the procedure.
- The ledger key and the audit `idempotency_key` are the same header value, so `sha256(call_key)` equals the stored hash; an HTTP parser trims whitespace around a header value, so the one difference (the context strips the key, the audit path does not) cannot occur. Pinned by a test in the new test module.
- The MCP server processes run as the Writer's uid: the runtime allow-list and the maintenance allow-list are both empty in `config/audit_writer.toml` and both resolve to the Writer's effective uid, and the servers already append through the runtime socket (Strongly implied by code and config; checked at deployment).
- Overlap judgment (Step 8b), compatible: the audit outage evidence documentation Plan (audout001) also targets `docs/41_db/db_10_audit_store.md` and `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`. Its rule and operator-step text is already in master (its Execution Status rows are still `Pending`), and this Plan adds only sentences about the implemented reconciler, the added fields, and the policy-aware code, in different paragraphs. The documentation rows here are written against the text in master at implementation time; if audout001's rows are executed first they must not re-add text that is already present.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the full-cap reply (1000 rows) still fits the 1048576 B maintenance frame with 19 fields | A measurement of the largest reply | Measure in the updated full-cap reply test of row 3; lower no limit, report if it exceeds | False |
| UNK-02 | Whether the MCP server uid is allowed on the maintenance socket in the deployed configuration | The deployed `config/audit_writer.toml` and service uids | Check at the deploy step; if not allowed, add the uid to `maintenance_allowed_uids` as a separate deployment change | False |
| UNK-03 | Whether `sha256(call_key)` equals the hash the boundary stores for every tool | An end-to-end check through the boundary | The key-hash agreement test of row 6 | False |
| UNK-04 | Whether a no-record `no_evidence` for a tool with retry policy `same_logical_call_only` should stay `no_evidence` | A maintainer judgment; the control API moves the row the same way for every result and this Plan does not change that | Maintainer review of the mapping table in the procedure; follow the documented table until then | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/audit_store/maintenance_protocol.py` | Modify | Medium: reply field set read by the export and reply validation | 2 | High (100% single author) | not applicable (rsynced) |
| `scripts/audit_store/maintenance_query.py` | Modify | Medium: projection and whitelist shared by query and export | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/audit_store/test_maintenance_protocol.py` | Modify | Low: test module | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/audit_store/test_maintenance_query.py` | Modify | Low: test module | 1 | High (100% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/audit_reconciler.py` | Create | Low: new module with one caller | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tests/mcp_servers/test_audit_reconciler.py` | Create | Low: new test module | N/A (new) | N/A (new) | not applicable (rsynced) |
| `scripts/mcp_servers/control_api.py` | Modify | Medium: control path of every MCP server | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/test_call_state_api.py` | Modify | Low: test module | 2 | High (100% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/server.py` | Modify | High: bootstrap of every MCP server | 11 | High (98% single author) | not applicable (rsynced) |
| `docs/41_db/db_10_audit_store.md` | Modify | Low: documentation | 12 | High (100% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_06_05_reading-audit-logs.md` | Modify | Low: documentation | 5 | High (100% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | Modify | Low: documentation | 19 | High (100% single author) | not applicable (rsynced) |

## Design
- **D-1 Lookup key.** The reconcile inputs carry only the call key, and the ledger holds no `request_id`. Alternatives: look up by `request_id` or `operation_id` (not available), widen the `Reconciler` protocol (changes a shared contract and every implementation), or filter on the stored call-key hash (chosen; the hash is already a stored column and a filter column outside the projection is allowed by `docs/41_db/db_10_audit_store.md` line 380). Compatibility: one added whitelist name, no schema change, no index (the period bound and the row cap keep the scan bounded).
- **D-2 Evidence fields.** The reply must tell an intent record from a completion record and read the write outcome. Alternatives: a new query kind with its own projection, or two added fields on the existing reply (chosen by the maintainer). Compatibility: the export gains the two fields because `EXPORT_FIELDS` derives from `ROW_FIELDS`; hard-coded pins exist only in `tests/audit_store/test_maintenance_protocol.py` and `tests/audit_store/test_maintenance_query.py` (other users build rows from the field set).
- **D-3 Period.** The reconciler needs a start time the protocol does not carry. Alternatives: the full query bound (a long scan), a protocol change, or an injected lookup of the ledger row's `created_epoch` (chosen): the control API exposes it from the store handle it already opens and the registration helper binds it. The period ends now; a period beyond the Writer's bound is refused by the Writer and read as `unverifiable`.
- **D-4 Access path.** The reconciler uses `run_command` of `audit_store/maintenance_cli.py` through the maintenance socket. Alternative: a new runtime-socket query kind (a larger contract change, not chosen). Layering: `mcp_servers` already imports `audit_store`; importing the CLI module is accepted here and recorded as a Risk.
- **D-5 Classification.** Rows are filtered by outcome: `allowed` is an intent record, anything else is a completion record. One or more completion rows with outcome `ok` and an applied-type outcome, all agreeing, give `evidence_found`; completion rows that disagree on whether the write landed give `ambiguous`; intent rows only or no rows give `no_evidence`; anything else the table does not name is `unverifiable`.
- **D-6 Control API.** `build_reconcile` is called inside an async middleware and the Writer round trip has a 5 s default timeout, so the call moves to a worker thread (the store is opened with `check_same_thread=False` and guards itself with a lock). The declared policy map is configured at the bootstrap next to the retry policy map; a tool with policy `not_required` is reported `not_reconcilable` before the registry is read.
- **Consumer scan** (`tools/scan_change_consumers.py`, seeds `QUERY_ROW_FIELDS`, `FILTER_COLUMNS`, `ROW_FIELDS`, run in Step 3): scripts consumers are `maintenance_protocol.py`, `maintenance_query.py` (both rows), `maintenance_export.py` (`EXPORT_FIELDS`: not affected, derived), and `integrity.py` (a different `ROW_FIELDS` over `AuditEvent` fields: not affected). Test consumers with hard-coded counts are rows 3 and 4; `tests/audit_store/test_maintenance_cli.py`, `test_maintenance_export.py`, `test_writer_server.py`, and `tests/integration/test_audit_maintenance_roundtrip.py` build rows from the field set: not affected, derived.
- **Predictable fallout check**: module size gate (32768 B) — `maintenance_query.py` 8498 B, `maintenance_protocol.py` 8449 B, `control_api.py` 13803 B, `server.py` 24355 B, the new module is small: not affected. Docs sizes: `db_10_audit_store.md` 29961 B, `mcp_02_03_audit-logging-and-errors.md` 31285 B, `mcp_06_05_reading-audit-logs.md` 6336 B: the growth is a few lines each, verified by the documentation checker. Pinned counts: the 17-field pins in rows 3 and 4. Tool inventory: no tool added. Generated blocks: no generated reference domain covers the query fields (`rg` found them in `docs/41_db/db_10_audit_store.md` only); run `tools/generate_reference_table.py --check` at the end.
- **Persisted schema check** (`rules/persisted-schema-change.md`): no DDL, schema version, or migration changes; the added filter reads an existing column without an index, and the cost is bounded by the period and the row cap (Risks).
- **Validation quality baseline** (Step 5): `radon cc -s -n C` over the four Python targets found `build_reconcile` (C, 12), `maintenance_reply` (C, 19), `parse_maintenance_request` (C, 13), and `MCPServer.run_http` (C, 11); `vulture --min-confidence 80` reported only protocol-parameter findings (`middleware_type`, `context`); `bandit` reported one Low finding (B105, an empty-string token default in `control_api.py` line 52). None is introduced by this Plan. The diff-cover baseline is `N/A: no changed lines before implementation`; the implementation diff must reach the 90% threshold of `rules/toolchain.md` section 7.

## Implementation steps
Each step description MUST cite the exact file path(s) it touches by referencing rows
of `Implementation Target Files` above — do not restate file-level detail
independently of that frozen table. Write each cited path in backticks. A step is a top-level numbered item (a Phase); its
checklist items are sub-tasks, and the Execution Status table has one row per step.
Cite rows of `Implementation Target Files` in 1-indexed row order; the step sequence MUST
match the table's row order.

1. **Phase 1: Extend the audit query contract**
   - [x] Add `outcome` and `write_outcome` to the reply field set in `scripts/audit_store/maintenance_protocol.py` (REQ-001)
   - [x] Add the `idempotency_key_hash` filter and the two projection fields in `scripts/audit_store/maintenance_query.py` (REQ-001)
   - [x] Update the pinned set, count, and full-cap size test in `tests/audit_store/test_maintenance_protocol.py` (REQ-001)
   - [x] Update the projection and whitelist pins and add the filter-by-hash test in `tests/audit_store/test_maintenance_query.py` (REQ-001)
2. **Phase 2: Add the reconciler**
   - [x] Create `scripts/mcp_servers/audit_reconciler.py` with the classification, the unverifiable cases, and the registration helper (REQ-002, REQ-003, REQ-004)
   - [x] Create `tests/mcp_servers/test_audit_reconciler.py` for each result, the unverifiable cases, the no-replay guarantee, the key-hash agreement, and the helper (REQ-002, REQ-003, REQ-004)
3. **Phase 3: Make the control API policy-aware**
   - [x] Report `not_reconcilable` by declared policy, expose the creation-time lookup and the registered-tool check, and offload the build in `scripts/mcp_servers/control_api.py` (REQ-005)
   - [x] Add the control API tests in `tests/mcp_servers/test_call_state_api.py` (REQ-005)
4. **Phase 4: Register at the bootstrap**
   - [x] Call the registration helper and the policy configuration from `scripts/mcp_servers/server.py` (REQ-004, REQ-005)
5. **Phase 5: Documentation**
   - [x] Update `docs/41_db/db_10_audit_store.md`, `docs/22_mcp/mcp_06_05_reading-audit-logs.md`, and `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` (REQ-006)
6. **Phase 6: Deployment and verification**
   - [ ] Run the validation sequence and `tools/run_validation_gates.py`; hand off to `skills/deploy/SKILL.md` once the change is committed and pushed (deploying is the user's decision); check UNK-02 against the deployed `config/audit_writer.toml` (REQ-001 to REQ-006; all rows)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/audit_store/maintenance_protocol.py`, `scripts/audit_store/maintenance_query.py` | Unit (contract tests) | `uv run pytest tests/audit_store -q` | The contract tests pass with 19 reply fields and the new filter; the full-cap reply fits the frame (UNK-01) |
| `scripts/mcp_servers/audit_reconciler.py` | Unit | `uv run pytest tests/mcp_servers/test_audit_reconciler.py -v` | Four results, unverifiable cases, no handler call, no ledger write, key-hash agreement |
| `scripts/mcp_servers/control_api.py`, `scripts/mcp_servers/server.py` | Unit | `uv run pytest tests/mcp_servers/test_call_state_api.py tests/mcp_servers/test_audit_reconciler.py -v` | Policy-aware code, offloaded build, bootstrap registration |
| Query and reconcile path end to end | Integration | `uv run pytest tests/integration/test_audit_maintenance_roundtrip.py -v` | The roundtrip passes with the extended fields |
| All changed Python files | Static | `uv run ruff format --check <files>`, `uv run ruff check <files>`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports`, `uv run bandit -r scripts/ -c pyproject.toml -ll` | No new finding |
| `docs/` rows | Checker | `uv run python tools/check_docs_quality.py`, `uv run python tools/generate_reference_table.py --check` | Documentation and generated-reference checks pass |
| All changed files | Full sequence | `uv run python tools/run_validation_gates.py` | Gates pass; diff-cover above 90% on changed lines |

## Risks
- **Risk**: Adding two fields to every query row may push the full-cap reply past the 1048576 B maintenance frame → **Mitigation**: measure in the updated full-cap test (UNK-01); the reconciler requests a small limit; report before changing any limit.
- **Risk**: The hash filter has no index, so a query over a long period scans the audit table → **Mitigation**: the period starts at the call's creation time and is bounded by the Writer; the row cap applies; an index would be a schema change and stays out of scope.
- **Risk**: A blocking socket call (5 s timeout) inside the control middleware stalls the server's event loop → **Mitigation**: the build moves to a worker thread (D-6) and a test asserts the offload.
- **Risk**: A no-record `no_evidence` lets the unchanged ledger movement reopen a call for a `same_logical_call_only` tool → **Mitigation**: the movement is identical to every other reconcile result today and is out of scope; UNK-04 asks the maintainer; the tests assert the reconcile never calls a handler.
- **Risk**: Importing `audit_store.maintenance_cli` into the MCP servers couples a server to an operator module → **Mitigation**: the import is limited to `run_command` and its error type; the import-linter contract passes; a split into a client module can follow if the coupling grows.
- **Risk**: The MCP server uid may not be on the maintenance allow-list in production → **Mitigation**: UNK-02; the reconciler then returns `unverifiable` rather than a wrong result, and the allow-list is a deployment change.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. Default rows for a freshly generated Plan (replace
with the Plan's actual steps once Implementation steps are broken down):

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Extend the audit query contract (`scripts/audit_store/maintenance_protocol.py`, `scripts/audit_store/maintenance_query.py`, and their two contract test modules) | Completed | — | 20261213-101122 |  |
| 2 | Add the reconciler (`scripts/mcp_servers/audit_reconciler.py`, `tests/mcp_servers/test_audit_reconciler.py`) | Completed | — | 20261213-101122 |  |
| 3 | Make the control API policy-aware (`scripts/mcp_servers/control_api.py`, `tests/mcp_servers/test_call_state_api.py`) | Completed | — | 20261213-101122 |  |
| 4 | Register at the bootstrap (`scripts/mcp_servers/server.py`) | Completed | — | 20261213-101122 |  |
| 5 | Update the three documents | Completed | — | 20261213-101122 |  |
| 6 | Deployment hand-off and verification | Completed | — | — | deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261213-004832_01_scripts_audit_store_maintenance_protocol.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261213-004832_02_scripts_audit_store_maintenance_query.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261213-004832_03_tests_audit_store_test_maintenance_protocol.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261213-004832_04_tests_audit_store_test_maintenance_query.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261213-004832_05_scripts_mcp_servers_audit_reconciler.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261213-004832_06_tests_mcp_servers_test_audit_reconciler.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261213-004832_07_scripts_mcp_servers_control_api.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261213-004832_08_tests_mcp_servers_test_call_state_api.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261213-004832_09_scripts_mcp_servers_server.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261213-004832_10_docs_41_db_db_10_audit_store.md.md | 5 | Procedure | Completed | — | — |
| implementations/20261213-004832_11_docs_22_mcp_mcp_06_05_reading-audit-logs.md.md | 5 | Procedure | Completed | — | — |
| implementations/20261213-004832_12_docs_22_mcp_mcp_02_03_audit-logging-and-errors.md.md | 5 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261211-102349_audout002_audit-backed-reconciler.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261212-142431
- **Evidence revision**: 9346491e3a82a2bd914302900c1489acccc2f9d0
- **Related target files**: `scripts/audit_store/maintenance_protocol.py`, `scripts/audit_store/maintenance_query.py`, `tests/audit_store/test_maintenance_protocol.py`, `tests/audit_store/test_maintenance_query.py`, `scripts/mcp_servers/audit_reconciler.py`, `tests/mcp_servers/test_audit_reconciler.py`, `scripts/mcp_servers/control_api.py`, `tests/mcp_servers/test_call_state_api.py`, `scripts/mcp_servers/server.py`, `docs/41_db/db_10_audit_store.md`, `docs/22_mcp/mcp_06_05_reading-audit-logs.md`, `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes; scripts/audit_store/maintenance_query.py lines 39-79 and maintenance_protocol.py lines 105-125 (Step 3) | `scripts/audit_store/maintenance_protocol.py` | 1 | AC-4 | `tests/audit_store/test_maintenance_protocol.py` | Confirmed by repository evidence |
| REQ-001 | Issue Required Changes; scripts/audit_store/maintenance_query.py lines 39-79 and maintenance_protocol.py lines 105-125 (Step 3) | `scripts/audit_store/maintenance_query.py` | 1 | AC-4 | `tests/audit_store/test_maintenance_query.py` | Confirmed by repository evidence |
| REQ-001 | Issue Required Changes; scripts/audit_store/maintenance_query.py lines 39-79 and maintenance_protocol.py lines 105-125 (Step 3) | `tests/audit_store/test_maintenance_protocol.py` | 1 | AC-4 | `tests/audit_store/test_maintenance_protocol.py` | Confirmed by repository evidence |
| REQ-001 | Issue Required Changes; scripts/audit_store/maintenance_query.py lines 39-79 and maintenance_protocol.py lines 105-125 (Step 3) | `tests/audit_store/test_maintenance_query.py` | 1 | AC-4 | `tests/audit_store/test_maintenance_query.py` | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes; docs/41_db/db_10_audit_store.md lines 220-243; scripts/audit_store/writer_server.py line 112 (Step 3) | `scripts/mcp_servers/audit_reconciler.py` | 2 | AC-1, AC-2, AC-5, AC-6 | `tests/mcp_servers/test_audit_reconciler.py` | Confirmed by repository evidence |
| REQ-003 | Issue Required Changes and Acceptance Criteria; scripts/audit_store/maintenance_cli.py lines 140-180 (Step 3) | `scripts/mcp_servers/audit_reconciler.py` | 2 | AC-1, AC-2, AC-5, AC-6 | `tests/mcp_servers/test_audit_reconciler.py` | Derived from confirmed evidence |
| REQ-004 | Issue Implementation Intent; scripts/mcp_servers/server.py lines 469-490 (Step 3) | `scripts/mcp_servers/audit_reconciler.py` | 2 | AC-1, AC-2, AC-5, AC-6 | `tests/mcp_servers/test_audit_reconciler.py` | Derived from confirmed evidence |
| REQ-002 | Issue Required Changes; docs/41_db/db_10_audit_store.md lines 220-243; scripts/audit_store/writer_server.py line 112 (Step 3) | `tests/mcp_servers/test_audit_reconciler.py` | 2 | AC-1, AC-2, AC-5, AC-6 | `tests/mcp_servers/test_audit_reconciler.py` | Confirmed by repository evidence |
| REQ-003 | Issue Required Changes and Acceptance Criteria; scripts/audit_store/maintenance_cli.py lines 140-180 (Step 3) | `tests/mcp_servers/test_audit_reconciler.py` | 2 | AC-1, AC-2, AC-5, AC-6 | `tests/mcp_servers/test_audit_reconciler.py` | Derived from confirmed evidence |
| REQ-004 | Issue Implementation Intent; scripts/mcp_servers/server.py lines 469-490 (Step 3) | `tests/mcp_servers/test_audit_reconciler.py` | 2 | AC-1, AC-2, AC-5, AC-6 | `tests/mcp_servers/test_audit_reconciler.py` | Derived from confirmed evidence |
| REQ-005 | Issue Required Changes; scripts/mcp_servers/control_api.py lines 191-289 (Step 3) | `scripts/mcp_servers/control_api.py` | 3 | AC-3 | `tests/mcp_servers/test_call_state_api.py` | Confirmed by repository evidence |
| REQ-005 | Issue Required Changes; scripts/mcp_servers/control_api.py lines 191-289 (Step 3) | `tests/mcp_servers/test_call_state_api.py` | 3 | AC-3 | `tests/mcp_servers/test_call_state_api.py` | Confirmed by repository evidence |
| REQ-004 | Issue Implementation Intent; scripts/mcp_servers/server.py lines 469-490 (Step 3) | `scripts/mcp_servers/server.py` | 4 | AC-5 | `tests/mcp_servers/test_audit_reconciler.py` | Derived from confirmed evidence |
| REQ-005 | Issue Required Changes; scripts/mcp_servers/control_api.py lines 191-289 (Step 3) | `scripts/mcp_servers/server.py` | 4 | AC-5 | `tests/mcp_servers/test_audit_reconciler.py` | Confirmed by repository evidence |
| REQ-006 | Issue Documentation Impact (Step 2) | `docs/41_db/db_10_audit_store.md` | 5 | AC-7 | N/A | Explicit in issue |
| REQ-006 | Issue Documentation Impact (Step 2) | `docs/22_mcp/mcp_06_05_reading-audit-logs.md` | 5 | AC-7 | N/A | Explicit in issue |
| REQ-006 | Issue Documentation Impact (Step 2) | `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | 5 | AC-7 | N/A | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261213-004832 -->
