## Goal
- State the audit correlation fields in the four named MCP and Agent documents by the contract names the audit store actually holds, and point to the owner of the normalization map instead of restating it.

## Priority
Medium

## Scope
- **In-Scope**: the correlation-keys paragraph of `docs/22_mcp/mcp_03_03_transport-and-health.md`; the error-shape table of `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md`; the step 1 rename parenthetical, the join passages, the `tool_exec` additional-fields table, and the worked example line of `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md`; the fail-closed identity sentence of `docs/23_agent/agent_10_02_operations-and-observability-audit-and-otel.md`; the owner references those passages cite.
- **Out-of-Scope**: code parameter names in `scripts/agent/tool_audit.py` and any other module; generated reference tables, including `docs/23_agent/agent_13_reference-api-generated.md` and the reference tables under `docs/24_eventbus/`; the normalization map and the field tables in `docs/41_db/db_10_audit_store.md` and `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`; the raw idempotency key name the dedup store owns in `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md`; the live result-object field names `error_type`, `is_error`, `dedup_state`, and `execution_snapshot_json` where a document names them as `ToolCallResult`, `DispatchResult`, or `CallToolResponse` fields; the audit-layer wording of `docs/22_mcp/mcp_04_01_web-search-file-read-github.md` (doc002); the EventBus audit-output wording (doc003); change-history wording about the rename.
- **Dependencies**: `N/A: none`. Sequencing-only note: the two sibling Issues (doc002, doc003) edit other passages of the same chapters, so run the verification search of AC-1 after them to avoid reviewing a chapter another Plan is still editing. No Plan in `plans/` currently targets a file this Plan targets (Step 8b report).

## Background
`plans/done/20261212-183213_mcpdocs001_stale-mcp-audit-statements.md` corrected the audit-destination statements but scoped the retired-name occurrences out; its Unknown `UNK-01` asked for one search over `docs/` at implementation time and for any hit to be reported as a follow-up Issue rather than edited. That search produced this Issue.

Evidence read at the current revision (Step 2, Step 3):

- `docs/41_db/db_10_audit_store.md` lines 112-122 (`Documentation only`, confidence High): "Normalization map" states that legacy names are not carried alongside the contract names, and maps `event` to `event_type`, `ts` to `occurred_at`, `error_type` to `error_code`, `mcp_request_id` to `request_id`, `task_linkage` to `task_id`.
- `docs/41_db/db_10_audit_store.md` lines 60-100 (`Documentation only`, confidence High): the contract table holds `request_id`, `idempotency_key_hash` ("hash of the idempotency key, never the raw key"), `tool_name`, `operation_id`, and `details_json` ("the only unstructured field: per-`event_type` allow-listed keys only").
- `scripts/audit_store/events.py` lines 210-240 (`Explicit in code`, confidence High): `AuditEvent` carries `event_type`, `occurred_at`, `request_id`, `idempotency_key_hash`, `tool_name`, and `error_code`; the `tool_exec` entries of `DETAILS_ALLOW_LIST` (lines 171-179) list `dedup_state` and `execution_snapshot_json` as `details_json` keys.
- `scripts/agent/tool_audit.py` line 399 and its docstring (`Explicit in code`, confidence High): `audit_tool_exec()` carries `mcp_request_id` as `request_id` and `error_type` as `error_code`, and `build_event()` stamps `idempotency_key_hash` (line 195).
- `scripts/mcp_servers/audit.py` lines 155 and 210 (`Explicit in code`, confidence High): the MCP-side builder hashes the key into `idempotency_key_hash`.
- `scripts/mcp_servers/github/github_service_security.py` line 229 (`Explicit in code`, confidence High): the GitHub writer passes the logical call id into `operation_id`.

## Problem
Four documents present retired names as the fields a record carries:

- `docs/22_mcp/mcp_03_03_transport-and-health.md` line 110: "The Agent audit record stores the server request id as `mcp_request_id`." Step 5 of the example in the same document (line 120) already names `request_id`, so the document contradicts itself.
- `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md` line 54: the error-shape table's field column names `mcp_request_id`, while step 6 of the same document (line 36) names `request_id` and `error_code`.
- `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md` line 17 states the rename in a parenthetical; line 45 says "join on `mcp_request_id`"; line 93 is a worked example line keyed `event`, `tool`, `is_error`, `error_type`, `mcp_request_id`, `idempotency_key`, `dedup_state`, `execution_snapshot_json`, and `ts`.
- `docs/23_agent/agent_10_02_operations-and-observability-audit-and-otel.md` line 85 names `mcp_request_id` among the identifiers whose absence triggers the fail-closed refusal.

Step 2 verification found three further defects in the same passages, beyond the renames:

- `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md` lines 44-45 state that the record carries `idempotency_key` and that the audit line, the durable store row, and the workflow row match on that raw value. The contract carries `idempotency_key_hash`, never the raw key (`scripts/audit_store/events.py` line 226, `scripts/mcp_servers/audit.py` line 210); the raw logical call id reaches the record as `operation_id` (`scripts/mcp_servers/github/github_service_security.py` line 229). Line 27 of the same document already names the correlation field as "the hashed logical call key", so the document contradicts itself.
- `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md` lines 35-40 present `execution_snapshot_json` and `dedup_state` as additional fields of the record. In the contract they are `details_json` keys allow-listed for `tool_exec` (`scripts/audit_store/events.py` lines 171-179).
- The Issue's Acceptance criterion "a search for `mcp_request_id`, `error_type`, and `ts` over `docs/` reports hits only in the normalization-map document and in generated reference tables" is not achievable: `error_type` is a live field name of `ToolCallResult`, `DispatchResult`, and `CallToolResponse`, stated in `docs/22_mcp/mcp_02_01_endpoints-and-transport.md`, `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`, `docs/22_mcp/mcp_03_01_dispatch-and-routing.md`, `docs/22_mcp/mcp_03_03_transport-and-health.md`, `docs/22_mcp/mcp_04_01_web-search-file-read-github.md`, `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md`, `docs/22_mcp/mcp_04_04_mdq.md`, `docs/22_mcp/mcp_05_03_fail-open-fail-closed-and-risk-tiers.md`, `docs/22_mcp/mcp_06_07_mcp-failure-diagnosis.md`, `docs/40_shared/shared_03_03_runtime_and_execution-llm-and-mcp-clients.md`, and `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md`; `<ts>` also appears as a filename placeholder in `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md` and `docs/41_db/db_07_api_and_operations-recovery-and-reference.md`. `mcp_request_id` is the only retired name with no live use, so it is the only name a zero-hit search can gate. This Plan therefore scopes the mechanical search to `mcp_request_id` and reviews the ambiguous names per occurrence (AC-1, AC-4).

The consequence for a reader is a query against a field the store does not have.

## Reason for Change
The MCP chapter is internally inconsistent: some passages name the contract field and others name the former name, and the same document holds both states. The map states that former names are not carried alongside contract names, so a current specification that names them is stale. The four documents were already touched by the batch that established this rule, so leaving the passages splits one rule across two states.

## Implementation Intent
Name each field by its contract name in prose, table cells, and the worked example, and reference the owner rather than restating the map: `docs/41_db/db_10_audit_store.md` owns the normalization map and the contract table, `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` owns the record shape as the MCP documents use it. Keep the existing relative-link form those documents already use. Do not name function parameters: `skills/DESIGN.md` "Docs content policy — remove" forbids implementation-location mapping in `docs/*.md`. Keep one line per sentence and one line per example, matching each file's current style. Leave live result-object names untouched.

## Requirements
- `REQ-001`: The correlation paragraph of `docs/22_mcp/mcp_03_03_transport-and-health.md` names the stored call identity as `request_id`.
- `REQ-002`: The error-shape table of `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md` names the call identity row `request_id`, and keeps the rows that describe the result object's own field names.
- `REQ-003`: Step 1 of `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md` names `request_id` with no rename parenthetical.
- `REQ-004`: The join passages of `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md` name the correlation fields the record carries — `request_id` and the hashed logical call key — and no passage presents a raw `idempotency_key` as an audit-record field.
- `REQ-005`: The worked example line of `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md` is rebuilt from contract field names, with the per-event detail keys inside `details_json`, keeping the example's values and its purpose (a replayed completed hit served from the durable store).
- `REQ-006`: The `tool_exec` additional-fields table of `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md` names `execution_snapshot_json` and `dedup_state` as `details_json` keys (recommended wording, `UNK-02`).
- `REQ-007`: The fail-closed identity sentence of `docs/23_agent/agent_10_02_operations-and-observability-audit-and-otel.md` names the call identity as `request_id` and keeps the logical-call-id wording the dedup store owns (`UNK-01`).
- `REQ-008`: Each changed document references the owner of the map or the record shape instead of restating map rows, and no map row is copied into an MCP document.

## Implementation Target Files
**Freeze status**: Frozen (all four rows `Verified` per `rules/workflow-lifecycle.md` "Implementation Target Files Validation (Plan Freeze)"; `tools/finalize_plan.py` pre-freeze checks passed and the post-freeze overlap report lists no other `Frozen` Plan)

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/22_mcp/mcp_03_03_transport-and-health.md` | State the stored call identity by its contract name | Line 110 names `mcp_request_id` while step 5 names `request_id` | REQ-001, REQ-008; AC-1, AC-2, AC-7 | Lines 110 and 120; contract row `request_id` in `docs/41_db/db_10_audit_store.md` line 84 (checked in Step 3) | N/A: documentation-only; checkers in Validation plan | Verified |
| `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md` | Rename the identity row of the error-shape table | Line 54 names `mcp_request_id`; step 6 (line 36) names `request_id` and `error_code` | REQ-002, REQ-008; AC-1, AC-3, AC-7 | Lines 36, 53-54; `error_code` and `request_id` in `scripts/agent/tool_audit.py` docstring at line 399 (checked in Step 3) | N/A: documentation-only | Verified |
| `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md` | State the correlation fields by contract name, drop the rename parenthetical, name the hashed call key, and rebuild the worked example | Lines 17, 35-40, 44-45, 93 present retired names and non-contract field placements | REQ-003, REQ-004, REQ-005, REQ-006, REQ-008; AC-1, AC-4, AC-5, AC-6, AC-7 | Lines 17, 27, 35-40, 44-45, 93; `idempotency_key_hash` at `scripts/audit_store/events.py` line 226, `tool_exec` detail keys at lines 171-179, `operation_id=call_id` at `scripts/mcp_servers/github/github_service_security.py` line 229 (checked in Step 3) | N/A: documentation-only | Verified |
| `docs/23_agent/agent_10_02_operations-and-observability-audit-and-otel.md` | Name the call identity in the fail-closed sentence by its contract name | Line 85 names `mcp_request_id` among the record's identifiers | REQ-007, REQ-008; AC-1, AC-7 | Line 85; the fail-closed check in `scripts/agent/tool_audit.py` lines 444-452 (checked in Step 3) | N/A: documentation-only | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `docs/41_db/db_10_audit_store.md` | Owner of the normalization map and the 29-field contract table each rewritten name must match | REQ-001 to REQ-008 |
| `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | Owner of the record shape the MCP documents cite, and of the `error_type` to `error_code` statement | REQ-002, REQ-004, REQ-008 |
| `scripts/audit_store/events.py` | Source of the field names, the hashed-key rule, and the `tool_exec` `details_json` allow-list | REQ-004, REQ-005, REQ-006 |
| `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` | Owner of the raw idempotency key name the dedup store keys on, which stays unchanged | REQ-004, REQ-007 |
| `docs/22_mcp/mcp_06_05_reading-audit-logs.md` | The runbook `mcp_06_06` cites for reading records by these fields; its wording must stay consistent | REQ-004 |

## Acceptance Criteria
- `AC-1` (REQ-001, REQ-002, REQ-003, REQ-004, REQ-007): a search for `mcp_request_id` over `docs/` reports hits only in `docs/41_db/db_10_audit_store.md` (the map) and in generated reference tables, which today is `docs/23_agent/agent_13_reference-api-generated.md`.
- `AC-2` (REQ-001): `docs/22_mcp/mcp_03_03_transport-and-health.md` names the same field in its correlation paragraph and in step 5 of the example.
- `AC-3` (REQ-002): the error-shape table names `request_id` for the stored identity, and the rows that describe the result object's own names are unchanged.
- `AC-4` (REQ-003, REQ-005): no line of `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md` names `event`, `tool`, `ts`, or `mcp_request_id` as a field a record carries; each surviving `error_type` occurrence in that file is reviewed and classified as the result-object name the document already distinguishes at line 29.
- `AC-5` (REQ-004): no passage of that file states that the audit record carries a raw `idempotency_key`; the hashed key is named where a join on the call identity is described.
- `AC-6` (REQ-006): the additional-fields table names `execution_snapshot_json` and `dedup_state` as `details_json` keys of the `tool_exec` event, and the rebuilt example line keeps them inside `details_json`.
- `AC-7` (REQ-008): each of the four documents cites `docs/41_db/db_10_audit_store.md` or `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` at the rewritten passage, and no copy of the map's rows appears in `docs/22_mcp/`.
- `AC-8`: `uv run python tools/check_docs_content_policy.py --strict`, `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_consistency.py --domain mcp`, `uv run python tools/generate_reference_table.py --check`, and `uv run python tools/run_validation_gates.py` pass.
- `AC-9`: `git diff --stat` for the change lists only the four target documents; no file under `scripts/`, `tools/`, `registry/`, or a generated reference table changes.

## Tests
- `REQ-001` to `REQ-007`: read each rewritten passage against the contract table in `docs/41_db/db_10_audit_store.md` and the field names in `scripts/audit_store/events.py`; a name that is not in either is a finding.
- `REQ-008`: `AC-7`'s two searches (`mcp_request_id` over `docs/`, and the map's former-name column pairs over `docs/22_mcp/`) with their commands and hit lists recorded.
- `AC-8`: the documentation gates, including `tools/check_docs_consistency.py --domain mcp`, which is the guard against a generated table drifting from its source docstring.
- No test change: the change is documentation-only, so no behavior or test file is affected (`REQ-001` to `REQ-008`).

## Documentation Impact
`docs/*.md` must be updated: the four documents named in `Implementation Target Files`, located through `docs/00_index.md` "Document References by Task" (MCP server spec, MCP known issues, and Audit store rows). The kind of information affected is the field name a reader identifies a record by, plus the ownership reference. `docs/41_db/db_10_audit_store.md` stays the owner of the map and is not edited. No Known Issue or Needs Confirmation entry is added, and no change history is recorded.

## Assumptions
- A current specification does not state a retired name for readers of historical records; the map owner's line is the exception. Falsifiable by a reviewer naming a passage that must keep the former name.
- `error_type`, `is_error`, `dedup_state`, and `execution_snapshot_json` stay in prose where a document names them as result-object or `details_json` names, because only `mcp_request_id`, `event`, `ts`, `tool`, and `task_linkage` have no live use (Step 2 evidence in Problem).
- Retired names in generated reference tables stay as generated, per `docs/23_agent/agent_13_reference-api-generated.md`'s guard comments.
- Each document is re-read immediately before editing: the sibling Issues doc002 and doc003 edit other passages of the same chapters.
- Step 8b overlap report: no other `Frozen` Plan in `plans/` targets these four files (checked after the freeze).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether `docs/23_agent/agent_10_02_operations-and-observability-audit-and-otel.md` line 85 names the stored field or the runtime parameter | No repository statement separates the two in that sentence | Recommended: name `request_id`, because the sentence lists the identifiers the record carries; keep the logical-call-id wording, whose raw name `idempotency_key` is the dedup store's (`docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md`), and do not name the function parameter. Confirm with the owner of the Agent chapter | False |
| UNK-02 | Whether the additional-fields table of `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md` must restate `execution_snapshot_json` and `dedup_state` as `details_json` keys | No document states the classification in prose; only `scripts/audit_store/events.py` lines 171-179 hold it | Recommended: restate them as `details_json` keys, because `docs/41_db/db_10_audit_store.md` line 96 makes `details_json` the only unstructured field. Owner confirms during procedure review | False |
| UNK-03 | Whether the rebuilt example line shows `details_json` inline or omits the detail keys | No existing contract-shaped example line to copy | Recommended: one line with `details_json` nested, keeping the example's values, so the shape stays readable and contract-accurate | False |
| UNK-04 | Whether `docs/22_mcp/mcp_04_01_web-search-file-read-github.md` lines 59-62 and `docs/22_mcp/mcp_04_04_mdq.md` line 132 need the same treatment | Both name `error_type` where a record carries `error_code`, but each also names the metrics field the server records | Out of scope here: `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` line 95 already states that the record stores the value as `error_code`. Report as a follow-up Issue only if a reviewer reads those lines as record-field statements | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/22_mcp/mcp_03_03_transport-and-health.md` | Modify | Low: documentation | 7 | High (100% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md` | Modify | Low: documentation | 6 | High (100% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md` | Modify | Medium: documentation, 6 documents cite it and it carries the worked example other documents restate | 9 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_10_02_operations-and-observability-audit-and-otel.md` | Modify | Low: documentation | 5 | High (100% single author) | not applicable (rsynced) |

## Design
Path B (4 target files; documentation-only). The four Path B analyses and the validation quality baseline:

- Architecture analysis: no Python target, so the import commands of Step 3 do not apply. `rg -l -F` on each target's file name reports 14, 7, 6, and 7 documents citing them, so each edit stays local to the named passage and no document is restructured. `lint-imports` and `.importlinter` are not relevant: no module boundary changes.
- Dependency graphing: `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` and `docs/41_db/db_10_audit_store.md` are the owners the rewritten passages cite; `tools/generate_reference_table.py` builds the generated tables from manifests and docstrings, not from these documents, so no generated surface depends on the prose (checked in Step 3).
- Historical analysis: `git log --since=30.days` per target file gives the `Churn (30d)` column above; `tools/fill_affected_areas.py` reports one author for every commit in each file (`Bus Factor` High). The retired names entered these files before the batch, and `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md` has 9 commits in the window, so it is the file most likely to have drifted.
- Operational dependency inspection: `N/A` — no process, port, or database file is involved; the documents are rsynced by `deploy.sh`, so no `cp` line changes.
- Validation quality baseline: `N/A: no Python target` (`workflow.md` Step 5). No `radon`, `vulture`, `bandit`, or diff-cover run applies, and no coverage threshold is raised by this Plan.

Field-name ownership the rewrite follows: `docs/41_db/db_10_audit_store.md` owns the map and the 29-field contract; `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` owns the record shape as the MCP documents use it; `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` owns the raw idempotency key the dedup store keys on. The rewrite names the record's own fields (`request_id`, `tool_name`, `event_type`, `occurred_at`, `error_code`, `idempotency_key_hash`, `operation_id`) and leaves the other two owners' names untouched.

## Implementation steps
1. **Phase 1: MCP transport document correlation paragraph**
   - [ ] Rewrite the retired name in the correlation paragraph to the contract field and keep the existing owner links (REQ-001, REQ-008; `docs/22_mcp/mcp_03_03_transport-and-health.md`)
2. **Phase 2: MCP tracing document error-shape table**
   - [ ] Rename the identity row of the table to the contract field, leaving the result-object rows as they are (REQ-002; `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md`)
3. **Phase 3: MCP end-to-end tracing document passages**
   - [ ] Remove the rename parenthetical from step 1 (REQ-003; `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md`)
   - [ ] Rewrite the join passages to the contract correlation fields and the hashed call key (REQ-004; `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md`)
   - [ ] Restate the additional-fields table as `details_json` keys and rebuild the worked example line from the contract names (REQ-005, REQ-006; `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md`)
4. **Phase 4: Agent observability document fail-closed sentence**
   - [ ] Rewrite the identity wording to the contract name and cite the record-shape owner (REQ-007, REQ-008; `docs/23_agent/agent_10_02_operations-and-observability-audit-and-otel.md`)
5. **Phase 5: Verification**
   - [ ] Run the two searches of AC-1 and AC-7 and record their hit lists (REQ-008; `docs/22_mcp/mcp_03_03_transport-and-health.md`, `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md`, `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md`, `docs/23_agent/agent_10_02_operations-and-observability-audit-and-otel.md`)
   - [ ] Run the documentation gates of AC-8 and `tools/run_validation_gates.py`; no `scripts/` or `config/` file changes, so no deploy step applies (REQ-008; `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `docs/22_mcp/mcp_03_03_transport-and-health.md` | Documentation review | `rg -n "mcp_request_id" docs/22_mcp/mcp_03_03_transport-and-health.md` | No hit; the paragraph and step 5 name `request_id` |
| `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md` | Documentation review | `rg -n "mcp_request_id" docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md` | No hit; the table names `request_id`, the result-object rows are unchanged |
| `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md` | Documentation review against the contract table and the `tool_exec` allow-list | `rg -n "\"event\"|\"ts\"|\"tool\"|mcp_request_id|idempotency_key" docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md` | No retired key and no raw `idempotency_key` presented as a record field; the example keys are contract fields or allow-listed `details_json` keys |
| `docs/23_agent/agent_10_02_operations-and-observability-audit-and-otel.md` | Documentation review | `rg -n "mcp_request_id" docs/23_agent/agent_10_02_operations-and-observability-audit-and-otel.md` | No hit; the sentence names `request_id` |
| `docs/` (chapter-wide) | Search gate | `rg -n "mcp_request_id" docs/` | Hits only in `docs/41_db/db_10_audit_store.md` and `docs/23_agent/agent_13_reference-api-generated.md` |
| `docs/22_mcp/` | Restated-map gate | `rg -n "\`event\`.*\`event_type\`|\`ts\`.*\`occurred_at\`|\`task_linkage\`.*\`task_id\`" docs/22_mcp/` | No hit: the map rows are referenced, not copied |
| Documentation gates | Tool gate | `uv run python tools/check_docs_content_policy.py --strict`, `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_consistency.py --domain mcp`, `uv run python tools/generate_reference_table.py --check` | All exit 0, no new finding |
| Whole change | Gate | `uv run python tools/run_validation_gates.py` | Every selected gate passes |

## Risks
- **Risk**: a rewrite renames a name that is live on the result object, contradicting `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` line 95 → **Mitigation**: `AC-3` and `AC-4` classify every surviving `error_type` and `is_error` occurrence by the object it names; only the record's own fields are renamed.
- **Risk**: the rebuilt example line drops information the chapter uses to teach the replayed-hit case → **Mitigation**: `AC-5` and `AC-6` keep the example's values and purpose, moving the detail keys inside `details_json` rather than deleting them.
- **Risk**: a passage another Plan edits at the same time produces a merge conflict or a stale edit → **Mitigation**: re-read each target immediately before editing (Assumptions), and the Step 8b overlap report confirmed no other `Frozen` Plan targets these files.
- **Risk**: naming owners turns into implementation-location mapping, which `skills/DESIGN.md` forbids in `docs/*.md` → **Mitigation**: cite documents by relative link only, in the form the documents already use; `tools/check_docs_content_policy.py --strict` gates the result.
- **Risk**: the Issue's original zero-hit gate for `error_type` and `ts` is applied literally and pulls 12 unrelated documents into scope → **Mitigation**: `AC-1` scopes the mechanical gate to `mcp_request_id`, and Problem records the evidence that the wider gate is not achievable.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the correlation paragraph of `docs/22_mcp/mcp_03_03_transport-and-health.md` | In Progress | — | — |  |
| 2 | Rename the identity row in `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md` | In Progress | — | — |  |
| 3 | Rewrite the step 1, join, additional-fields, and example passages of `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md` | In Progress | — | — |  |
| 4 | Rewrite the fail-closed identity sentence of `docs/23_agent/agent_10_02_operations-and-observability-audit-and-otel.md` | In Progress | — | — |  |
| 5 | Run the searches and documentation gates of AC-1 and AC-7 to AC-9 | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261214-080149_01_docs_22_mcp_mcp_03_03_transport-and-health.md.md | 1,5 | Procedure | Pending | — | — |
| implementations/20261214-080149_02_docs_22_mcp_mcp_03_04_tool-call-tracing-and-lifecycle.md.md | 2,5 | Procedure | Pending | — | — |
| implementations/20261214-080149_03_docs_22_mcp_mcp_06_06_end-to-end-tool-call-tracing.md.md | 3,5 | Procedure | Pending | — | — |
| implementations/20261214-080149_04_docs_23_agent_agent_10_02_operations-and-observability-audit-and-otel.md.md | 4,5 | Procedure | Pending | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/done/20261213-134833_doc001_mcp-request-id-normalized.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261213-213506
- **Evidence revision**: 7e42ef3bef895ee1f5d83519c660e26752c60807
- **Related target files**: `docs/22_mcp/mcp_03_03_transport-and-health.md`, `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md`, `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md`, `docs/23_agent/agent_10_02_operations-and-observability-audit-and-otel.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Problem (mcp_03_03 line 110); Required Changes | `docs/22_mcp/mcp_03_03_transport-and-health.md` | 1, 5 | AC-1, AC-2, AC-7 | Validation plan row 1; AC-1 and AC-2 searches | Confirmed by repository evidence |
| REQ-008 | Required Changes (reference the owner instead of restating the map) | `docs/22_mcp/mcp_03_03_transport-and-health.md` | 1, 5 | AC-1, AC-2, AC-7 | Validation plan rows 6 and 7; AC-7 and AC-8 | Explicit in issue |
| REQ-002 | Problem (mcp_03_04 line 54); Required Changes | `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md` | 2, 5 | AC-1, AC-3, AC-7 | Validation plan row 2; AC-1 and AC-3 review | Confirmed by repository evidence |
| REQ-008 | Required Changes (reference the owner instead of restating the map) | `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md` | 2, 5 | AC-1, AC-3, AC-7 | Validation plan rows 6 and 7; AC-7 and AC-8 | Explicit in issue |
| REQ-003 | Problem (mcp_06_06 line 17); Required Changes | `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md` | 3, 5 | AC-1, AC-4, AC-5, AC-6, AC-7 | Validation plan row 3; AC-4 review | Confirmed by repository evidence |
| REQ-004 | Step 2 verification of mcp_06_06 lines 44-45 against scripts/audit_store/events.py line 226 | `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md` | 3, 5 | AC-1, AC-4, AC-5, AC-6, AC-7 | Validation plan row 3; AC-5 review | Derived from confirmed evidence |
| REQ-005 | Required Changes (rebuild the worked example); Problem (line 93) | `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md` | 3, 5 | AC-1, AC-4, AC-5, AC-6, AC-7 | Validation plan row 3; AC-4 review against the contract table | Derived from confirmed evidence |
| REQ-006 | Step 2 verification of mcp_06_06 lines 35-40 against scripts/audit_store/events.py lines 171-179; UNK-02 | `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md` | 3, 5 | AC-1, AC-4, AC-5, AC-6, AC-7 | Validation plan row 3; AC-6 review | Confirmed by repository evidence |
| REQ-008 | Required Changes (reference the owner instead of restating the map) | `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md` | 3, 5 | AC-1, AC-4, AC-5, AC-6, AC-7 | Validation plan rows 6 and 7; AC-7 and AC-8 | Explicit in issue |
| REQ-007 | Problem (agent_10_02 line 85); Unresolved Questions; UNK-01 | `docs/23_agent/agent_10_02_operations-and-observability-audit-and-otel.md` | 4, 5 | AC-1, AC-7 | Validation plan row 4; AC-1 search | Needs confirmation |
| REQ-008 | Required Changes (reference the owner instead of restating the map) | `docs/23_agent/agent_10_02_operations-and-observability-audit-and-otel.md` | 4, 5 | AC-1, AC-7 | Validation plan rows 6 and 7; AC-7 and AC-8 | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261214-080149 -->
