## Goal
Remove the commented description and the live `audit_log_path` key from the shipped Shell configuration (`REQ-001`; `Plan`: plans/20261209-131458_auditsql006_legacy-audit-removal-sync.md)

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Phase 2. The deployed copy under `/opt/llm/config` still carries the key and is replaced by `deploy/deploy.sh` (Plan D8); this procedure edits the repository file only.
- `tools/check_config_comment_length.py` must still pass; the edit only deletes lines.

## Design decisions
- Delete exactly the comment line `# audit_log_path: audit log file path` and the line `audit_log_path = "..."`, plus one adjacent blank line so no double blank remains.

## Alternatives considered
N/A: single mechanical edit; no alternative needed (Plan D-rows record the decisions).

## Implementation
### Target file
`config/shell_mcp_server.toml`

### Procedure
1. Delete the two lines (plan time: 34 and 35) and tidy the blank line around them.

### Method
- Edit the TOML text only; no other key changes.

### Details
- After the edit `rg -n -i audit_log_path config/shell_mcp_server.toml` prints nothing; the file still parses (`tests/mcp_servers/shell/test_shell_config_baseline.py`).

## Compatibility considerations
The parser in row 4 rejects the key, so this edit must ship with it; both land in Phase 2.

## Security considerations
N/A: removes a path setting nothing reads.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_config_comment_length.py`
- `uv run pytest tests/mcp_servers/shell/test_shell_config_baseline.py -v` (after row 8 lands)

## Completion criteria
- `config/shell_mcp_server.toml` has no `audit_log_path` and no comment describing it.

## Out of Scope
The deployed `/opt/llm/config` copy (the deploy hand-off, Plan Phase 8).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the comment and the key | Completed | 20261210-001734 | 20261210-001734 | Closed 2026-12-10 in memo3 batch: Phase 1-2 landed; targeted pytest 371+128 passed; ruff/mypy/module-size/lint-imports/config-comment gates clean |
| 2 | Run `tools/check_config_comment_length.py` and the baseline test | Completed | 20261210-001734 | 20261210-001734 | Closed 2026-12-10 in memo3 batch: Phase 1-2 landed; targeted pytest 371+128 passed; ruff/mypy/module-size/lint-imports/config-comment gates clean |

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
- **Requirement ID**: `REQ-001`
- **Source issue**: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261209-131458_auditsql006_legacy-audit-removal-sync.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-164632
- **Related target files**: `config/shell_mcp_server.toml`
