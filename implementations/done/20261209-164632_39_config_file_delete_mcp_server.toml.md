## Goal
Remove the historical removal note that names `audit_log_path` and `delete_audit.log` from the shipped File delete configuration (`REQ-005`; `Plan`: plans/20261209-131458_auditsql006_legacy-audit-removal-sync.md)

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Phase 5. Current-specification wording only. `tools/check_config_comment_length.py` still passes (lines are only deleted).

## Design decisions
- Delete the five-line comment block that begins `# NOTE: audit_log_path was removed (2026-07-13).` (lines 12 to 16 at plan time) and one adjacent blank line.

## Alternatives considered
N/A: single mechanical edit; no alternative needed (Plan D-rows record the decisions).

## Implementation
### Target file
`config/file_delete_mcp_server.toml`

### Procedure
1. Delete the comment block.

### Method
- Edit the TOML text only.

### Details
- After the edit `rg -n -i "audit_log_path|delete_audit\.log" config/file_delete_mcp_server.toml` prints nothing.

## Compatibility considerations
No parser reads comments.

## Security considerations
N/A: comment-only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_config_comment_length.py`
- `uv run pytest tests/mcp_servers/file/test_file_delete_health_posture.py -v`

## Completion criteria
- The file names neither the key nor the retired file.

## Out of Scope
The deployed copy (Plan Phase 8).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the note block | Completed | 20261210-004303 | 20261210-004303 | Closed 2026-12-10 in memo3 batch: Phase 5 landed; 586 pytest passed (file servers/repl); ruff/mypy/config-comment clean |
| 2 | Run the comment-length check and the posture test | Completed | 20261210-004303 | 20261210-004303 | Closed 2026-12-10 in memo3 batch: Phase 5 landed; 586 pytest passed (file servers/repl); ruff/mypy/config-comment clean |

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
- **Requirement ID**: `REQ-005`
- **Source issue**: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261209-131458_auditsql006_legacy-audit-removal-sync.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-164632
- **Related target files**: `config/file_delete_mcp_server.toml`
