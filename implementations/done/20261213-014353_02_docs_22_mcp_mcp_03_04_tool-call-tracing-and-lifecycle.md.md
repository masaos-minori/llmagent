## Goal
- Replace the JSON-lines log example with a description in contract field names that names the audit store, and keep
  the note about the empty request identifier (REQ-002, REQ-006; AC-2, AC-6).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: step 6 of the failure-path trace, lines 35-37, in
  `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md`.
- Out of scope: steps 1 to 5 and 7 of the trace, the tracing and lifecycle sections, and the success-path example in
  `docs/22_mcp/mcp_03_03_transport-and-health.md` (row 1).

## Assumptions
- The retired names map to contract fields in the normalization map of `docs/41_db/db_10_audit_store.md`: `event` to
  `event_type`, `ts` to `occurred_at`, `mcp_request_id` to `request_id`, and `error_type` to `error_code`, so the
  rewritten step uses only contract names.
- `task_id` stays a contract field, so the example keeps it as the workflow task identifier.
- The trace's line shape (one line for the record, one line for the note) stays, so the example reads as the same
  trace step in the same document voice.

## Design decisions
- Describe the record instead of showing a serialized object: the shape is owned by the event contract table, and the
  plan's approach is to reference owners rather than restate them.

## Alternatives considered
- Showing the record as a contract-name JSON object: rejected, that keeps a serialized-record form in a chapter that is
  about tracing, and the docs content policy reads serialized record shapes as a restatement of the contract.

## Implementation
### Target file
`docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md`

### Procedure
- Replace the example line at line 36 with a sentence in contract field names: the audit store receives one
  `tool_exec` event with the call's `task_id`, an empty `request_id`, `outcome` `error`, and the `error_code` for the
  transport failure, appended through the audit client.
- Keep the note line (line 37) as the reason `request_id` is empty: no response was received, so the server's request
  identifier does not exist.
- Remove the words "audit log (JSON-lines)" and the retired names `event`, `ts`, and `mcp_request_id`.
- Keep step 6 as a numbered step of the trace and change nothing else in the trace.

### Method
- Name the destination as the audit store, the same wording row 1 uses, so both examples of the trace agree.

### Details
- Document size 9059 B; the replacement line is about the same length as the line it replaces.

## Compatibility considerations
- AC-6's search over `docs/22_mcp/` for "JSON-lines" must report no hit in this document after the change.
- The `related:` front matter needs no change: `mcp_03_03` and `mcp_02_03` are already cross-referenced.

## Security considerations
- N/A: documentation-only change.

## Rollback considerations
- Revert the commit; a revert reintroduces the retired names, which AC-6 fails.

## Validation plan
- `uv run python tools/check_docs_content_policy.py --strict`, `uv run python tools/check_docs_quality.py`,
  `uv run python tools/check_docs_consistency.py --domain mcp`
- `rg -n -i "json-lines|github-mcp\.log|audit log path" docs/22_mcp` reports only the intentionally kept hits
- `uv run python tools/generate_reference_table.py --check`
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- The example uses contract field names, names the audit store, keeps the empty-`request_id` note, and no "JSON-lines"
  wording remains.

## Out of Scope
- The health-state derivation shown earlier in the same trace.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace the example lines 35-37 with the contract-name description | Completed | — | 20261213-133056 | Files: docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md; structure and stale checks clean; freshness: docs/41_db/db_10_audit_store.md changed since the plan revision, map re-verified (event->event_type, ts->occurred_at, mcp_request_id->request_id, error_type->error_code, task_linkage->task_id); step 6 rewritten to contract names inside the trace code block, retired names and JSON-lines wording removed, note line reworded to request_id, step 6 heading unchanged |
| 2 | Run the documentation checkers and the AC-6 search | Completed | — | 20261213-133056 | checkers pass, no hit for this document in the AC-6 search; outcome error verified against derive_audit_outcome in scripts/shared/error_codes.py (transport is in neither closed stage set, so the rule falls to the failed branch and is_error true gives error). Remaining search hits are owned by procedures 03 and 04. Steps 5-6 N/A: this procedure is the documentation row itself |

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
- **Requirement ID**: `REQ-002` (the contract-name description of the audit record), `REQ-006` (no JSON-lines statement remains)
- **Source issue**: issues/20261211-103016_mcpdocs001_stale-mcp-audit-statements.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261212-183213_mcpdocs001_stale-mcp-audit-statements.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-014353
- **Related target files**: `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md`
