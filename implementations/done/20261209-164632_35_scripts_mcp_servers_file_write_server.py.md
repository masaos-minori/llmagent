## Goal
Rename the live audit wrapper `_audit_log_safe` to `_emit_audit_event` (new) in the File write server (`REQ-004`; `Plan`: plans/20261209-131458_auditsql006_legacy-audit-removal-sync.md)

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Phase 5. The wrapper is live emission through `audit_client()` (Plan D3); behavior and signature stay. `_emit_audit_event` (new) is unused elsewhere (checked in Step 3a). Row 40 updates the one test that calls the old name, so run the test after row 40.

## Design decisions
- A mechanical rename of the definition (line 178 at plan time) and the one call (line 237).

## Alternatives considered
Keep the name: rejected in Plan D3.

## Implementation
### Target file
`scripts/mcp_servers/file/write_server.py`

### Procedure
1. Rename the definition `_audit_log_safe` to `_emit_audit_event` (new) and its call in the same module.

### Method
- Word-boundary replace restricted to this file, then `rg -n _audit_log_safe scripts/mcp_servers/file/write_server.py` prints nothing.

### Details
- `write_service.py` also appends through `append_event`; it has no wrapper of this name and is row 36 (docstring only).

## Compatibility considerations
Module-private name; the only external user is `tests/mcp_servers/file/test_call_tool_validation.py` (row 40).

## Security considerations
N/A: rename only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run ruff format --check scripts/mcp_servers/file/write_server.py` and `uv run ruff check scripts/mcp_servers/file/write_server.py`; `uv run mypy --no-namespace-packages scripts/mcp_servers/file/write_server.py` for a Python file
- `uv run pytest tests/mcp_servers/file/test_call_tool_validation.py -v` after row 40

## Completion criteria
- No `_audit_log_safe` remains in the module; the File write emission tests pass.

## Out of Scope
`write_service.py` (row 36); the test (row 40).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rename the definition and the call | Completed | 20261210-004303 | 20261210-004303 | Closed 2026-12-10 in memo3 batch: Phase 5 landed; 586 pytest passed (file servers/repl); ruff/mypy/config-comment clean |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261210-004303 | 20261210-004303 | Closed 2026-12-10 in memo3 batch: Phase 5 landed; 586 pytest passed (file servers/repl); ruff/mypy/config-comment clean |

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
- **Requirement ID**: `REQ-004`
- **Source issue**: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261209-131458_auditsql006_legacy-audit-removal-sync.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-164632
- **Related target files**: `scripts/mcp_servers/file/write_server.py`
