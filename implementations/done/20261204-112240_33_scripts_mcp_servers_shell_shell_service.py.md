## Goal

Replace the shell-side dedicated audit writer with a client append.

## Scope
**Release unit**: D MCP consumers

Phase 6 of Plan `plans/20261203-092459_auditsql003_audit-emission-migration.md`. Change Responsibility (frozen row 33): Modify: the dedicated JSON-Lines writer is replaced by a client append.

## Assumptions

- A dedicated file is audit evidence; no second destination exists (ADR-018 INV-06).

## Design decisions

- One entry point per process.

## Alternatives considered

N/A: keeping the dedicated writer keeps a second destination.

## Implementation
### Target file
`scripts/mcp_servers/shell/shell_service.py`

### Procedure
Replace `_write_audit_log()` (line 411) with a client append.

### Method
Append through the client with the contract shape; keep the record content the tests assert.

### Details
11230 B headroom under the gate; the only shell-side writer.



## Compatibility considerations

The documented `shell_audit.log` reading path is retired in Plan row 58.

## Security considerations

Fail-closed: no second destination for audit evidence.

## Rollback considerations

Revert the commit.

## Validation plan

- `uv run pytest tests/mcp_servers/shell/test_shell_mcp_service.py -q`.
- Full validation per `rules/toolchain.md`.
- Test scope outside the frozen table: `tests/mcp_servers/shell/test_shell_mcp_service.py` — Assert the store record instead of the dedicated audit file. Run `uv run pytest tests/mcp_servers/shell/test_shell_mcp_service.py -q`.

## Completion criteria

The service writes no dedicated audit file.

## Out of Scope

The allowlist and sandbox behavior, unchanged.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261206-090121 | 20261206-090121 | Applied per Procedure to scripts/mcp_servers/shell/shell_service.py |
| 2 | Add or update tests per Validation plan | Completed | 20261206-090121 | 20261206-090121 | tests/mcp_servers/shell/test_shell_mcp_service.py: 54 passed |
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
- **Requirement ID**: REQ-001 (single audit-domain entry point), REQ-003 (retention of `outcome_unknown`), REQ-013 (audit-log file paths retired)
- **Source issue**: `issues/20261201-182228_auditsql003_audit-emission-migration.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-092459_auditsql003_audit-emission-migration.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-112240
- **Related target files**: `scripts/mcp_servers/shell/shell_service.py`
