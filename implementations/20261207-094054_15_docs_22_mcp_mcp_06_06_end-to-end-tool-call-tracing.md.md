## Goal
Replace the `jq` and `grep` instructions over the retired audit log file and the per-server log statement in the end-to-end tracing document with the contract-record model (REQ-001). Documentation-only.

## Scope
**Release unit**: N/A: not part of a release unit
One document: four places that name the retired agent audit file and one paragraph on per-server audit logs.

## Assumptions
- The contract-record model: every audit record is a contract event appended through the single client entry point to one store, owned by the Audit Writer (ADR-018); the Writer process is not implemented yet (SHARED-009) and the audit query interface is tracked by NC-004. No file command can read the store today, so the replacement states the identifiers to join on and points to the document that owns the record shape; it MUST NOT invent a query command.
- Names of retired files are written without backticks in this document so the stale-reference checker does not read them as live path references.
- The Frozen intent-before-dispatch Plan (id `auditsql004`) edited this document (the correlation key of intent and completion records) and its procedure is Completed; re-read the file and keep those edits.
- The correlation keys are already described in `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` (Approval correlation); this document points to it instead of restating them.

## Design decisions
- Point to `mcp_02_03` for the record shape and correlation keys; keep only the tracing steps that remain true (identifiers, the order of events).
- Keep the GitHub statement that a write record carries the bound call identifiers (`build_write_audit_fields()` in `scripts/shared/write_outcome.py`); drop only the file name.

## Alternatives considered
N/A: the Plan prescribes rewording to the contract-record model.

## Implementation
### Target file
`docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md`
### Procedure
1. Re-read the file. Step 1 of the tracing procedure (the lines that find the request id with a `jq` command over the agent audit log file): replace the command with a sentence that the Agent records the request id on its audit records and that the reading interface for the store is not available yet (tracked by NC-004), pointing to `mcp_02_03`.
2. The cross-layer correlation paragraph: replace the statement that per-server audit logs lack correlation fields and the GitHub exception with the contract-record statement (every record carries the correlation fields) and keep the `build_write_audit_fields()` sentence about the GitHub call identifiers.
3. The error type distinction (the `transport` versus `tool` filter command over the retired file): keep the definition of the two values, drop the filter command.
4. The dedup section (the `dedup_unreplayable` filter command at the end): keep the explanation of the values, drop the filter command.
5. Re-read the sections around each edit and keep links valid.

### Method
Edit only the five places above; do not restructure the document.

### Details
- A search for the retired agent audit file name, `jq` over it and `grep` over it must return no match afterwards.
- The three error-code explanations stay as definitions of values, which the closed vocabulary owns (`scripts/audit_store/events.py`).

## Compatibility considerations
N/A: prose only; no front matter, link target or contract changes.

## Security considerations
N/A: documentation text only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_consistency.py --domain mcp`, `uv run python tools/check_docs_structure.py docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md`.
- `rg -n -i -e "audit\.log" -e "audit logs" -e "jq " docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md` returns no match for a retired file or command.
- `git add -N` any new file, then `uv run python tools/run_validation_gates.py`; `git diff` shows only the five places changed.

## Completion criteria
- The document names no retired audit file and gives no file command over one (REQ-001).
- It invents no query command and points to the document that owns the record shape (REQ-001).
- Only the named places changed and the docs checkers pass (REQ-001).

## Out of Scope
- `docs/22_mcp/mcp_06_05_reading-audit-logs.md` (the legacy cutover Issue).
- Adding a query interface description (tracked by NC-004).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — |  |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` | Pending | — | — |  |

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
- **Requirement ID**: REQ-001 (reword the tracing procedure to the contract-record model)
- **Source issue**: `issues/20261206-103411_auditsql003followup_recorded-follow-up-findings.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-093229_auditsql003followup_recorded-follow-up-findings.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-094054
- **Related target files**: `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md`
