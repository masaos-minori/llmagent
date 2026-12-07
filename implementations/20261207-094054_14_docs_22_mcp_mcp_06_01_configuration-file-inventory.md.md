## Goal
Remove `server.audit_log_writable` from the file-delete line of the configuration file inventory and correct its audit destination clause (REQ-003). Documentation-only.

## Scope
**Release unit**: N/A: not part of a release unit
One bullet of one document.

## Assumptions
- The check is removed by the Phase 2 code rows; this edit is fallout of that removal and keeps the inventory true.
- Names of retired files are written without backticks in this document so the stale-reference checker does not read them as live path references.

## Design decisions
- State only what the validator checks: `server.allowed_root_protected` plus the shared base checks; say there is no audit path setting instead of saying the destination is fixed in code.

## Alternatives considered
N/A: the Plan prescribes rewording to the contract-record model.

## Implementation
### Target file
`docs/22_mcp/mcp_06_01_configuration-file-inventory.md`
### Procedure
1. In the `config/file_delete_mcp_server.toml` bullet, remove `server.audit_log_writable` from the startup posture list.
2. Replace the clause that the delete audit destination is fixed in code, not a configuration key with a statement that delete audit records go through the audit client and no audit path setting exists.

### Method
One-bullet edit; no other line changes.

### Details
- The bullet also lists `allowed_dirs` and `auth_token` as the `FileDeleteConfig` keys; they are unchanged.

## Compatibility considerations
N/A: prose only; no front matter, link target or contract changes.

## Security considerations
N/A: documentation text only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_consistency.py --domain mcp`, `uv run python tools/check_docs_structure.py docs/22_mcp/mcp_06_01_configuration-file-inventory.md`.
- `rg -n "audit_log_writable" docs/22_mcp/mcp_06_01_configuration-file-inventory.md` returns no match.
- `git add -N` any new file, then `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The inventory bullet lists no `server.audit_log_writable` and no fixed audit destination (REQ-003).
- Only that bullet changed and the docs checkers pass (REQ-003).

## Out of Scope
- The github-mcp and shell-mcp inventory lines and every other document.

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
- **Requirement ID**: REQ-003 (drop the removed delete posture check from the configuration inventory)
- **Source issue**: `issues/20261206-103411_auditsql003followup_recorded-follow-up-findings.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-093229_auditsql003followup_recorded-follow-up-findings.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-094054
- **Related target files**: `docs/22_mcp/mcp_06_01_configuration-file-inventory.md`
