## Goal
Remove the `audit_log_path` parameter of `_make_service` and close Phase 4 (`REQ-008`; `Plan`: plans/20261209-131458_auditsql006_legacy-audit-removal-sync.md)

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Phase 4; last GitHub row, so the phase run happens here after rows 18 to 32 landed (`tests/shared/test_security_posture_contract.py` and the manifest run belong to the same phase).

## Design decisions
- Remove the parameter and its forwarding; every caller of `_make_service` passes no argument or must be updated.

## Alternatives considered
N/A: single mechanical edit; no alternative needed (Plan D-rows record the decisions).

## Implementation
### Target file
`tests/mcp_servers/github/test_github_write_outcomes.py`

### Procedure
1. Change `def _make_service(audit_log_path: str = "") -> GitHubService:` (line 69 at plan time) to `def _make_service() -> GitHubService:` and drop `"audit_log_path": audit_log_path` from the dictionary at line 74.
2. Update any call site in the file that passes the argument (`rg -n "_make_service\(" tests/mcp_servers/github/test_github_write_outcomes.py`).

### Method
- Keep the dictionary's other keys.

### Details
- After the edit `rg -n audit_log_path tests/mcp_servers/github/test_github_write_outcomes.py` prints nothing.

## Compatibility considerations
Test-only.

## Security considerations
N/A: test-only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/mcp_servers/github tests/shared/test_security_posture_contract.py tests/tools/test_generate_reference_table.py -v` (the Phase 4 run)
- `PYTHONPATH=scripts uv run lint-imports`
- `uv run ruff format --check tests/mcp_servers/github/test_github_write_outcomes.py` and `uv run ruff check tests/mcp_servers/github/test_github_write_outcomes.py`; `uv run mypy --no-namespace-packages tests/mcp_servers/github/test_github_write_outcomes.py` for a Python file

## Completion criteria
- The GitHub test directory, the posture-contract test, and the generator test pass; `rg -n -i "audit_log_path|audit_log_writable" scripts/mcp_servers/github registry` finds only the `reject_removed_keys` call.

## Out of Scope
Other GitHub tests.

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
- **Related target files**: `tests/mcp_servers/github/test_github_write_outcomes.py`
