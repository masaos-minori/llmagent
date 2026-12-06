## Goal

Replace the dedicated writer with a client append, keeping the intent-before-`unlink()` order.

## Scope
**Release unit**: D MCP consumers

Phase 6 of Plan `plans/20261203-092459_auditsql003_audit-emission-migration.md`. Change Responsibility (frozen row 38): Modify: the dedicated JSON-Lines writer becomes a client append, with the intent phase owned by issue 004.

## Assumptions

- The intent phase itself is owned by Plan `auditsql004`; this row only moves the sink.

## Design decisions

- No second destination for audit evidence (ADR-018 INV-06).

## Alternatives considered

N/A: keeping the dedicated file keeps a second destination.

## Implementation
### Target file
`scripts/mcp_servers/file/delete_service.py`

### Procedure
Replace the writer at line 121 with a client append; keep the write before the destructive call.

### Method
Append through the client with the contract shape; keep `applied_audit_failed` behavior on a failed append.

### Details
The preserved intent-before-`unlink()` order is the reference implementation recorded by Plan `auditsql004`.



## Compatibility considerations

One writer path; the documented `delete_audit.log` reading path is retired in Plan row 58.

## Security considerations

Fail-closed per ADR-018 INV-04 and INV-06.

## Rollback considerations

Revert the commit.

## Validation plan

- `uv run pytest tests/mcp_servers/file/test_delete_service.py -q`.
- Full validation per `rules/toolchain.md`.
- Test scope outside the frozen table: `tests/mcp_servers/file/test_delete_service.py` — Assert a store record instead of the dedicated audit file and the retained outcome. Run `uv run pytest tests/mcp_servers/file/test_delete_service.py -q`.

## Completion criteria

The service writes no dedicated audit file and keeps the intent-before-`unlink()` order.

## Out of Scope

The intent gate implementation owned by Plan `auditsql004`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261206-090121 | 20261206-090121 | Applied per Procedure to scripts/mcp_servers/file/delete_service.py |
| 2 | Add or update tests per Validation plan | Completed | 20261206-090121 | 20261206-090121 | tests/mcp_servers/file/test_delete_service.py: 52 passed |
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
- **Related target files**: `scripts/mcp_servers/file/delete_service.py`
