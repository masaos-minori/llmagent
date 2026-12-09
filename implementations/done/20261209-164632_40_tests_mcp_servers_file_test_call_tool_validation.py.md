## Goal
Call the renamed `write_server._emit_audit_event` in the File write audit-failure test (`REQ-004`, `REQ-008`; `Plan`: plans/20261209-131458_auditsql006_legacy-audit-removal-sync.md)

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Phase 5; after row 35.

## Design decisions
- Change only the helper name in the call.

## Alternatives considered
N/A: single mechanical edit; no alternative needed (Plan D-rows record the decisions).

## Implementation
### Target file
`tests/mcp_servers/file/test_call_tool_validation.py`

### Procedure
1. Change `write_server._audit_log_safe(` (line 568 at plan time) to `write_server._emit_audit_event(`.

### Method
- Keep the keyword arguments and the assertions as they are.

### Details
- `rg -n _audit_log_safe tests` prints nothing afterwards.

## Compatibility considerations
Test-only.

## Security considerations
N/A.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/mcp_servers/file/test_call_tool_validation.py -v`
- `uv run ruff format --check tests/mcp_servers/file/test_call_tool_validation.py` and `uv run ruff check tests/mcp_servers/file/test_call_tool_validation.py`; `uv run mypy --no-namespace-packages tests/mcp_servers/file/test_call_tool_validation.py` for a Python file
- `uv run pytest tests/mcp_servers/file tests/mcp_servers/mdq -v` (the Phase 5 run)

## Completion criteria
- The test calls the new name and passes.

## Out of Scope
Other File tests.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the test as described in Implementation > Procedure/Method/Details | Completed | 20261210-004303 | 20261210-004303 | Closed 2026-12-10 in memo3 batch: Phase 5 landed; 586 pytest passed (file servers/repl); ruff/mypy/config-comment clean |
| 2 | Run the validation sequence (`rules/toolchain.md`) for this file | Completed | 20261210-004303 | 20261210-004303 | Closed 2026-12-10 in memo3 batch: Phase 5 landed; 586 pytest passed (file servers/repl); ruff/mypy/config-comment clean |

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
- **Requirement ID**: `REQ-004`, `REQ-008`
- **Source issue**: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261209-131458_auditsql006_legacy-audit-removal-sync.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-164632
- **Related target files**: `tests/mcp_servers/file/test_call_tool_validation.py`
