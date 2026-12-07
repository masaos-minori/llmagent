## Goal
Reword the statement that each MCP server emits one JSON-lines audit record per call, with its stale field list, to the contract-record model (REQ-001). Documentation-only.

## Scope
**Release unit**: N/A: not part of a release unit
One paragraph of one document.

## Assumptions
- The contract-record model: every audit record is a contract event appended through the single client entry point to one store, owned by the Audit Writer (ADR-018); the Writer process is not implemented yet (SHARED-009) and the audit query interface is tracked by NC-004.
- The paragraph lists field names from the retired record shape and points to `mcp_02_03` for the definitions; the replacement keeps the pointer and drops the stale list instead of restating the contract (`skills/DESIGN.md` "Avoid implementation-reference duplication").
- Names of retired files are written without backticks in this document so the stale-reference checker does not read them as live path references.

## Design decisions
- Keep the statement that a record carries a server-specific target rather than the full tool arguments, which still holds (`docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` describes the redacted target).

## Alternatives considered
N/A: the Plan prescribes rewording to the contract-record model.

## Implementation
### Target file
`docs/91_security/security_02_high-risk-tool-common-policy.md`
### Procedure
1. Replace each MCP server emits one JSON-lines audit record per tool call with one contract audit record per call, appended through the client.
2. Drop the parenthetical field list; keep the pointer to `mcp_02_03_audit-logging-and-errors.md` Audit Log Format as the owner of the record shape.
3. Keep the sentence about the server-specific target; check it against the target column of `mcp_02_03` (repository slug, truncated command or query hash) and correct the examples only if they differ.

### Method
Edit the one paragraph; the lead-in sentence above it and the source line below stay.

### Details
- The lead-in sentence says high-risk executions emit audit log entries with the following fields; if no list follows after the edit, reword it to point to the owner document.
- Correction (adversarial verification): `check_docs_consistency.py` requires `--domain` and `security` is not one of its domains; it was run with `--domain shared`, the domain this document's claims fall under. Quality, structure and content-policy gates run through `run_validation_gates.py`.
- Finding: the section heading is still `## Audit fields` while the paragraph now names no fields. Renaming the heading is outside this row; the paragraph points to the owner document instead.

## Compatibility considerations
N/A: prose only; no front matter, link target or contract changes.

## Security considerations
N/A: documentation text only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_consistency.py`, `uv run python tools/check_docs_structure.py docs/91_security/security_02_high-risk-tool-common-policy.md`.
- `rg -n -i "json-lines" docs/91_security/security_02_high-risk-tool-common-policy.md` returns no match for audit records.
- `git add -N` any new file, then `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The paragraph states contract records appended through the client and keeps no stale field list (REQ-001).
- Only that paragraph (and its lead-in, if needed) changed and the docs checkers pass (REQ-001).

## Out of Scope
- Any change to `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`, which owns the record shape.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | 20261207-105206 | Stale check clean; freshness: source issue archived in issues/done/ (archival move only, unrecorded=0). Verified before editing: the listed names are the retired shape, and the target examples were checked against the target_id row of mcp_02_03, so truncated query was corrected to a query or pattern hash plus the root-relative identifier. Lead-in reworded because no list follows. Corrections recorded in Details. |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` | Completed | — | 20261207-105206 | check_docs_quality: no findings; check_docs_content_policy: no issues; check_docs_consistency --domain shared: no issues (security is not a consistency domain); check_docs_structure: all checks passed. rg for json-lines: no match. git diff shows only the named paragraph and its lead-in. Gates pass except generate_reference_table_check pending drift (Plan row 20). |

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
- **Requirement ID**: REQ-001 (reword the per-call audit record statement to the contract-record model)
- **Source issue**: `issues/20261206-103411_auditsql003followup_recorded-follow-up-findings.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-093229_auditsql003followup_recorded-follow-up-findings.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-094054
- **Related target files**: `docs/91_security/security_02_high-risk-tool-common-policy.md`
