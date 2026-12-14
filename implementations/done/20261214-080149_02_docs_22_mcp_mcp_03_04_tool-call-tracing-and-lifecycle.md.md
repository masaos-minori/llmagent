## Goal
- Rename the call-identity row of the error-shape table in `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md` from `mcp_request_id` to the contract field `request_id`, keeping the result-object rows as they are (`REQ-002`: identity row names `request_id`; `REQ-008`: cite the owner at the rewritten passage).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Re-read the file immediately before editing: the sibling Plans doc002 and doc003 edit other passages of the same chapters (Plan Assumptions).
- The table (`### Difference between Tool Errors and Transport Errors in Tracing`, lines 48-56) mixes result-object names (`is_error`, `error_type`) with the stored identity; only the identity row is renamed (AC-3), the result-object rows stay (Plan Out-of-Scope: live names).
- Step 6 of the same document (line 36) already names `request_id` and `error_code`, so the rename removes the internal contradiction.

## Design decisions
- Rename only the Field cell of the identity row (line 54) to `request_id`; the two value cells ("Set (server responded)", "`\"\"` (no response received)") and every other row are untouched.

## Alternatives considered
N/A: the Plan fixes the wording; no table restructure is in scope.

## Implementation
### Target file
`docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md`

### Procedure
- In the error-shape table, replace the row `| \`mcp_request_id\` | Set (server responded) | \`""\` (no response received) |` (line 54) with the same row keyed `request_id`.

### Method
- One Edit of one table row. Add the record-shape owner citation next to the table if the surrounding prose does not already link it (AC-7): the `### Difference ...` subsection currently has no owner link, so append one sentence after the table pointing to [mcp_02_03](mcp_02_03_audit-logging-and-errors.md) for the stored record shape.

### Details
- Anchor (measured 2026-12-14): the table rows are `is_error`, `error_type`, `mcp_request_id`, `McpServerHealthRegistry`, `stat_tool_errors`, `stat_transport_errors`; only the third row changes.
- The "Note:" under step 6 (line 37: "request_id is empty because no response was received") already explains the `""` value; the row rename aligns with it.
- Verification results for this cycle, measured before the edit. Line 54 held the retired name, the six table rows read as recorded in Details, and the subsection had no record-shape owner link, so the added sentence was required by AC-7. Line 37 holds the Note that already explains the empty value.
- Verification results after the edit. Line 54 now keys the row with the contract name and the five other rows are unchanged, and the appended sentence at line 59 cites the record-shape owner. The search over this file reports no hit, and the map-copy pattern search over the chapter reports no hit.

## Compatibility considerations
- The stored-identity rename matches `docs/41_db/db_10_audit_store.md`'s contract row `request_id` and step 6 of this document; the `error_type` row keeps naming the result object's field, which `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` line 95 (re-verified) still describes as stored under `error_code`.

## Security considerations
N/A: documentation-only wording change.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `rg -n "mcp_request_id" docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md` — no hit (AC-1, Validation plan row 2).
- Read the table: the identity row names `request_id`; the `is_error`, `error_type`, `McpServerHealthRegistry`, and `stat_*` rows are unchanged (AC-3).
- `rg -n "\`event\`.*\`event_type\`|\`ts\`.*\`occurred_at\`|\`task_linkage\`.*\`task_id\`" docs/22_mcp/` — no hit (AC-7).
- `uv run python tools/check_docs_content_policy.py --strict`, `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_consistency.py --domain mcp`, `uv run python tools/generate_reference_table.py --check`, `uv run python tools/run_validation_gates.py` — all exit 0 (AC-8).
- `git diff --stat` lists only the four doc001 target documents (AC-9).

## Completion criteria
- The table's identity row is keyed `request_id` with unchanged value cells, the file contains no `mcp_request_id` occurrence, and the subsection cites the record-shape owner.

## Out of Scope
- The `is_error` and `error_type` rows (live result-object names), the lifecycle examples, and every other passage of the file; `mcp_04_01` audit-layer wording (doc002) and EventBus audit wording (doc003).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rename the identity table row and add the owner citation per Procedure/Method/Details | Completed | 20261214-142600 | 20261214-142600 | one table row (line 54) plus one link sentence Identity table row renamed to the contract name with the value cells unchanged, and one sentence citing the record-shape owner appended after the table because the subsection had no owner link. |
| 2 | Run the searches and documentation gates in the Validation plan | Completed | 20261214-142600 | 20261214-142600 | docs-only row: no test changes (the Plan adds none) Searches show no retired-name hit in this file and no map-copy pattern in the chapter. Content policy, docs quality, domain consistency, reference table, and validation gates all exit 0. |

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
- **Requirement ID**: `REQ-002` (error-shape table identity row), `REQ-008` (cite the owner, no map copy)
- **Source issue**: `issues/done/20261213-134833_doc001_mcp-request-id-normalized.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261213-213506_doc001_mcp-request-id-normalized.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261214-080149
- **Related target files**: `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md`
