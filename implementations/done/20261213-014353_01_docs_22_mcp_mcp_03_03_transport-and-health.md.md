## Goal
- Correct step 5 of the example success path so it states the audit client and the store instead of a JSON-lines
  entry, and points to the shape owner (REQ-001, REQ-006; AC-1, AC-6).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: step 5 at line 118 of `docs/22_mcp/mcp_03_03_transport-and-health.md`.
- Out of scope: steps 1 to 4 and 6 of the same example, the failure-path link to `mcp_03_04`, and the health
  derivation sections of this document.

## Assumptions
- `audit_tool_exec()` in `scripts/agent/tool_audit.py` (line 399) appends a `tool_exec` event through the audit
  client, so the rewrite states what the function does now.
- The call's correlation field is `request_id`; `mcp_request_id` is the former name in the normalization map of
  `docs/41_db/db_10_audit_store.md`, so the rewritten step uses the contract name and no former name.
- The document keeps its example form, a numbered list, and one line per step.

## Design decisions
- Reference the shape owner (`docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`) rather than restating the record
  shape, which is what the plan's field-table approach requires across the MCP chapter.

## Alternatives considered
- Naming the store owner `docs/41_db/db_10_audit_store.md` instead: rejected, the plan names `mcp_02_03` as the shape
  citation for this chapter, and the destination statement lives there.

## Implementation
### Target file
`docs/22_mcp/mcp_03_03_transport-and-health.md`

### Procedure
- Rewrite step 5 (line 118) as one line: `audit_tool_exec()` appends a `tool_exec` event through the audit client to
  the audit store, carrying the call's `request_id`, with the record shape read from
  `[mcp_02_03](mcp_02_03_audit-logging-and-errors.md)`.
- Remove the wording "JSON-lines entry" and the former name `mcp_request_id`.
- Keep the numbering and every other step unchanged.

### Method
- Present-tense behavior statement, no field-table restatement, no change history.

### Details
- Document size 10051 B; the line changes length only slightly.

## Compatibility considerations
- `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md` (row 2) is the failure-path counterpart and is rewritten
  in the same commit so the two examples agree.
- No document cites this line by number; AC-6's search over `docs/22_mcp/` is the check that no stale wording remains.

## Security considerations
- N/A: documentation-only change.

## Rollback considerations
- Revert the commit; the reverted line reintroduces the stale destination statement, so the docs gates must be re-run
  after a revert.

## Validation plan
- `uv run python tools/check_docs_content_policy.py --strict`, `uv run python tools/check_docs_quality.py`,
  `uv run python tools/check_docs_consistency.py --domain mcp`
- `rg -n -i "json-lines|github-mcp\.log|audit log path" docs/22_mcp` reports only the intentionally kept hits
- `uv run python tools/generate_reference_table.py --check`
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- Step 5 names the audit client, the store, and `request_id`, cites the shape owner, and no JSON-lines wording remains
  in this document.

## Out of Scope
- The health-state derivation and the failure-path example content.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite step 5 of the success path | Completed | — | 20261213-132945 | Files: docs/22_mcp/mcp_03_03_transport-and-health.md; structure and stale checks clean; freshness: docs/41_db/db_10_audit_store.md and docs/22_mcp/mcp_02_03 changed since the plan revision, claims re-verified against current source (tool_audit.py audit_tool_exec docstring appends through the client, normalization map line 121 maps mcp_request_id to request_id); step 5 rewritten to the audit client, the store, request_id and the shape-owner link; JSON-lines wording removed |
| 2 | Run the documentation checkers and the AC-6 search | Completed | — | 20261213-132945 | check_docs_content_policy --strict, check_docs_quality, check_docs_consistency --domain mcp, generate_reference_table --check pass; the AC-6 search reports no hit in this document, remaining hits are owned by procedures 02/03/04 and the intentionally kept application-log line; run_validation_gates pass. Finding (out of scope, not edited): line 116 still says the Agent audit record stores the server request id as mcp_request_id, which the normalization map now treats as a former name; recommend a follow-up Issue rather than an edit under this plan's scope |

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
- **Requirement ID**: `REQ-001` (step 5 states the audit client and the store), `REQ-006` (no JSON-lines statement remains)
- **Source issue**: issues/20261211-103016_mcpdocs001_stale-mcp-audit-statements.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261212-183213_mcpdocs001_stale-mcp-audit-statements.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-014353
- **Related target files**: `docs/22_mcp/mcp_03_03_transport-and-health.md`
