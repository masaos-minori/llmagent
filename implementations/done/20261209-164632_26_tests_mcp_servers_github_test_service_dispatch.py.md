## Goal
Drop the removed `audit_log_path` key from the GitHub service config dictionaries of this test module (`REQ-008`; `Plan`: plans/20261209-131458_auditsql006_legacy-audit-removal-sync.md)

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Phase 4; `GitHubConfig.from_dict` rejects the key after row 18, so every dictionary that passes it would fail. Rows of this Plan phase land together: a row that removes a field or a key leaves the other rows of the phase failing until they land. Run the static checks per row and the targeted test run named in the last row of the phase.

## Design decisions
- Remove only the key and the local variable that existed to build it; the audit assertions read the audit fixture's events and stay as they are.

## Alternatives considered
N/A: single mechanical edit; no alternative needed (Plan D-rows record the decisions).

## Implementation
### Target file
`tests/mcp_servers/github/test_service_dispatch.py`

### Procedure
1. Remove the `"audit_log_path": ...` entry from each configuration dictionary (lines 1008, 1012, 1045, 1049, 1062, 1066, and 1083 at plan time; the dictionary at 1083 passes an empty value).
2. Remove the now-unused `log_file`/`audit_path` local variable (`... = tmp_path / "audit.log"`) and, when `tmp_path` has no other use in that test, the `tmp_path` parameter.

### Method
- Locate each dictionary with `rg -n audit_log_path` in this file; keep every other key (`allowed_repos`, and so on) unchanged.

### Details
- After the edit `rg -n -i "audit_log_path|audit\.log" tests/mcp_servers/github/test_service_dispatch.py` prints nothing.

## Compatibility considerations
Test-only.

## Security considerations
N/A: test-only edit.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/mcp_servers/github/test_service_dispatch.py -v` after rows 18 and 19 landed
- `uv run ruff format --check tests/mcp_servers/github/test_service_dispatch.py` and `uv run ruff check tests/mcp_servers/github/test_service_dispatch.py`; `uv run mypy --no-namespace-packages tests/mcp_servers/github/test_service_dispatch.py` for a Python file

## Completion criteria
- `tests/mcp_servers/github/test_service_dispatch.py` has no `audit_log_path` and passes.

## Out of Scope
Any other change to the tests.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the test as described in Implementation > Procedure/Method/Details | Completed | 20261210-003849 | 20261210-003849 | Closed 2026-12-10 in memo3 batch: Phase 4 landed; 749 pytest passed (github/posture/manifest); ruff/mypy/module-size/lint-imports/config-comment clean |
| 2 | Run the validation sequence (`rules/toolchain.md`) for this file | Completed | 20261210-003849 | 20261210-003849 | Closed 2026-12-10 in memo3 batch: Phase 4 landed; 749 pytest passed (github/posture/manifest); ruff/mypy/module-size/lint-imports/config-comment clean |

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
- **Related target files**: `tests/mcp_servers/github/test_service_dispatch.py`
