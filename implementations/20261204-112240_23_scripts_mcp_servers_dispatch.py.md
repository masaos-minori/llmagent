## Goal

Make the MCP call boundary report the unavailable state at the point where every record is created.

## Scope
**Release unit**: D MCP consumers

Phase 6 of Plan `plans/20261203-092459_auditsql003_audit-emission-migration.md`. Change Responsibility (frozen row 23): Modify: the call boundary reports the explicit unavailable state instead of logging and continuing.

## Assumptions

- Sequencing dependency (Step 8b, 2026-12-04): Plan `auditsql004` verifies the outcome attachment at this boundary after this Plan; this row owns only the unavailable-state reporting.

## Design decisions

- Failure behavior is a caller-visible state, not a log line.

## Alternatives considered

N/A: logging and continuing is the state the Plan removes.

## Implementation
### Target file
`scripts/mcp_servers/dispatch.py`

### Procedure
Report the explicit unavailable state at the call boundary.

### Method
Return the typed failure state from the boundary instead of writing a log line; pass caller identity to the client once.

### Details
File is 19838 B, well under the 32768 B gate.

### Companion test files
- `tests/mcp_servers/test_mcp_dispatch.py`
  - Procedure: Assert the unavailable state at the call boundary.
  - Validation: `uv run pytest tests/mcp_servers/test_mcp_dispatch.py -q`.

## Compatibility considerations

41 internal importers; the boundary behavior is visible to all ten servers.

## Security considerations

Fail-closed per ADR-018 INV-04: a failed audit-required append is refused.

## Rollback considerations

Revert the commit.

## Validation plan

- `uv run pytest tests/mcp_servers/test_mcp_dispatch.py -q`.
- Full validation per `rules/toolchain.md`.

## Completion criteria

No boundary path logs and continues on an audit failure.

## Out of Scope

The outcome-based refusal rule owned by Plan `auditsql004`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | |
| 2 | Add or update tests per Validation plan | Pending | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |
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
- **Requirement ID**: REQ-002 (failure and unavailability states), REQ-009 (caller identity passed once), REQ-011 (counted-failure policy reconciled with the fail-closed decision)
- **Source issue**: `issues/20261201-182228_auditsql003_audit-emission-migration.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-092459_auditsql003_audit-emission-migration.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-112240
- **Related target files**: `scripts/mcp_servers/dispatch.py`, `tests/mcp_servers/test_mcp_dispatch.py`
