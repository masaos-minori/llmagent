## Goal
Reword the two statements that describe JSON-lines audit log files with no retention to the contract-record model (REQ-001). Documentation-only.

## Scope
**Release unit**: N/A: not part of a release unit
Two bullets of one document: the audit item of the trust boundary summary and the audit log files bullet of the persisted data list.

## Assumptions
- The contract-record model: every audit record is a contract event appended through the single client entry point to one store, owned by the Audit Writer (ADR-018); the Writer process is not implemented yet (SHARED-009) and the audit query interface is tracked by NC-004.
- Names of retired files are written without backticks in this document so the stale-reference checker does not read them as live path references.
- The statement that no retention, rotation or cleanup exists stays true: nothing deletes audit rows (the retention work is a separate Issue). The reworded text states it for the store.
- The EventBus audit functions in `scripts/eventbus/audit.py` log JSON records through the standard logger and are not part of the audit store; the second bullet keeps that fact separate instead of folding it into the store statement.

## Design decisions
- State ownership and the append-only boundary (ADR-018) rather than file permissions of a file that no longer exists.
- Keep the Explicit in code evidence tags and cite `scripts/mcp_servers/audit.py` and `scripts/audit_store/client.py`.

## Alternatives considered
N/A: the Plan prescribes rewording to the contract-record model.

## Implementation
### Target file
`docs/91_security/security_01_architecture-and-trust-boundaries.md`
### Procedure
1. The audit logs item: replace JSON-lines audit log files protected by filesystem permissions with audit records appended through the client to the audit store owned by the Audit Writer; keep the statement that no retention or rotation is applied.
2. The audit log files bullet of the persisted data list: replace the JSON-lines files at the audit_log_file path with the store, drop the clause that rotation and removal are left to the operator with no logrotate configuration, keep the no retention, rotation or cleanup statement, and state separately that the EventBus audit functions log JSON records through the standard logger.
3. Leave the session diagnostics bullet that follows (it is separate from audit) except for its parenthetical that names audit log files, which says separate from the audit store.

### Method
Edit the named bullets only; keep the source line of the section.

### Details
- A search for `audit_log_file`, JSON-lines audit files and logrotate in the document must return no match for the retired model afterwards.
- The session diagnostics retention statement is a different mechanism and stays as written.

## Compatibility considerations
N/A: prose only; no front matter, link target or contract changes.

## Security considerations
N/A: documentation text only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_consistency.py`, `uv run python tools/check_docs_structure.py docs/91_security/security_01_architecture-and-trust-boundaries.md`.
- `rg -n -i -e "audit_log_file" -e "audit log files" -e "logrotate" docs/91_security/security_01_architecture-and-trust-boundaries.md` returns no match for the retired model.
- `git add -N` any new file, then `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The document describes audit evidence as store records and names no audit log file or path key (REQ-001).
- Only the named bullets changed and the docs checkers pass (REQ-001).

## Out of Scope
- Changing retention behavior or adding a retention statement for a future design.
- The EventBus audit functions themselves.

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
- **Requirement ID**: REQ-001 (reword the audit log file statements to the contract-record model)
- **Source issue**: `issues/20261206-103411_auditsql003followup_recorded-follow-up-findings.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-093229_auditsql003followup_recorded-follow-up-findings.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-094054
- **Related target files**: `docs/91_security/security_01_architecture-and-trust-boundaries.md`
