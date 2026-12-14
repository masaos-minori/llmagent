## Goal
- State every correlation field of `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md` by its contract name, drop the rename parenthetical, name the hashed logical call key where the document describes a join, restate the additional-fields table as `details_json` keys, and rebuild the worked example line from the contract names (`REQ-003`: no rename parenthetical; `REQ-004`: contract join fields, no raw key as a record field; `REQ-005`: rebuilt example; `REQ-006`: `details_json` keys; `REQ-008`: cite owners, no map copy).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Re-read the file immediately before editing: the sibling Plans doc002 and doc003 edit other passages of the same chapters (Plan Assumptions).
- Plan `UNK-02` (recommended, proceeded per memo2's owner-confirmation policy): restate `execution_snapshot_json` and `dedup_state` as `details_json` keys, because `docs/41_db/db_10_audit_store.md` makes `details_json` the only unstructured field.
- Plan `UNK-03` (recommended): the rebuilt example keeps one line with `details_json` nested, so the shape stays readable and contract-accurate.
- "Keeping the example's values" cannot keep the raw uuid7 value: the contract stores only `idempotency_key_hash`, so the example shows a hash value in that column and the raw uuid7 stays owned by `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md`. The `is_error` value of the current example is dropped: it names the result object, not a record field (AC-4).
- Baseline measured 2026-12-14: this file holds 3 `mcp_request_id` occurrences (lines 17, 44, 93), and the raw `idempotency_key` appears as a record field at lines 27, 41-45.

## Design decisions
- Name only the record's own fields (`request_id`, `tool_name`, `event_type`, `occurred_at`, `error_code`, `idempotency_key_hash`, `operation_id`); the transport header `X-Idempotency-Key`, the dedup store's raw key, and the result-object names stay (Plan Design "Field-name ownership").
- Cite owners by relative link only (Plan Design, Risk mitigation): `[mcp_02_03](./mcp_02_03_audit-logging-and-errors.md)` for the record shape, `[db_09](../41_db/db_09_mcp_dedup_and_execution_snapshot.md)` for the raw key's storage, in the form this document already uses (its closing citation of `db_09` and `mcp_03_03`).

## Alternatives considered
N/A: the Plan fixes the field-name ownership; the rejected alternatives (restating the map rows, or dropping the detail keys from the example) are recorded in the Plan's Risks as mitigated by `AC-6` and `AC-7`.

## Implementation
### Target file
`docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md`

### Procedure
- Edit four passages: step 1 of the numbered trace (line 17); the GitHub join sentence (line 27); the additional-fields lead-in and table (lines 33-40) plus the `idempotency_key` paragraph (lines 41-45); the worked example line (line 93).

### Method
- Four Edits, one per passage; no heading or fence changes. Keep one line per sentence and one line per example, matching the file's current style (Plan Implementation Intent).

### Details
- Step 1 (line 17, REQ-003): replace "The Agent records the call identity as `request_id` (the contract field renamed from `mcp_request_id`) on its audit records." with "The Agent records the call identity as `request_id` on its audit records." The rest of the step (the `mcp_06_05` and `mcp_02_03` links) stays.
- GitHub join sentence (line 27, REQ-004, REQ-005 review): replace the closing "so a GitHub record can be joined to the Agent-side record on `call` (`idempotency_key`)" with "so a GitHub record can be joined to the Agent-side record on `call`, which the contract names `operation_id` and this document's join passages below name by its hashed key ([mcp_02_03](./mcp_02_03_audit-logging-and-errors.md#approval-correlation))". Keep the earlier wording of the sentence (`build_write_audit_fields()` and the `session`, `request`, `call` fields).
- Additional-fields lead-in (line 33, REQ-006): replace "Every agent-side `tool_exec` record carries two additional fields:" with "The `details_json` of the agent-side `tool_exec` record carries two allow-listed keys:" and rename the table's first column header `Field` to `details_json key` (the two rows and their content columns are otherwise unchanged).
- Raw-key paragraph (lines 41-45, REQ-004): replace the paragraph with:

  The call is dispatched under the uuid7 logical call id generated once at tool-call preparation
  (`tool_runner._logical_call_id`), the same value the transport carries as `X-Idempotency-Key`. The
  audit record carries the hashed key as `idempotency_key_hash`, never the raw value; the durable
  store that keys on the raw id is [db_09](../41_db/db_09_mcp_dedup_and_execution_snapshot.md). To
  follow one call, join on `request_id` and `idempotency_key_hash` as described at the top of this
  document.

- Worked example line (line 93, REQ-005, REQ-006): rebuild the single line inside the ``` text fence from the contract names, keeping the example's purpose and its values:

  {"event_type":"tool_exec","tool_name":"write_file","error_code":"","request_id":"req-000000000000","idempotency_key_hash":"7f3a9c1e8b52d604","details_json":"{\"dedup_state\":\"duplicate_hit\",\"execution_snapshot_json\":\"{\\\"config_hash\\\":\\\"…\\\",\\\"deployed_rev\\\":\\\"…\\\",\\\"git_sha\\\":\\\"…\\\",\\\"schema_versions\\\":{…}}\"}","occurred_at":1761900000.0}

- Keep the "Example line (synthetic values) — a replayed completed hit served from the durable store:" lead-in (line 91) and every other passage, including the passages at lines 27-29 that already name the contract fields and `error_code`.
- Verification results for this cycle, measured before the edit at head 17ffba811. The passage anchors read as recorded except the measured positions in this file. The additional-fields lead-in is at line 35 rather than 33, the table header at line 37, the raw-key paragraph at lines 42 to 46, the example lead-in at line 90, and the example line at line 93 before the edit and at line 94 after the paragraph replacement, so the Validation plan line references shifted by one.
- Correction found during verification, applied in this cycle. The identity-fields table row at docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md:65 presented the raw key as an audit record field, which AC-4 and AC-5 forbid, while the contract names the record field as the hashed key at docs/41_db/db_10_audit_store.md:85 and scripts/audit_store/events.py:226. The row is outside the four passages the Procedure lists, so it was widened to rename that row to the hashed key and keep the raw name only as the transport header and the dedup-store key. Without this row the whole-file search in AC-2 cannot read clean.
- Verification results after the edit. The whole-file search leaves only the hashed key, the transport header, the dedup-store citation, and the dedup error value idempotency_key_reused, which is a value rather than a record field. The example line is contract-shaped with its detail keys inside details_json, and the record-shape and dedup-store owners are cited at the rewritten passages.

## Compatibility considerations
- Six documents cite this file and it carries the worked example other documents restate (Plan `Affected areas`): restate nothing in the citing documents in this cycle; the chapter-wide search in the Validation plan is the drift guard.
- The join wording must stay consistent with `docs/22_mcp/mcp_06_05_reading-audit-logs.md` (Plan Reference Files) and with the two-record join wording at lines 47-57 of this file, which already names `operation_id` and `call`.

## Security considerations
N/A: documentation-only wording change.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `rg -n "mcp_request_id" docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md` — no hit (AC-1, Validation plan row 3).
- `rg -n "\"event\"|\"ts\"|\"tool\"|mcp_request_id|idempotency_key" docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md` — the surviving hits are only `idempotency_key_hash`, the `X-Idempotency-Key` transport header, and the `db_09` citation for the raw key's storage; none presents a retired key or a raw `idempotency_key` as a record field (AC-4, AC-5).
- Read the example line against the contract table in `docs/41_db/db_10_audit_store.md` and the `tool_exec` allow-list in `scripts/audit_store/events.py`: every key is a contract field or an allow-listed `details_json` key (AC-6, Tests row 1).
- `rg -n "\`event\`.*\`event_type\`|\`ts\`.*\`occurred_at\`|\`task_linkage\`.*\`task_id\`" docs/22_mcp/` — no hit (AC-7, no map copy).
- `uv run python tools/check_docs_content_policy.py --strict`, `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_consistency.py --domain mcp`, `uv run python tools/generate_reference_table.py --check`, `uv run python tools/run_validation_gates.py` — all exit 0 (AC-8).
- `git diff --stat` lists only the four doc001 target documents (AC-9).

## Completion criteria
- The file names `request_id`, `idempotency_key_hash`, and the `details_json` keys where it describes what a record carries; step 1 carries no rename parenthetical; the example line is contract-shaped with its detail keys inside `details_json`; no `mcp_request_id` occurrence remains and the record-shape and dedup-store owners are cited at the rewritten passages.

## Out of Scope
- The `error_type` occurrences the file already classifies as the result-object name (line 29 onward); the two-record join and `phase` passages at lines 47-57; the failure-diagnosis cross-links; `mcp_04_01` and `mcp_04_04` wording (Plan `UNK-04`, follow-up only); `mcp_04_01` audit-layer wording (doc002) and EventBus audit wording (doc003).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the four passages per Procedure/Method/Details | Completed | 20261214-143400 | 20261214-143400 | lines 17, 27, 33-45, 93 Four passages edited. The identity-fields row at line 65 was also renamed to the hashed key, a widening recorded in Details because the whole-file search in AC-2 cannot read clean while a raw key is presented as a record field. |
| 2 | Run the searches and documentation gates in the Validation plan | Completed | 20261214-143400 | 20261214-143400 | docs-only row: no test changes (the Plan adds none) Searches show no retired name and no map copy. The surviving hits are the hashed key, the transport header, the dedup-store citation, and the dedup error value, which is a value not a field. Example keys match the contract table and the events allow-list, and all documentation gates exit 0. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-003` (no rename parenthetical), `REQ-004` (contract join fields, hashed key), `REQ-005` (rebuilt example), `REQ-006` (`details_json` keys), `REQ-008` (cite owners, no map copy)
- **Source issue**: `issues/done/20261213-134833_doc001_mcp-request-id-normalized.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261213-213506_doc001_mcp-request-id-normalized.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261214-080149
- **Related target files**: `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md`
