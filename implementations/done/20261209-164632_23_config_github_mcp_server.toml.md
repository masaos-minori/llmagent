## Goal
Remove the commented description and the live `audit_log_path` key from the shipped GitHub configuration (`REQ-001`; `Plan`: plans/20261209-131458_auditsql006_legacy-audit-removal-sync.md)

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Phase 4. The deployed copy under `/opt/llm/config` still carries the key and is replaced by `deploy/deploy.sh` (Plan D8); only the repository file is edited here. `tools/check_config_comment_length.py` still passes.

## Design decisions
- Delete the comment line `# audit_log_path: structured audit log ...` and the key line (lines 50 and 51 at plan time) plus one adjacent blank line.

## Alternatives considered
N/A: single mechanical edit; no alternative needed (Plan D-rows record the decisions).

## Implementation
### Target file
`config/github_mcp_server.toml`

### Procedure
1. Delete the two lines and tidy the blank line.

### Method
- Edit the TOML text only.

### Details
- `rg -n -i audit_log_path config/github_mcp_server.toml` prints nothing afterwards.

## Compatibility considerations
Must ship with row 18, which rejects the key.

## Security considerations
N/A: removes a path setting nothing reads.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_config_comment_length.py`
- `uv run pytest tests/mcp_servers/github/test_github_mcp_service.py -v` after row 27

## Completion criteria
- `config/github_mcp_server.toml` has no `audit_log_path` and no comment describing it.

## Out of Scope
The deployed copy (Plan Phase 8).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the comment and the key | Completed | 20261210-003849 | 20261210-003849 | Closed 2026-12-10 in memo3 batch: Phase 4 landed; 749 pytest passed (github/posture/manifest); ruff/mypy/module-size/lint-imports/config-comment clean |
| 2 | Run `tools/check_config_comment_length.py` and the GitHub service test | Completed | 20261210-003849 | 20261210-003849 | Closed 2026-12-10 in memo3 batch: Phase 4 landed; 749 pytest passed (github/posture/manifest); ruff/mypy/module-size/lint-imports/config-comment clean |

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
- **Related target files**: `config/github_mcp_server.toml`
