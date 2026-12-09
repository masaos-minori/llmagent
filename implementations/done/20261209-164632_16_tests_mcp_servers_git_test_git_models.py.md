## Goal
Replace the Git parse assertions for `audit_log_path` with the removed-key rejection case (`REQ-002`, `REQ-008`; `Plan`: plans/20261209-131458_auditsql006_legacy-audit-removal-sync.md)

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Phase 3; row 13 removes the field first. Rows of this Plan phase land together: a row that removes a field or a key leaves the other rows of the phase failing until they land. Run the static checks per row and the targeted test run named in the last row of the phase.

## Design decisions
- The four assertions that pin the field or a parsed value go; one rejection case replaces them.

## Alternatives considered
N/A: single mechanical edit; no alternative needed (Plan D-rows record the decisions).

## Implementation
### Target file
`tests/mcp_servers/git/test_git_models.py`

### Procedure
1. Remove `"audit_log_path": "/var/log/git.log",` from the full-config dictionary (line 55 at plan time) and the assertion `assert cfg.audit_log_path == "/var/log/git.log"` (line 62).
2. Remove the two default assertions `assert cfg.audit_log_path == ""` (lines 69 and 122).
3. Add a case that loads a dictionary containing `audit_log_path` through `GitConfig.from_dict` and asserts the rejection.

### Method
- The new case uses `pytest.raises(ConfigFieldTypeError)`, asserts the message contains `audit_log_path` and `removed`, asserts `rule == "unknown_key"`, and asserts the value string is absent from the message.

### Details
- This is the Git half of AC-2; the Shell half is row 8 and the GitHub half is row 27.

## Compatibility considerations
Test-only.

## Security considerations
The case pins that the removed key's value is never echoed.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/mcp_servers/git/test_git_models.py -v`
- `uv run ruff format --check tests/mcp_servers/git/test_git_models.py` and `uv run ruff check tests/mcp_servers/git/test_git_models.py`; `uv run mypy --no-namespace-packages tests/mcp_servers/git/test_git_models.py` for a Python file

## Completion criteria
- No assertion names `audit_log_path` except the rejection case; the file passes.

## Out of Scope
Other Git model tests.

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
- **Requirement ID**: `REQ-002`, `REQ-008`
- **Source issue**: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261209-131458_auditsql006_legacy-audit-removal-sync.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-164632
- **Related target files**: `tests/mcp_servers/git/test_git_models.py`
