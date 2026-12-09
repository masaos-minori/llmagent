## Goal
Drop the removed key from the GitHub service dictionaries and replace the field assertion with the removed-key rejection case (`REQ-002`, `REQ-008`; `Plan`: plans/20261209-131458_auditsql006_legacy-audit-removal-sync.md)

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Phase 4; after row 18. Rows of this Plan phase land together: a row that removes a field or a key leaves the other rows of the phase failing until they land. Run the static checks per row and the targeted test run named in the last row of the phase.

## Design decisions
- Remove the key from every dictionary; replace the `cfg.audit_log_path == ""` assertion with one rejection case.

## Alternatives considered
N/A: single mechanical edit; no alternative needed (Plan D-rows record the decisions).

## Implementation
### Target file
`tests/mcp_servers/github/test_github_mcp_service.py`

### Procedure
1. Remove `"audit_log_path": ""` from the dictionaries at lines 209, 216, 228, 239, 254, 273, 942, and 952 (plan time) and `"audit_log_path": str(log_file),` at 499, with the `log_file` variable at 493 if it has no other use.
2. Replace `assert cfg.audit_log_path == ""` (line 982 at plan time) with a case that loads `{"audit_log_path": ...}` through `GitHubConfig.from_dict` and asserts the rejection.

### Method
- The rejection case uses `pytest.raises(ConfigFieldTypeError)` and asserts the message contains `audit_log_path` and `removed`, that `rule == "unknown_key"`, and that the value string is absent from the message.
- A `_patch_cfg({"audit_log_path": ""})` call becomes `_patch_cfg({})`; keep the helper's other behavior.

### Details
- This is the GitHub half of AC-2 (Shell: row 8, Git: row 16).

## Compatibility considerations
Test-only.

## Security considerations
The case pins that the value is never echoed.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/mcp_servers/github/test_github_mcp_service.py -v`
- `uv run ruff format --check tests/mcp_servers/github/test_github_mcp_service.py` and `uv run ruff check tests/mcp_servers/github/test_github_mcp_service.py`; `uv run mypy --no-namespace-packages tests/mcp_servers/github/test_github_mcp_service.py` for a Python file

## Completion criteria
- No dictionary passes `audit_log_path` except the rejection case; the file passes.

## Out of Scope
Other GitHub service tests.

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
- **Requirement ID**: `REQ-002`, `REQ-008`
- **Source issue**: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261209-131458_auditsql006_legacy-audit-removal-sync.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-164632
- **Related target files**: `tests/mcp_servers/github/test_github_mcp_service.py`
