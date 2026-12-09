## Goal
Remove the removed field from the Git secret-leak list and close Phase 3 (`REQ-008`; `Plan`: plans/20261209-131458_auditsql006_legacy-audit-removal-sync.md)

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Phase 3; last row of the phase, so the phase test run happens here after rows 13 to 16 landed.

## Design decisions
- Delete one list entry; the test still proves the token and the allowed paths are not leaked.

## Alternatives considered
N/A: single mechanical edit; no alternative needed (Plan D-rows record the decisions).

## Implementation
### Target file
`tests/mcp_servers/git/test_git_health_posture.py`

### Procedure
1. Change `forbidden = [cfg.auth_token, cfg.audit_log_path, *cfg.allowed_repo_paths]` (line 91 at plan time) to `forbidden = [cfg.auth_token, *cfg.allowed_repo_paths]`.

### Method
- No other line changes.

### Details
- `rg -n audit_log_path tests/mcp_servers/git/test_git_health_posture.py` prints nothing afterwards.

## Compatibility considerations
Test-only.

## Security considerations
N/A: test-only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/mcp_servers/git -v` (the Phase 3 run)
- `PYTHONPATH=scripts uv run lint-imports`
- `uv run ruff format --check tests/mcp_servers/git/test_git_health_posture.py` and `uv run ruff check tests/mcp_servers/git/test_git_health_posture.py`; `uv run mypy --no-namespace-packages tests/mcp_servers/git/test_git_health_posture.py` for a Python file

## Completion criteria
- The Git test directory passes; `rg -n -i audit_log_path scripts/mcp_servers/git` finds only the `reject_removed_keys` call.

## Out of Scope
Other Git tests.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the test as described in Implementation > Procedure/Method/Details | Completed | 20261210-002322 | 20261210-002322 | Closed 2026-12-10 in memo3 batch: Phase 3 landed; pytest tests/mcp_servers/git 488 passed; ruff/mypy/lint-imports/module-size/config-comment gates clean |
| 2 | Run the validation sequence (`rules/toolchain.md`) for this file | Completed | 20261210-002322 | 20261210-002322 | Closed 2026-12-10 in memo3 batch: Phase 3 landed; pytest tests/mcp_servers/git 488 passed; ruff/mypy/lint-imports/module-size/config-comment gates clean |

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
- **Requirement ID**: `REQ-008`
- **Source issue**: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261209-131458_auditsql006_legacy-audit-removal-sync.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-164632
- **Related target files**: `tests/mcp_servers/git/test_git_health_posture.py`
