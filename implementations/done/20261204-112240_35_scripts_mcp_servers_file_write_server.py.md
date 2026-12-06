## Goal

Make the file-write entry file report audit failure instead of swallowing it.

## Scope
**Release unit**: D MCP consumers

Phase 6 of Plan `plans/20261203-092459_auditsql003_audit-emission-migration.md`. Change Responsibility (frozen row 35): Modify: `_audit_log_safe()` no longer swallows audit failure.

## Assumptions

- It is a consumer of the audit module with a swallowed failure.

## Design decisions

- Failure behavior is a caller-visible state, not a log line.

## Alternatives considered

N/A: the swallow is the defect the issue names.

## Implementation
### Target file
`scripts/mcp_servers/file/write_server.py`

### Procedure
Change `_audit_log_safe()` (line 170) so an audit failure is reported.

### Method
Propagate the typed failure state to the caller; no local log-and-continue.

### Details
Entry-file wrapper change; the `B101` finding at line 243 is pre-existing.



## Compatibility considerations

Entry file, wrapper change only.

## Security considerations

Fail-closed per ADR-018 INV-04.

## Rollback considerations

Revert the commit.

## Validation plan

- `uv run pytest tests/mcp_servers/file/test_call_tool_validation.py -q`.
- Full validation per `rules/toolchain.md`.
- Test scope outside the frozen table: `tests/mcp_servers/file/test_call_tool_validation.py` — Assert the wrapper reports the failure state. Run `uv run pytest tests/mcp_servers/file/test_call_tool_validation.py -q`.

## Completion criteria

The wrapper no longer hides an audit failure.

## Out of Scope

The writer path in `scripts/mcp_servers/file/write_service.py` (Plan row 36).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261206-090121 | 20261206-090121 | Applied per Procedure to scripts/mcp_servers/file/write_server.py |
| 2 | Add or update tests per Validation plan | Completed | 20261206-090121 | 20261206-090121 | tests/mcp_servers/file/test_call_tool_validation.py: 34 passed; gap recorded: the file-write `/health` publishes no `audit_failure_count` (only github, git and cicd publish it), so the health-delta case in this row's scope was dropped |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261206-091113 | 20261206-091113 | gates pass; awaiting end-of-batch full suite |
| 4 | Update documentation | N/A | — | — | N/A: documentation is Phase 8 rows of the Plan |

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
- **Requirement ID**: REQ-002 (failure and unavailability states), REQ-011 (counted-failure policy reconciled with the fail-closed decision), REQ-014 (assertions updated without weakening)
- **Source issue**: `issues/20261201-182228_auditsql003_audit-emission-migration.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-092459_auditsql003_audit-emission-migration.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-112240
- **Related target files**: `scripts/mcp_servers/file/write_server.py`
