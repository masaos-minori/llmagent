## Goal
Remove the historical removal note that names `audit_log_path` from the shipped Git configuration (`REQ-005`; `Plan`: plans/20261209-131458_auditsql006_legacy-audit-removal-sync.md)

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Phase 3. Current-specification wording only: a note about a deleted key is history, which belongs in version control (Plan Constraints).
- `tools/check_config_comment_length.py` still passes; the edit only deletes lines.

## Design decisions
- Delete the five-line comment block that begins `# NOTE: audit_log_path was removed (2026-07-13).` (lines 27 to 31 at plan time) and the blank line after it.

## Alternatives considered
N/A: single mechanical edit; no alternative needed (Plan D-rows record the decisions).

## Implementation
### Target file
`config/git_mcp_server.toml`

### Procedure
1. Delete the comment block and one adjacent blank line.

### Method
- Edit the TOML text only; no key or value changes.

### Details
- After the edit `rg -n -i "audit_log_path|audit\.log" config/git_mcp_server.toml` prints nothing. The block also cites a stale doc name (`docs/04_mcp_04_05_git.md`); deleting it removes that reference.

## Compatibility considerations
No parser reads comments.

## Security considerations
N/A: comment-only edit.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_config_comment_length.py`
- `uv run pytest tests/mcp_servers/git/test_git_models.py -v` (after row 16)

## Completion criteria
- `config/git_mcp_server.toml` names neither `audit_log_path` nor a retired audit file.

## Out of Scope
The deployed copy (Plan Phase 8).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the note block | Completed | 20261210-002322 | 20261210-002322 | Closed 2026-12-10 in memo3 batch: Phase 3 landed; pytest tests/mcp_servers/git 488 passed; ruff/mypy/lint-imports/module-size/config-comment gates clean |
| 2 | Run `tools/check_config_comment_length.py` and the Git model test | Completed | 20261210-002322 | 20261210-002322 | Closed 2026-12-10 in memo3 batch: Phase 3 landed; pytest tests/mcp_servers/git 488 passed; ruff/mypy/lint-imports/module-size/config-comment gates clean |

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
- **Related target files**: `config/git_mcp_server.toml`
