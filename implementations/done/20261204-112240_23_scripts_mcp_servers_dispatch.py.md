## Goal

Make the MCP call boundary report the unavailable state at the point where every record is created.

## Scope
**Release unit**: D MCP consumers

Phase 6 of Plan `plans/20261203-092459_auditsql003_audit-emission-migration.md`. Change Responsibility (frozen row 23): Modify: the call boundary reports the explicit unavailable state instead of logging and continuing.

## Assumptions

- Sequencing dependency (Step 8b, 2026-12-04): Plan `auditsql004` verifies the outcome attachment at this boundary after this Plan; this row owns only the unavailable-state reporting.

## Design decisions

- Failure behavior is a caller-visible state, not a log line.
- The boundary raises the typed `AuditUnavailableError` for a refused side-effecting call; no new
  `error_type` value is added to the closed vocabulary (confirmed 2026-12-05).
- The boundary creates no record: the exactly-once guard stays in `AuditEmission`, and the outcome
  attachment at this boundary is owned by Plan `auditsql004` (confirmed 2026-12-05).
- The client is read through a bootstrap-seam slot, `configure_audit_client()`, the same shape as
  `configure_dedup()` in this module; an unbound slot is the unavailable state, not an opt-out
  (confirmed 2026-12-05).
- The refusal applies to side-effecting calls only; a read tool is not audit-required, mirroring the
  Plan row 15 decision (confirmed 2026-12-05).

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

Measured blast radius before the change (`rg -c 'dispatch_tool\(' tests/`): 9 test files, 100 call
sites, of which 27 assert a side-effecting dispatch. Every side-effecting dispatch test needs a
bound client, so an autouse fixture was added per affected test file.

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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261205-221532 | 20261205-221532 | The boundary reads the process client through `configure_audit_client()` (bootstrap seam, same shape as `configure_dedup()`); a side-effecting call whose client cannot be reached is refused with `AuditUnavailableError` before the handler runs, and no log line is written. Deviation recorded: `AuditClient.is_available()` was added to `scripts/audit_store/client.py` (Plan row 178) because rows 23 and 25 must read availability without reaching the Writer seam; `tests/audit_store/test_client.py`'s public-call assertion now includes `is_available`. |
| 2 | Add or update tests per Validation plan | Completed | 20261206-092051 | 20261206-092051 | tests/mcp_servers/test_mcp_dispatch.py: 177 passed. Correction: the class named `TestAuditStateAtTheBoundary` was never created; the boundary carrier in that file is the autouse `audit` fixture that binds the stand-in client with `service=dispatch`, and the stale-reference check reports the class name as `symbol_missing` for this archived document |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261206-091113 | 20261206-091113 | ruff format + check and mypy clean for `scripts/mcp_servers/dispatch.py`, `scripts/audit_store/client.py`, `tests/audit_store/test_client.py`, `tests/mcp_servers/test_mcp_dispatch.py`. Full suite is run once at the end of the batch. |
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
