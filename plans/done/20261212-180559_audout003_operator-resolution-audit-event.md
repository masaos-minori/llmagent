## Goal
- Let an operator record the resolution of an uncertain write in the audit trail: add the maintenance kind `resolve`, which appends exactly one `maintenance_op` record linked to the original operation, without rewriting any stored record and without being readable as a completion record.

## Priority
Low

## Scope
- **In-Scope**: one allow-listed link key for `maintenance_op`; the kind `resolve` with its required argument and reply field in the maintenance protocol; a new module that checks that the named operation exists and appends the one record; the explicit Writer dispatch branch; the CLI command and its reply printing; the matching tests; the runbook and the operator command documentation.
- **Out-of-Scope**: the audit-backed reconciler (planned separately); rewriting or deleting any stored record; a verdict or free text on the record (decided out); changing retention rules or the hash chain.
- **Dependencies**: None required. The documentation change of the audit outage evidence Plan (audout001) is already in master. The audit-backed reconciler Plan (audout002) edits the same protocol module and two documents in different places; the two need no order.

## Background
- The documented per-call step (`docs/41_db/db_10_audit_store.md` "Per-call resolution after a Writer outage", step 5) records the resolution in the operator's own change record, because the store is append-only and holds no resolution record (Explicit in docs).
- `EVENT_TYPES` in `scripts/audit_store/events.py` is a closed set with no resolution member; `maintenance_op` has a closed `details_json` allow-list of `op`, `rows_returned`, `format`, `path_hash`, `backup_id`, `truncated`, and the preview keys (Explicit in code).
- Retention decides whether an intent record has a completion by matching every outcome `ok` or `error` record by `idempotency_key_hash`, or by `operation_id` when the hash is empty (`scripts/audit_store/retention.py`). A resolution record that carried either field with outcome `ok` would remove the intent record's protection (Explicit in code).
- The maintenance kinds, argument names, required arguments, and reply fields are closed sets in `scripts/audit_store/maintenance_protocol.py`. `AuditWriterServer._execute` ends with an unconditional backup branch and `print_reply` in `scripts/audit_store/maintenance_cli.py` ends with a release branch, so a new kind needs its own branch in both (Explicit in code).
- Each completed query, export, or backup run appends one `maintenance_op` record through the Writer's append path; the maintenance socket serves only allow-listed uids (Explicit in code).
- Maintainer decision of 2026-12-12 (recorded in the Issue): the kind `resolve` appends one `maintenance_op` record with `op` `resolve`, linked through a new allow-listed key that holds the original `operation_id`; the `operation_id` and `idempotency_key_hash` fields stay empty; no verdict or free text; only maintenance allow-list uids can append it.

## Problem
The resolution of an uncertain write is not part of the audit trail, so a later reader of the trail sees the unresolved state and must find the operator's change record elsewhere.

## Reason for Change
Keeping the decision next to the evidence makes the trail self-explanatory. The change needs a contract change, which the maintainer decided on 2026-12-12.

## Implementation Intent
Add the smallest closed extension that carries the link: one details key, one kind, one argument, one reply field. The append checks that the operation exists with one fixed, parameterized statement and then appends one record through the Writer's normal append path. The record leaves the fields that retention and the reconciler read empty, so it cannot be mistaken for a completion. Each new kind is dispatched by its own explicit branch.

## Requirements
- `REQ-001`: The `maintenance_op` details allow-list MUST accept one new key that holds the original `operation_id`, and no other event type MAY accept it.
- `REQ-002`: The maintenance protocol MUST define the kind `resolve` with the required argument `operation_id` and a `resolved` reply field, refusing any other argument.
- `REQ-003`: A new module MUST check that the named operation exists in the store with a fixed statement and a bound parameter, refuse a request for an operation that does not exist without appending, and otherwise append exactly one `maintenance_op` record with `op` `resolve` and the link key, leaving `operation_id` and `idempotency_key_hash` empty.
- `REQ-004`: The Writer MUST dispatch `resolve` through its own branch before the default backup branch, and the CLI MUST provide the `resolve` command with its own reply line before the default release branch.
- `REQ-005`: A resolution MUST NOT change any stored record, MUST keep the hash chain valid, and MUST NOT change what a purge protects.
- `REQ-006`: `docs/41_db/db_10_audit_store.md` and `docs/22_mcp/mcp_06_05_reading-audit-logs.md` MUST state the recorded resolution, the command, and the link, and the runbook MUST no longer say that the store holds no resolution record.

## Implementation Target Files
**Freeze status**: Frozen

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/audit_store/events.py` | Add the link key to the `maintenance_op` allow-list | The allow-list is the closed vocabulary of what a record's details may carry | REQ-001; AC-1 | `DETAILS_ALLOW_LIST["maintenance_op"]` at lines 87-88 (checked in Step 3) | `tests/audit_store/test_events.py` | Verified |
| `tests/audit_store/test_events.py` | Update the pinned `maintenance_op` key set and assert the key is refused for other types | The test pins the six run keys exactly | REQ-001; AC-1 | `test_maintenance_op_entry_carries_the_run_keys` at lines 160-170 (checked in Step 3) | `tests/audit_store/test_events.py` | Verified |
| `scripts/audit_store/maintenance_resolve.py` | Create the existence check and the one-record append | No module appends a resolution record; the query module is the pattern for a run that appends one `maintenance_op` | REQ-003, REQ-005; AC-2, AC-3, AC-4 | Pattern in `scripts/audit_store/maintenance_query.py` `run_query` lines 194-237; `emit_purge_event` at `scripts/audit_store/retention.py` lines 190-217 (checked in Step 3) | `tests/audit_store/test_maintenance_resolve.py` | Verified |
| `tests/audit_store/test_maintenance_resolve.py` | Create the tests for the append, the refusal, the hash chain, and the retention interaction | The new module has no tests | REQ-003, REQ-005; AC-2, AC-3, AC-4 | Retention protection at `scripts/audit_store/retention.py` lines 118-135, the completion statement at lines 66-69 and the matching loop at lines 152-159 (checked in Step 3) | `tests/audit_store/test_maintenance_resolve.py` | Verified |
| `scripts/audit_store/maintenance_protocol.py` | Add the kind, the argument rules, and the reply field | The kind, argument, and reply sets are closed in this module | REQ-002; AC-5 | `MAINTENANCE_KINDS` lines 30-39, `MAINTENANCE_ARGS` lines 50-69, `_REQUIRED_ARGS` lines 71-79, `REPLY_FIELDS` lines 86-98 (checked in Step 3) | `tests/audit_store/test_maintenance_protocol.py` | Verified |
| `tests/audit_store/test_maintenance_protocol.py` | Update the pinned kind set, the per-kind argument pins, and the reply field set; add the `resolve` request cases | The tests pin each set exactly | REQ-002; AC-5 | Kind pin at line 26, argument pins at lines 124 and 209, reply pin at line 234 (checked in Step 3) | `tests/audit_store/test_maintenance_protocol.py` | Verified |
| `scripts/audit_store/writer_server.py` | Add the explicit `resolve` branch before the backup default | `_execute` ends with an unconditional backup branch | REQ-004; AC-5, AC-6 | `_execute` lines 530-600, backup default at lines 591-600 (checked in Step 3) | `tests/audit_store/test_writer_server.py` | Verified |
| `tests/audit_store/test_writer_server.py` | Add the dispatch test: `resolve` appends one record and never runs a backup | The default branch would otherwise run a backup for the new kind | REQ-004; AC-5, AC-6 | Maintenance dispatch tests importing `maintenance_protocol` at line 38; reply check at line 807 (checked in Step 3) | `tests/audit_store/test_writer_server.py` | Verified |
| `scripts/audit_store/maintenance_cli.py` | Add the `resolve` command, its argument, and its reply line | The CLI maps command names and argument fields and ends `print_reply` with a release default | REQ-004; AC-6 | `_ARGUMENT_FIELDS` lines 58-68, parser lines 95-143, `print_reply` lines 229-272 (checked in Step 3) | `tests/audit_store/test_maintenance_cli.py` | Verified |
| `tests/audit_store/test_maintenance_cli.py` | Add the command and reply tests | The new command has no tests | REQ-004; AC-6 | Command tests around lines 216-242 and 591-607 (checked in Step 3) | `tests/audit_store/test_maintenance_cli.py` | Verified |
| `docs/41_db/db_10_audit_store.md` | State the resolution record, the kind, and the link, and rewrite runbook step 5 | Step 5 says the store holds no record of the resolution; the maintenance kinds are listed at lines 261 and 371 | REQ-006; AC-7 | Per-call step lines 283-296; kinds at lines 261 and 371-372 (checked in Step 3) | N/A: documentation-only; checkers listed in Validation plan | Verified |
| `docs/22_mcp/mcp_06_05_reading-audit-logs.md` | Add the `resolve` command to the operator commands | The document lists the operator commands and their arguments | REQ-006; AC-7 | Operator commands at lines 43-49 (checked in Step 3) | N/A: documentation-only | Verified |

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
| `scripts/audit_store/maintenance_query.py` | The pattern for a run that appends one `maintenance_op` through the Writer's append callable | REQ-003 |
| `scripts/audit_store/retention.py` | Defines which rows retention protects and how it finds a completion | REQ-005 |
| `scripts/audit_store/maintenance_store.py` | The maintenance connection's read grant covers the existence check | REQ-003 |
| `scripts/audit_store/integrity.py` | `verify_stream` is the hash-chain check the tests call | REQ-005 |
| `scripts/audit_store/store.py` | The append path that stamps the identity and the chain fields | REQ-003 |

## Acceptance Criteria
- `AC-1` (REQ-001): The `maintenance_op` allow-list accepts the link key and every other event type refuses it.
- `AC-2` (REQ-003): A resolution of an existing operation appends exactly one `maintenance_op` record with `op` `resolve` and the link key, with empty `operation_id` and `idempotency_key_hash`, and the original records are unchanged.
- `AC-3` (REQ-005): The hash chain verifies after a resolution, and a purge after a resolution still protects an intent record with no completion.
- `AC-4` (REQ-003): A request for an operation that does not exist is refused and appends nothing.
- `AC-5` (REQ-002, REQ-004): The protocol accepts `resolve` with `operation_id` only, rejects any other argument, and the Writer answers it with the `resolved` field without running a backup.
- `AC-6` (REQ-004): The CLI `resolve` command sends the request and prints its own reply line.
- `AC-7` (REQ-006): The two documents state the recorded resolution and the runbook no longer says the store holds none; the documentation gates pass.

## Tests
- `REQ-001`: allow-list tests for the link key on `maintenance_op` and its refusal elsewhere.
- `REQ-002`: protocol tests for the kind, its arguments, and the reply field.
- `REQ-003`, `REQ-005`: tests for the append, the refusal of an unknown operation, the unchanged originals, the hash chain, and the purge interaction.
- `REQ-004`: a Writer dispatch test that asserts no backup runs for `resolve`, and CLI tests for the command and its reply line.

## Documentation Impact
`docs/*.md` must be updated (REQ-006): the audit store document (`docs/41_db/db_10_audit_store.md`, contract and runbook) and the audit log reading document (`docs/22_mcp/mcp_06_05_reading-audit-logs.md`, operator commands), located through `docs/00_index.md` "Document References by Task". State intent, boundaries, and failure behavior only; do not record the maintainer decision or its date in `docs/`.

## Assumptions
- The link key name is chosen at procedure time from the existing key naming style (a short lower-case name such as `resolved_operation`); only its meaning (the original `operation_id`) is fixed by the decision. Falsifiable by a reviewer rejecting the name.
- The maintenance connection's read grant covers `audit_events`, because the query kind reads it through the same connection (Strongly implied by `scripts/audit_store/maintenance_query.py`; the existence check is pinned by a test).
- The existence check matches the `operation_id` column of any record of the store, because intent and completion records of one operation share it (Explicit in code, `scripts/mcp_servers/audit.py`).
- Overlap judgment (Step 8b), compatible: the audit-backed reconciler Plan (audout002) also targets `scripts/audit_store/maintenance_protocol.py`, `tests/audit_store/test_maintenance_protocol.py`, `docs/41_db/db_10_audit_store.md`, and `docs/22_mcp/mcp_06_05_reading-audit-logs.md`. It changes the query reply fields and the filter list; this Plan changes the kind, argument, and reply field sets and the operator step. The edits are in different constants, tests, and paragraphs; each is written against the file as it is at implementation time. Also compatible: the audit restore test host-store Plan (testfail001) changes one existing restore test in `tests/audit_store/test_maintenance_cli.py` (a sandboxed store path), while this Plan adds new tests for the `resolve` command in the same module.
- Overlap judgment (Step 2, cross-plan check), compatible: the audit append uncertainty Plan (auditack001) also targets `scripts/audit_store/writer_server.py` and `tests/audit_store/test_writer_server.py`. That Plan changes `_append` and the timeout classification; this Plan adds one branch in `_execute` and one dispatch test, so no line is written twice and there is no ordering requirement, only line drift in the shared test module.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether a second resolution of the same operation should be refused | A maintainer judgment; the decision records each request as its own record | Follow the decision (each request appends one record); the maintainer may file a follow-up | False |
| UNK-02 | Whether the existence check is acceptably fast on a large store, since `operation_id` has no index | A timing on a large store | Measure in the procedure's smoke run; the job runs under the Writer's request timeout; report before adding an index (a schema change, out of scope) | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/audit_store/events.py` | Modify | Medium: allow-list read by every append validation | 6 | High (100% single author) | not applicable (rsynced) |
| `tests/audit_store/test_events.py` | Modify | Low: test module | 7 | High (100% single author) | not applicable (rsynced) |
| `scripts/audit_store/maintenance_resolve.py` | Create | Low: new module with one caller | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tests/audit_store/test_maintenance_resolve.py` | Create | Low: new test module | N/A (new) | N/A (new) | not applicable (rsynced) |
| `scripts/audit_store/maintenance_protocol.py` | Modify | Medium: closed sets read by the Writer, CLI, and tests | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/audit_store/test_maintenance_protocol.py` | Modify | Low: test module | 2 | High (100% single author) | not applicable (rsynced) |
| `scripts/audit_store/writer_server.py` | Modify | High: Writer dispatch for every maintenance kind | 5 | High (100% single author) | not applicable (rsynced) |
| `tests/audit_store/test_writer_server.py` | Modify | Low: test module | 6 | High (100% single author) | not applicable (rsynced) |
| `scripts/audit_store/maintenance_cli.py` | Modify | Medium: operator command surface | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/audit_store/test_maintenance_cli.py` | Modify | Low: test module | 2 | High (100% single author) | not applicable (rsynced) |
| `docs/41_db/db_10_audit_store.md` | Modify | Low: documentation | 12 | High (100% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_06_05_reading-audit-logs.md` | Modify | Low: documentation | 5 | High (100% single author) | not applicable (rsynced) |

## Design
- **D-1 Link field.** The record must link to the original operation without being read as its completion. Alternatives: reuse `operation_id` or `idempotency_key_hash` (retention then treats an `ok` record as the completion and unprotects the intent record), or a new allow-listed details key (chosen by the maintainer). Compatibility: one added key on one event type; no schema change, because `details_json` carries it.
- **D-2 Kind and dispatch.** A new maintenance kind on the maintenance socket keeps the append behind the maintenance uid allow-list. Alternative: a new event type on the runtime socket (a wider contract change, not chosen). The Writer's `_execute` and the CLI's `print_reply` each end with a default branch, so the explicit branches are required rows, and the protocol and dispatch phases form a release unit.
- **D-3 Existence check.** One fixed statement with a bound `operation_id` and `LIMIT 1` on the maintenance connection; no statement text comes from the caller. A missing operation is a refusal with no append.
- **D-4 Reply field.** The reply field set is closed, and the existing `created` field is the hold result; a new `resolved` count keeps each field's meaning.
- **Consumer scan** (`tools/scan_change_consumers.py`, seeds `MAINTENANCE_KINDS`, `MAINTENANCE_ARGS`, `REPLY_FIELDS`, `DETAILS_ALLOW_LIST`, run in Step 3): scripts consumers are `maintenance_protocol.py` only; the tests that pin the sets are `tests/audit_store/test_maintenance_protocol.py` (rows 6) and `tests/audit_store/test_events.py` (row 2); the other maintenance test modules import the protocol module without pinning these sets: not affected. `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` line 30 points at `DETAILS_ALLOW_LIST` generically: not affected.
- **Predictable fallout check**: module size gate (32768 B) — `writer_server.py` 25542 B, `maintenance_cli.py` 12455 B, `events.py` 12348 B, `maintenance_protocol.py` 8449 B, the new module is small: not affected. Docs: the growth is a few lines in `docs/41_db/db_10_audit_store.md` (29961 B) and `docs/22_mcp/mcp_06_05_reading-audit-logs.md`, verified by the documentation checker. Pinned counts: the set pins of rows 2 and 6. Tool inventory: no tool added. Generated blocks: none cover these sets; run `tools/generate_reference_table.py --check` at the end.
- **Persisted schema check** (`rules/persisted-schema-change.md`): no DDL, schema version, or migration changes.
- **Validation quality baseline** (Step 5): `radon cc -s -n C` found `_execute` (C, 14), `_append` (C, 11), `print_reply` (C, 14), and `validate_event` (C, 13); the new branches raise `_execute` and `print_reply`, so the procedure keeps each branch to one call. `vulture --min-confidence 80` and `bandit` reported no finding on the four Python targets. The diff-cover baseline is `N/A: no changed lines before implementation`; the implementation diff must reach the 90% threshold of `rules/toolchain.md` section 7.

## Implementation steps
Each step description MUST cite the exact file path(s) it touches by referencing rows
of `Implementation Target Files` above — do not restate file-level detail
independently of that frozen table. Write each cited path in backticks. A step is a top-level numbered item (a Phase); its
checklist items are sub-tasks, and the Execution Status table has one row per step.
Cite rows of `Implementation Target Files` in 1-indexed row order; the step sequence MUST
match the table's row order.

1. **Phase 1: Add the link key**
   - [ ] Add the key to the `maintenance_op` allow-list in `scripts/audit_store/events.py` (REQ-001)
   - [ ] Update the pinned key set and add the refusal test in `tests/audit_store/test_events.py` (REQ-001)
2. **Phase 2: Add the resolve module**
   - [ ] Create `scripts/audit_store/maintenance_resolve.py` with the existence check and the one-record append (REQ-003, REQ-005)
   - [ ] Create `tests/audit_store/test_maintenance_resolve.py` for the append, the refusal, the hash chain, and the purge interaction (REQ-003, REQ-005)
3. **Phase 3: Define the kind in the protocol**
   - [ ] Add the kind, the required argument, and the reply field in `scripts/audit_store/maintenance_protocol.py` (REQ-002)
   - [ ] Update the pins and add the request cases in `tests/audit_store/test_maintenance_protocol.py` (REQ-002)
4. **Phase 4: Dispatch in the Writer**
   - [ ] Add the explicit `resolve` branch before the backup default in `scripts/audit_store/writer_server.py` (REQ-004)
   - [ ] Add the dispatch test in `tests/audit_store/test_writer_server.py` (REQ-004)
5. **Phase 5: Add the CLI command**
   - [ ] Add the command, the argument, and the reply line in `scripts/audit_store/maintenance_cli.py` (REQ-004)
   - [ ] Add the CLI tests in `tests/audit_store/test_maintenance_cli.py` (REQ-004)
6. **Phase 6: Documentation**
   - [ ] Update `docs/41_db/db_10_audit_store.md` and `docs/22_mcp/mcp_06_05_reading-audit-logs.md` (REQ-006)
7. **Phase 7: Deployment and verification**
   - [ ] Run the validation sequence and `tools/run_validation_gates.py`; hand off to `skills/deploy/SKILL.md` once the change is committed and pushed (deploying is the user's decision) (REQ-001 to REQ-006; all rows)

### Release units
**Unit**: kind-dispatch | **Phases**: 3, 4 | **Reason**: a kind in `MAINTENANCE_KINDS` without its branch in `scripts/audit_store/writer_server.py` falls through to the backup branch, so the Writer would run a backup for a `resolve` request; the two phases cannot be validated alone in a running Writer.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/audit_store/events.py` | Unit | `uv run pytest tests/audit_store/test_events.py -v` | The allow-list pins pass with the new key |
| `scripts/audit_store/maintenance_resolve.py` | Unit | `uv run pytest tests/audit_store/test_maintenance_resolve.py -v` | One linked record, refusal of an unknown operation, valid chain, unchanged purge protection |
| `scripts/audit_store/maintenance_protocol.py`, `scripts/audit_store/writer_server.py` | Unit | `uv run pytest tests/audit_store/test_maintenance_protocol.py tests/audit_store/test_writer_server.py -v` | The pins pass; `resolve` never runs a backup |
| `scripts/audit_store/maintenance_cli.py` | Unit | `uv run pytest tests/audit_store/test_maintenance_cli.py -v` | The command and its reply line pass |
| Maintenance path end to end | Integration | `uv run pytest tests/integration/test_audit_maintenance_roundtrip.py -v` | The roundtrip passes |
| All changed Python files | Static | `uv run ruff format --check <files>`, `uv run ruff check <files>`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports`, `uv run bandit -r scripts/ -c pyproject.toml -ll` | No new finding |
| `docs/` rows | Checker | `uv run python tools/check_docs_quality.py`, `uv run python tools/generate_reference_table.py --check` | Documentation and generated-reference checks pass |
| All changed files | Full sequence | `uv run python tools/run_validation_gates.py` | Gates pass; diff-cover above 90% on changed lines |

## Risks
- **Risk**: A record that carries the original `operation_id` or `idempotency_key_hash` with outcome `ok` is read by retention as the completion and unprotects the intent record → **Mitigation**: the record leaves both fields empty and carries the link in the new details key; a test purges after a resolution and asserts the intent record stays protected.
- **Risk**: The new kind reaches the Writer's default backup branch or the CLI's default release line → **Mitigation**: explicit branches in both, declared as a release unit, with a test that no backup runs for `resolve`.
- **Risk**: The existence check scans an unindexed column on a large store → **Mitigation**: a single `LIMIT 1` statement under the request timeout; UNK-02 measures it; an index is a schema change and stays out of scope.
- **Risk**: The reconciler of the audout002 Plan reads the new record as evidence → **Mitigation**: that reconciler filters by `idempotency_key_hash`, and this record leaves the field empty, so it is never returned to it.
- **Risk**: `_execute` and `print_reply` are already complexity C, and the new branches make them harder to read → **Mitigation**: each new branch is one delegating call into the new module.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. Default rows for a freshly generated Plan (replace
with the Plan's actual steps once Implementation steps are broken down):

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the link key (`scripts/audit_store/events.py`, `tests/audit_store/test_events.py`) | Completed | — | 20261213-113228 |  |
| 2 | Add the resolve module (`scripts/audit_store/maintenance_resolve.py`, `tests/audit_store/test_maintenance_resolve.py`) | Completed | — | 20261213-113228 |  |
| 3 | Define the kind in the protocol (`scripts/audit_store/maintenance_protocol.py`, `tests/audit_store/test_maintenance_protocol.py`) | Completed | — | 20261213-113228 |  |
| 4 | Dispatch in the Writer (`scripts/audit_store/writer_server.py`, `tests/audit_store/test_writer_server.py`) | Completed | — | 20261213-113228 |  |
| 5 | Add the CLI command (`scripts/audit_store/maintenance_cli.py`, `tests/audit_store/test_maintenance_cli.py`) | Completed | — | 20261213-113228 |  |
| 6 | Update the two documents | Completed | — | 20261213-113228 |  |
| 7 | Deployment hand-off and verification | Completed | — | — | deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 4 | Procedure 07 Assumption 3 expected the unknown-operation refusal to answer `bad_request`; the maintenance dispatch classifies an execution-time `ProtocolError` as `store_refused` (socket probe verified). The audit append uncertainty Plan owns that classification line, so this batch did not change it and the dispatch test pins the actual code. Needs owner confirmation; recommendation: keep `store_refused` until that Plan's classification lands, then revisit | Yes | 20261213-113228 |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261213-010816_01_scripts_audit_store_events.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261213-010816_02_tests_audit_store_test_events.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261213-010816_03_scripts_audit_store_maintenance_resolve.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261213-010816_04_tests_audit_store_test_maintenance_resolve.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261213-010816_05_scripts_audit_store_maintenance_protocol.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261213-010816_06_tests_audit_store_test_maintenance_protocol.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261213-010816_07_scripts_audit_store_writer_server.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261213-010816_08_tests_audit_store_test_writer_server.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261213-010816_09_scripts_audit_store_maintenance_cli.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261213-010816_10_tests_audit_store_test_maintenance_cli.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261213-010816_11_docs_41_db_db_10_audit_store.md.md | 6 | Procedure | Completed | — | — |
| implementations/20261213-010816_12_docs_22_mcp_mcp_06_05_reading-audit-logs.md.md | 6 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261211-102350_audout003_operator-resolution-audit-event.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261212-180559
- **Evidence revision**: 9346491e3a82a2bd914302900c1489acccc2f9d0
- **Related target files**: `scripts/audit_store/events.py`, `tests/audit_store/test_events.py`, `scripts/audit_store/maintenance_resolve.py`, `tests/audit_store/test_maintenance_resolve.py`, `scripts/audit_store/maintenance_protocol.py`, `tests/audit_store/test_maintenance_protocol.py`, `scripts/audit_store/writer_server.py`, `tests/audit_store/test_writer_server.py`, `scripts/audit_store/maintenance_cli.py`, `tests/audit_store/test_maintenance_cli.py`, `docs/41_db/db_10_audit_store.md`, `docs/22_mcp/mcp_06_05_reading-audit-logs.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes and Implementation Intent; scripts/audit_store/events.py lines 87-88 (Step 3) | `scripts/audit_store/events.py` | 1 | AC-1 | `tests/audit_store/test_events.py` | Confirmed by repository evidence |
| REQ-001 | Issue Required Changes and Implementation Intent; scripts/audit_store/events.py lines 87-88 (Step 3) | `tests/audit_store/test_events.py` | 1 | AC-1 | `tests/audit_store/test_events.py` | Confirmed by repository evidence |
| REQ-003 | Issue Acceptance Criteria; scripts/audit_store/maintenance_query.py lines 194-237 (Step 3) | `scripts/audit_store/maintenance_resolve.py` | 2 | AC-2, AC-3, AC-4 | `tests/audit_store/test_maintenance_resolve.py` | Derived from confirmed evidence |
| REQ-005 | Issue Constraints; scripts/audit_store/retention.py lines 66-69 and 118-135 (Step 3) | `scripts/audit_store/maintenance_resolve.py` | 2 | AC-2, AC-3, AC-4 | `tests/audit_store/test_maintenance_resolve.py` | Confirmed by repository evidence |
| REQ-003 | Issue Acceptance Criteria; scripts/audit_store/maintenance_query.py lines 194-237 (Step 3) | `tests/audit_store/test_maintenance_resolve.py` | 2 | AC-2, AC-3, AC-4 | `tests/audit_store/test_maintenance_resolve.py` | Derived from confirmed evidence |
| REQ-005 | Issue Constraints; scripts/audit_store/retention.py lines 118-135 and 152-159 (Step 3) | `tests/audit_store/test_maintenance_resolve.py` | 2 | AC-2, AC-3, AC-4 | `tests/audit_store/test_maintenance_resolve.py` | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes; scripts/audit_store/maintenance_protocol.py lines 30-98 (Step 3) | `scripts/audit_store/maintenance_protocol.py` | 3 | AC-5 | `tests/audit_store/test_maintenance_protocol.py` | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes; scripts/audit_store/maintenance_protocol.py lines 30-98 (Step 3) | `tests/audit_store/test_maintenance_protocol.py` | 3 | AC-5 | `tests/audit_store/test_maintenance_protocol.py` | Confirmed by repository evidence |
| REQ-004 | Issue Required Changes; scripts/audit_store/writer_server.py lines 530-600 and maintenance_cli.py lines 229-272 (Step 3) | `scripts/audit_store/writer_server.py` | 4 | AC-5, AC-6 | `tests/audit_store/test_writer_server.py` | Confirmed by repository evidence |
| REQ-004 | Issue Required Changes; scripts/audit_store/writer_server.py lines 530-600 and maintenance_cli.py lines 229-272 (Step 3) | `tests/audit_store/test_writer_server.py` | 4 | AC-5, AC-6 | `tests/audit_store/test_writer_server.py` | Confirmed by repository evidence |
| REQ-004 | Issue Required Changes; scripts/audit_store/writer_server.py lines 530-600 and maintenance_cli.py lines 229-272 (Step 3) | `scripts/audit_store/maintenance_cli.py` | 5 | AC-6 | `tests/audit_store/test_maintenance_cli.py` | Confirmed by repository evidence |
| REQ-004 | Issue Required Changes; scripts/audit_store/writer_server.py lines 530-600 and maintenance_cli.py lines 229-272 (Step 3) | `tests/audit_store/test_maintenance_cli.py` | 5 | AC-6 | `tests/audit_store/test_maintenance_cli.py` | Confirmed by repository evidence |
| REQ-006 | Issue Documentation Impact (Step 2) | `docs/41_db/db_10_audit_store.md` | 6 | AC-7 | N/A | Explicit in issue |
| REQ-006 | Issue Documentation Impact (Step 2) | `docs/22_mcp/mcp_06_05_reading-audit-logs.md` | 6 | AC-7 | N/A | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261213-010816 -->
