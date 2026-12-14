## Goal
- Name the stored call identity by its contract field `request_id` in the correlation paragraph of `docs/22_mcp/mcp_03_03_transport-and-health.md` and cite the record-shape owner at the rewritten passage (`REQ-001`: correlation paragraph names `request_id`; `REQ-008`: cite the owner, do not restate the map).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Re-read the file immediately before editing: the sibling Plans doc002 and doc003 edit other passages of the same chapters (Plan Assumptions), and the Plan's sequencing note says to run AC-1's chapter-wide search after those Plans' edits.
- Baseline measured 2026-12-14: `rg -n "mcp_request_id" docs/` hits 6 files — the four doc001 targets (one hit in this file at line 110), `docs/41_db/db_10_audit_store.md` (the map), and `docs/23_agent/agent_13_reference-api-generated.md` (generated). AC-1 expects only the latter two after all four procedures run.
- `source` in the same sentence is a live identifier name and stays untouched.

## Design decisions
- Rewrite only the final sentence of the correlation paragraph (line 110); the paragraph's existing `[mcp_02_01](mcp_02_01_endpoints-and-transport.md#correlation-keys)` link and the example's step 5 (line 120, already names `request_id`) stay as they are.
- Cite the record-shape owner inline in the rewritten sentence, in the relative-link form the document already uses (Plan `REQ-008`).

## Alternatives considered
N/A: wording is fixed by the Plan's contract-name rule; the map owner (`docs/41_db/db_10_audit_store.md`) is the alternative citation target but the document already links `mcp_02_03` for the record shape at step 5.

## Implementation
### Target file
`docs/22_mcp/mcp_03_03_transport-and-health.md`

### Procedure
- In the `## End-to-End Tool Call Tracing` section, rewrite the last sentence of the correlation paragraph (line 110): replace "The Agent audit record stores the server request id as `mcp_request_id`." with a sentence naming `request_id` and linking the record-shape owner.

### Method
- One Edit of one sentence. Recommended text: "The Agent audit record stores the server request id as `request_id` (record shape: [mcp_02_03](mcp_02_03_audit-logging-and-errors.md))."

### Details
- Current line 110 (anchor): "Correlation keys (`X-Session-Id`, `X-Request-Id`, `server_key`, `tool_name`) are defined in [mcp_02_01](mcp_02_01_endpoints-and-transport.md#correlation-keys). ... The Agent audit record stores the server request id as `mcp_request_id`."
- Do not touch step 5 of the example, which is at line 118 rather than line 120 as the Plan wrote it. It already names the contract field and links the record-shape owner, so the rewrite makes the paragraph consistent with it (AC-2).
- Verification results for this cycle, measured before the edit. Line 110 read as recorded in the Anchor at head 17ffba811. The search over docs/ hit six files, the four target documents plus the map and the generated reference, which matches the baseline in Assumptions.
- Verification results after the edit. The sentence at line 110 now names the contract field and cites the record-shape owner in the existing link form, and the search over docs/ no longer hits this file. Line 118 and the rest of the file are untouched.

## Compatibility considerations
- `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` line 95 (re-verified 2026-12-14) still states the record stores the value as `error_code`; this edit aligns the identity name with the same owner document.

## Security considerations
N/A: documentation-only wording change.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `rg -n "mcp_request_id" docs/22_mcp/mcp_03_03_transport-and-health.md` — no hit (AC-1, Validation plan row 1); the paragraph and step 5 both name `request_id` (AC-2).
- `rg -n "mcp_request_id" docs/` — hits only in `docs/41_db/db_10_audit_store.md` and `docs/23_agent/agent_13_reference-api-generated.md`, once the other three doc001 procedures have run (AC-1).
- `rg -n "\`event\`.*\`event_type\`|\`ts\`.*\`occurred_at\`|\`task_linkage\`.*\`task_id\`" docs/22_mcp/` — no hit (AC-7, no map copy).
- `uv run python tools/check_docs_content_policy.py --strict`, `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_consistency.py --domain mcp`, `uv run python tools/generate_reference_table.py --check`, `uv run python tools/run_validation_gates.py` — all exit 0 (AC-8).
- `git diff --stat` lists only the four doc001 target documents (AC-9).

## Completion criteria
- The correlation paragraph names `request_id` and cites the record-shape owner in the existing link form; the file contains no `mcp_request_id` occurrence; the example and the rest of the file are untouched.

## Out of Scope
- The example steps, the failure-path link to `mcp_03_04`, and every other passage of the file; the `error_type` rows naming result-object fields (Plan Out-of-Scope); `mcp_04_01` audit-layer wording (doc002) and EventBus audit wording (doc003).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the correlation-paragraph sentence per Procedure/Method/Details | Completed | 20261214-142000 | 20261214-142000 | one sentence, line 110 Sentence at line 110 rewritten to name the contract field and cite the record-shape owner in the existing link form. The Plan step-5 line number is corrected to 118 in Details. |
| 2 | Run the searches and documentation gates in the Validation plan | Completed | 20261214-142000 | 20261214-142000 | docs-only row: no test changes (the Plan adds none) Searches and documentation gates exit 0. The file no longer holds the retired name, and the remaining docs hits are the map, the generated reference, and the three sibling targets still pending. |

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
- **Requirement ID**: `REQ-001` (correlation paragraph names `request_id`), `REQ-008` (cite the owner, no map copy)
- **Source issue**: `issues/done/20261213-134833_doc001_mcp-request-id-normalized.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261213-213506_doc001_mcp-request-id-normalized.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261214-080149
- **Related target files**: `docs/22_mcp/mcp_03_03_transport-and-health.md`
