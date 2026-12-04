## Goal

Assert the transport-boundary behavior for the outcome and the outage refusal.

## Scope
**Release unit**: E tests

Phase 6 of Plan `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md`. Change Responsibility (frozen row 17): Modify: assert outcome propagation through the dispatcher and the refusal after a Writer outage.

## Assumptions

- Shared row with Plan `auditsql003`, whose row 47 asserts the unavailable state at the boundary; this Plan adds the outcome-propagation assertions after that Plan, so the file is not restructured here.
- The file exists and passes today; the dispatcher boundary test covers all ten servers.

## Design decisions

- The gate assertions name the values decided on 2026-12-04, so they can be written once the unit lands.

## Alternatives considered

N/A: absence-based assertions cannot cover an outcome-based decision.

## Implementation
### Target file
`tests/mcp_servers/test_mcp_dispatch.py`

### Procedure
Add the outcome-propagation and outage-refusal assertions at the boundary.

### Method
Inject a no-auto-retry outcome and assert the gate decision routes to reconciliation.

### Details
The implementation is Plan rows 11 and 12.



## Compatibility considerations

Boundary assertions for all ten servers.

## Security considerations

N/A: test change.

## Rollback considerations

Revert the commit.

## Validation plan

- `uv run pytest tests/mcp_servers/test_mcp_dispatch.py -q`.
- Full validation per `rules/toolchain.md`.

## Completion criteria

Outcome propagation and the outage refusal are asserted and the file passes.

## Out of Scope

The unavailable-state assertions owned by Plan `auditsql003` row 47.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | |
| 2 | Add the boundary assertions per Validation plan | Pending | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |
| 4 | Update documentation | N/A | — | — | N/A: documentation is Phase 7 rows of the Plan |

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
- **Requirement ID**: REQ-003, REQ-009, REQ-011; AC-4, AC-6
- **Source issue**: `issues/20261201-182229_auditsql004_audit-intent-before-dispatch.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-112240
- **Related target files**: `tests/mcp_servers/test_mcp_dispatch.py`
