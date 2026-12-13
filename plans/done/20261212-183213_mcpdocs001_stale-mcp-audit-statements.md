## Goal
- Make the MCP documents state the current audit destination: correct the four stale audit-destination statements that describe a JSON-lines entry, a per-server log, or a configured audit log path, and reference the event contract owner for the three field-table passages that restate it.

## Priority
Low

## Scope
- **In-Scope**: the stale statements in `docs/22_mcp/mcp_03_03_transport-and-health.md`, `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md`, `docs/22_mcp/mcp_04_01_web-search-file-read-github.md`, and `docs/22_mcp/mcp_06_13_pre-production-fail-open-checklist.md`; the restated passages of the field table in `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` (the `details_json` row, the `write_outcome` row, and the stamping clause of the `service` row).
- **Out-of-Scope**: the Git chapter and the Git audit-failure policy; the write-outcome table row and the `db_09` pointer (audout001 Plan) and the reconciler sentence (audout002 Plan); any audit writer behavior; a broader cleanup of function, config, and test inventories in the MCP chapters; other documents outside `docs/22_mcp/`.
- **Dependencies**: None required. The audit outage evidence Plan (audout001) and the audit-backed reconciler Plan (audout002) edit other passages of `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`; the edits are in different passages and need no order.

## Background
- Every audit record is appended through `AuditClient` to the `audit.sqlite` store; no consumer writes an audit file. The current statements are in `docs/22_mcp/mcp_06_05_reading-audit-logs.md`, the Destination row of `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`, and `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` "Audit Boundary And Query Delegation" (Explicit in docs and code).
- Stale statements, all confirmed: `mcp_03_03_transport-and-health.md` line 118 ("`audit_tool_exec()` writes a `tool_exec` JSON-lines entry carrying `mcp_request_id`"); `mcp_03_04_tool-call-tracing-and-lifecycle.md` lines 35-37 (an example "audit log (JSON-lines)" with the retired names `event`, `ts`, and `mcp_request_id`); `mcp_04_01_web-search-file-read-github.md` line 122 (the GitHub record "to `github-mcp.log`", which is the application log built in `scripts/mcp_servers/github/github_server.py`); `mcp_06_13_pre-production-fail-open-checklist.md` line 28 ("Audit log path is configured and writable"; the per-server `audit_log_path` keys are removed, `reject_removed_keys` in the git, github, and shell config models) (Explicit in docs and code).
- `audit_tool_exec()` exists in `scripts/agent/tool_audit.py` and appends a `tool_exec` event through the client; the retired names map to `event_type`, `occurred_at`, and `request_id` in the normalization map of `docs/41_db/db_10_audit_store.md` (Explicit in code and docs).
- The field table classification, decided by comparison with the event contract table of `db_10_audit_store.md`: the `details_json` row, the `write_outcome` row, and the stamping clause of the `service` row restate contract meanings; every other row states a consumer-specific source or value and stays, and the table columns stay (Derived from confirmed evidence).
- Intentionally kept hits of the wider search of `docs/22_mcp/`: the application-log lines (`Logs: <log_dir>/<server>-mcp.log`), `mcp_04_01` line 83 (file-read-mcp emits no audit record, confirmed in `scripts/mcp_servers/file/read_server.py`), `mcp_06_05` line 47 (`jsonl` is an export file format), the current-destination statements named above, and the generic phrase "audit log" naming the audit store (Explicit in docs).
- No documentation gate detects these statements: `check_docs_content_policy.py --strict` and `check_docs_consistency.py --domain mcp` pass at HEAD (Explicit in command output, run in Step 3).

## Problem
A reader of the tracing and transport chapters concludes that an audit record is a JSON-lines entry in a log file, a reader of the GitHub catalog looks for audit evidence in `github-mcp.log`, and the pre-production checklist asks for an audit log path that no longer exists.

## Reason for Change
Current-spec documents must state the current destination. The statements mislead understanding but break nothing, so the priority is Low.

## Implementation Intent
Rewrite each stale statement to the current behavior and cite the destination owners instead of restating them. In the field table, replace the restated contract meanings of three passages with a reference to the contract owner and keep every consumer-specific value, the columns, and the correlation, privacy, and recovery constraints.

## Requirements
- `REQ-001`: `docs/22_mcp/mcp_03_03_transport-and-health.md` step 5 MUST state that `audit_tool_exec()` appends a `tool_exec` event through the audit client to the audit store, carrying the call's `request_id`, and MUST cite `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` for the shape.
- `REQ-002`: `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md` MUST replace the JSON-lines example with a description in contract field names (`event_type` `tool_exec`, an empty `request_id` because no response was received, the `outcome` and `error_code` of the failure) that names the audit store, and MUST keep the note about the empty request identifier.
- `REQ-003`: `docs/22_mcp/mcp_04_01_web-search-file-read-github.md` MUST state that the GitHub `mcp_tool_exec` record is appended through the audit client to the audit store, and MUST NOT name `github-mcp.log` as its destination; the application-log line stays.
- `REQ-004`: `docs/22_mcp/mcp_06_13_pre-production-fail-open-checklist.md` MUST replace the audit log path item with the current check: the audit Writer is running and reachable by the MCP servers, because an audit-required operation is refused while it is not, with a reference to `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md`.
- `REQ-005`: The field table of `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` MUST reference the contract owner for the `details_json` row, the `write_outcome` row, and the `service` stamping clause, and MUST keep every other row, every column, and the correlation, privacy, and recovery constraints.
- `REQ-006`: No document under `docs/22_mcp/` MAY describe an audit record as a JSON-lines entry or as written to a per-server log or a configured audit path, and the documentation gates MUST pass.

## Implementation Target Files
**Freeze status**: Frozen

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/22_mcp/mcp_03_03_transport-and-health.md` | Correct step 5 of the success path to the audit client and the store | The step describes a JSON-lines entry with a retired field name | REQ-001, REQ-006; AC-1, AC-6 | Line 118; `audit_tool_exec` at `scripts/agent/tool_audit.py` line 399 appends through the client (checked in Step 3) | N/A: documentation-only; checkers listed in Validation plan | Verified |
| `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md` | Replace the JSON-lines example with a contract-name description | The example shows a JSON-lines log entry with `event`, `ts`, and `mcp_request_id` | REQ-002, REQ-006; AC-2, AC-6 | Lines 35-37; normalization map in `docs/41_db/db_10_audit_store.md` (checked in Step 3) | N/A: documentation-only | Verified |
| `docs/22_mcp/mcp_04_01_web-search-file-read-github.md` | Correct the GitHub Audit bullet to the audit client and the store | The bullet names `github-mcp.log`, which is the application log | REQ-003, REQ-006; AC-3, AC-6 | Line 122; `scripts/mcp_servers/github/github_server.py` line 92 builds the application log (checked in Step 3) | N/A: documentation-only | Verified |
| `docs/22_mcp/mcp_06_13_pre-production-fail-open-checklist.md` | Replace the audit log path item with the Writer reachability check | The item asks for a configured path; the per-server key is removed | REQ-004, REQ-006; AC-4, AC-6 | Line 28; `reject_removed_keys(d, ("audit_log_path",), ...)` in `scripts/mcp_servers/git/git_models.py` line 174, `scripts/mcp_servers/github/github_models_config.py` line 101, `scripts/mcp_servers/shell/shell_models.py` line 255 (checked in Step 3) | N/A: documentation-only | Verified |
| `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | Reference the contract owner for the restated field-table passages | Three passages restate meanings the event contract table owns | REQ-005, REQ-006; AC-5, AC-6 | Field table rows at lines 53-55; contract table in `docs/41_db/db_10_audit_store.md` lines 56-100 (checked in Step 3) | N/A: documentation-only | Verified |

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
| `docs/41_db/db_10_audit_store.md` | Owns the event contract, the destination, and the normalization map the rewritten statements cite | REQ-001, REQ-002, REQ-005 |
| `docs/22_mcp/mcp_06_05_reading-audit-logs.md` | States the current destination and what an application log is | REQ-003 |
| `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` | "Audit Boundary And Query Delegation" and the refusal of an audit-required operation, cited by the checklist item | REQ-004 |
| `scripts/agent/tool_audit.py` | `audit_tool_exec()` appends a `tool_exec` event through the client | REQ-001, REQ-002 |
| `scripts/mcp_servers/github/github_server.py` | Builds `github-mcp.log` as the application log | REQ-003 |
| `scripts/mcp_servers/audit.py` | The MCP-side consumer surface that appends through the client | REQ-003, REQ-005 |

## Acceptance Criteria
- `AC-1` (REQ-001): Step 5 of the success path names the audit client, the store, and `request_id`, and cites the shape owner.
- `AC-2` (REQ-002): The tracing example uses contract field names, names the store, and keeps the empty-request-identifier note; no "JSON-lines" wording remains.
- `AC-3` (REQ-003): The GitHub Audit bullet names the audit client and the store and not `github-mcp.log`; the application-log line is unchanged.
- `AC-4` (REQ-004): The checklist item checks that the audit Writer is running and reachable and cites the refusal rule; no "audit log path" wording remains.
- `AC-5` (REQ-005): The three restated passages reference the contract owner; every other row and every column of the field table is unchanged.
- `AC-6` (REQ-006): One search of `docs/22_mcp/` for "JSON-lines", an audit record written "to" a log file, and a per-server audit path finds only the intentionally kept hits, and `uv run python tools/run_validation_gates.py`, `uv run python tools/check_docs_content_policy.py --strict`, and `uv run python tools/check_docs_consistency.py --domain mcp` pass.

## Tests
- `REQ-001` to `REQ-005`: read each rewritten passage against `docs/41_db/db_10_audit_store.md`, `scripts/agent/tool_audit.py`, and `scripts/mcp_servers/audit.py`.
- `REQ-006`: the search of AC-6 with its commands and exit codes, and the documentation gates.

## Documentation Impact
`docs/*.md` must be updated: the five documents named in `Implementation Target Files` (REQ-001 to REQ-005), located through `docs/00_index.md` "Document References by Task". State intent, boundaries, and failure behavior only, per the docs content policy: no code or config inventories and no change history; do not record the maintainer decision or its date.

## Assumptions
- The checklist item's current form is the Writer reachability and store availability check, because an audit-required operation is refused when the Writer cannot be reached (`docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md`, `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` Unavailable state row). Falsifiable by a reviewer naming a different operator check.
- The field table classification of the Background holds for the rows as they are at implementation time; a row another Plan edits is not reclassified here.
- Overlap judgment (Step 8b), compatible: `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` is also targeted by the audit outage evidence Plan (audout001, the write-outcome table row, with its text already in master) and the audit-backed reconciler Plan (audout002, one sentence on `not_reconcilable` and the reconciler). This Plan edits only the field-table passages; each edit is written against the file as it is at implementation time.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether documents outside `docs/22_mcp/` repeat the stale wording | A search over `docs/` was not run | One `rg` over `docs/` at implementation; report any hit as a follow-up Issue, do not edit | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/22_mcp/mcp_03_03_transport-and-health.md` | Modify | Low: documentation | 7 | High (100% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md` | Modify | Low: documentation | 5 | High (100% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_04_01_web-search-file-read-github.md` | Modify | Low: documentation | 12 | High (100% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_06_13_pre-production-fail-open-checklist.md` | Modify | Low: documentation | 5 | High (100% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | Modify | Low: documentation | 19 | High (100% single author) | not applicable (rsynced) |

## Design
- **Field table approach.** Alternatives: remove the restating rows (rejected: loses the consumer-specific constraint inside them), restructure the table (rejected: other documents cite its columns), or replace only the restated meaning with a reference to the contract owner and keep the consumer-specific clause (chosen).
- **Checklist item.** Alternative: delete the item (rejected: the checklist should still cover the audit dependency); it becomes the Writer reachability check.
- **Consumer scan**: not applicable (documentation only).
- **Predictable fallout check**: documentation size — `mcp_02_03_audit-logging-and-errors.md` is 31285 B and shrinks; the other four documents change by a few lines (`mcp_03_03` 10051 B, `mcp_03_04` 9059 B, `mcp_04_01` 19950 B, `mcp_06_13` 6792 B); the documentation checker verifies sizes. Pinned counts, tool inventory, skill sizes, and generated blocks: not affected; run `tools/generate_reference_table.py --check` at the end. No other document cites a line of these passages by number (`rg` of the passages found only document-level links to `mcp_06_13`).
- **Validation quality baseline** (Step 5): `N/A: no Python target`. `check_docs_content_policy.py --strict` and `check_docs_consistency.py --domain mcp` pass at HEAD, so any failure after the change is caused by it.

## Implementation steps
Each step description MUST cite the exact file path(s) it touches by referencing rows
of `Implementation Target Files` above — do not restate file-level detail
independently of that frozen table. Write each cited path in backticks. A step is a top-level numbered item (a Phase); its
checklist items are sub-tasks, and the Execution Status table has one row per step.
Cite rows of `Implementation Target Files` in 1-indexed row order; the step sequence MUST
match the table's row order.

1. **Phase 1: Correct the stale destination statements**
   - [ ] Correct step 5 in `docs/22_mcp/mcp_03_03_transport-and-health.md` (REQ-001)
   - [ ] Replace the example in `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md` (REQ-002)
   - [ ] Correct the GitHub Audit bullet in `docs/22_mcp/mcp_04_01_web-search-file-read-github.md` (REQ-003)
   - [ ] Replace the audit log path item in `docs/22_mcp/mcp_06_13_pre-production-fail-open-checklist.md` (REQ-004)
2. **Phase 2: Reference the contract owner in the field table**
   - [ ] Edit the three restated passages in `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` after re-reading the file (REQ-005)
3. **Phase 3: Verification**
   - [ ] Run the search of AC-6 and the documentation gates; a documentation change needs no deploy step because `docs/` is synchronized by the deployment script (REQ-006; all rows)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| The five documents | Documentation checks | `uv run python tools/check_docs_content_policy.py --strict`, `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_consistency.py --domain mcp` | Each exits 0 |
| `docs/22_mcp/` | Search | `rg -n -i "json-lines\|github-mcp\.log\|audit log path" docs/22_mcp` | Only the intentionally kept hits remain |
| Generated blocks | Checker | `uv run python tools/generate_reference_table.py --check` | No drift |
| All changed files | Full sequence | `uv run python tools/run_validation_gates.py` | Gates pass |

## Risks
- **Risk**: The field table edit collides with the audout001 or audout002 edits to the same file → **Mitigation**: edit only the three passages, re-read the file first, and keep the edit to different lines.
- **Risk**: Replacing a restated passage drops a consumer-specific constraint → **Mitigation**: keep every consumer-specific clause and every column; compare the row with the contract table before editing.
- **Risk**: The rewritten checklist item names a check that does not match the operator's actual procedure → **Mitigation**: the item cites the refusal rule it relies on; the maintainer reviews it (Assumptions).
- **Risk**: Other documents repeat the stale wording → **Mitigation**: UNK-01 reports them as a follow-up Issue without editing.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. Default rows for a freshly generated Plan (replace
with the Plan's actual steps once Implementation steps are broken down):

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Correct the four stale destination statements (`docs/22_mcp/mcp_03_03_transport-and-health.md`, `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md`, `docs/22_mcp/mcp_04_01_web-search-file-read-github.md`, `docs/22_mcp/mcp_06_13_pre-production-fail-open-checklist.md`) | Completed | — | 20261213-133644 | procedure documents generated |
| 2 | Reference the contract owner in the field table (`docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`) | Completed | — | 20261213-133644 | procedure document generated |
| 3 | Search and documentation gates | Completed | — | 20261213-133655 | AC-6 search and documentation gates run at implementation. Within docs/22_mcp only the intentionally kept application-log line in mcp_04_01 remains. Search over all docs/ (UNK-01) reports hits outside the plan scope, recorded as follow-up Issues rather than edits: docs/24_eventbus/eventbus_08_reference_api.md lines 58-60 describe eventbus audit records as JSON-lines output while scripts/eventbus/audit.py writes an application log line; docs/23_agent line 53 states there is no Agent-side audit log path and docs/21_rag/rag_05_03 describes application-log JSON-lines entries, both consistent. Documentation-only batch: no deploy step needed, docs/ is rsynced by the deployment script |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261213-014353_01_docs_22_mcp_mcp_03_03_transport-and-health.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261213-014353_02_docs_22_mcp_mcp_03_04_tool-call-tracing-and-lifecycle.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261213-014353_03_docs_22_mcp_mcp_04_01_web-search-file-read-github.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261213-014353_04_docs_22_mcp_mcp_06_13_pre-production-fail-open-checklist.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261213-014353_05_docs_22_mcp_mcp_02_03_audit-logging-and-errors.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261211-103016_mcpdocs001_stale-mcp-audit-statements.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261212-183213
- **Evidence revision**: ff365013181b75e8f958d3f8d9fb21706ecf6a28
- **Related target files**: `docs/22_mcp/mcp_03_03_transport-and-health.md`, `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md`, `docs/22_mcp/mcp_04_01_web-search-file-read-github.md`, `docs/22_mcp/mcp_06_13_pre-production-fail-open-checklist.md`, `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes; docs/22_mcp/mcp_03_03_transport-and-health.md line 118 (Step 3) | `docs/22_mcp/mcp_03_03_transport-and-health.md` | 1 | AC-1, AC-6 | N/A | Confirmed by repository evidence |
| REQ-006 | Issue Acceptance Criteria (Step 2) | `docs/22_mcp/mcp_03_03_transport-and-health.md` | 1 | AC-1, AC-6 | N/A | Explicit in issue |
| REQ-002 | Issue Required Changes; docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md lines 35-37 (Step 3) | `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md` | 1 | AC-2, AC-6 | N/A | Confirmed by repository evidence |
| REQ-006 | Issue Acceptance Criteria (Step 2) | `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md` | 1 | AC-2, AC-6 | N/A | Explicit in issue |
| REQ-003 | Issue Required Changes; docs/22_mcp/mcp_04_01_web-search-file-read-github.md line 122 (Step 3) | `docs/22_mcp/mcp_04_01_web-search-file-read-github.md` | 1 | AC-3, AC-6 | N/A | Confirmed by repository evidence |
| REQ-006 | Issue Acceptance Criteria (Step 2) | `docs/22_mcp/mcp_04_01_web-search-file-read-github.md` | 1 | AC-3, AC-6 | N/A | Explicit in issue |
| REQ-004 | Issue Acceptance Criteria; docs/22_mcp/mcp_06_13_pre-production-fail-open-checklist.md line 28 (Step 3) | `docs/22_mcp/mcp_06_13_pre-production-fail-open-checklist.md` | 1 | AC-4, AC-6 | N/A | Derived from confirmed evidence |
| REQ-006 | Issue Acceptance Criteria (Step 2) | `docs/22_mcp/mcp_06_13_pre-production-fail-open-checklist.md` | 1 | AC-4, AC-6 | N/A | Explicit in issue |
| REQ-005 | Issue Required Changes; docs/22_mcp/mcp_02_03_audit-logging-and-errors.md lines 53-55 (Step 3) | `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | 2 | AC-5, AC-6 | N/A | Derived from confirmed evidence |
| REQ-006 | Issue Acceptance Criteria (Step 2) | `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | 2 | AC-5, AC-6 | N/A | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261213-014353 -->
