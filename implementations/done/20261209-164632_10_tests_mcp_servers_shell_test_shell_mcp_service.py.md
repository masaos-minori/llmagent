## Goal
Drop the removed `audit_log_path` arguments from the two Shell service builders (`REQ-008`; `Plan`: plans/20261209-131458_auditsql006_legacy-audit-removal-sync.md)

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Phase 2; the code rows 3 and 4 remove the field first. Rows of this Plan phase land together: a row that removes a field or a key leaves the other rows of the phase failing until they land. Run the static checks per row and the targeted test run named in the last row of the phase.
- This file is also a target of the open Shell procedure batches (shellmcp005, shellmcp006; UNK-01 of the Plan; shellmcp004 landed earlier). Order update (2026-12-10, owner instruction `memo3.md`): this Plan runs before those batches. Re-read the file first and locate each edit by symbol or text, not by the line numbers cited here. The shared rows of shellmcp005/006 must be revalidated against this file when those batches run.

## Design decisions
- Remove only what the removed field forces; assertions that do not name the field stay as they are.

## Alternatives considered
N/A: single mechanical edit; no alternative needed (Plan D-rows record the decisions).

## Implementation
### Target file
`tests/mcp_servers/shell/test_shell_mcp_service.py`

### Procedure
1. Remove `audit_log_path=str(tmp_path / "audit.log"),` (line 109 at plan time) and `audit_log_path="/tmp/audit.log",` (line 510 at plan time) from the two builders.
2. Reword the docstring near line 65 that names the retired `audit.log` file so it says the recorded event list is the audit-client fixture's events.

### Method
- Revalidate both builders against the file as it stands today before editing; remove a `tmp_path` parameter only if it becomes unused.

### Details
- After the edit `rg -n -i "audit_log_path|audit\.log" tests/mcp_servers/shell/test_shell_mcp_service.py` prints nothing.

## Compatibility considerations
The test stops constructing or reading a field that no longer exists.

## Security considerations
N/A: test-only edit.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/mcp_servers/shell/test_shell_mcp_service.py -v` after the phase's code rows land (row 12 names the phase run)
- `uv run ruff format --check tests/mcp_servers/shell/test_shell_mcp_service.py` and `uv run ruff check tests/mcp_servers/shell/test_shell_mcp_service.py`; `uv run mypy --no-namespace-packages tests/mcp_servers/shell/test_shell_mcp_service.py` for a Python file

## Completion criteria
- `tests/mcp_servers/shell/test_shell_mcp_service.py` passes without `audit_log_path`.

## Out of Scope
Any other change to the test; production code.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the test as described in Implementation > Procedure/Method/Details | Completed | 20261210-001734 | 20261210-001734 | Closed 2026-12-10 in memo3 batch: Phase 1-2 landed; targeted pytest 371+128 passed; ruff/mypy/module-size/lint-imports/config-comment gates clean |
| 2 | Run the validation sequence (`rules/toolchain.md`) for this file | Completed | 20261210-001734 | 20261210-001734 | Closed 2026-12-10 in memo3 batch: Phase 1-2 landed; targeted pytest 371+128 passed; ruff/mypy/module-size/lint-imports/config-comment gates clean |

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
- **Related target files**: `tests/mcp_servers/shell/test_shell_mcp_service.py`
