## Goal

Assert the transport-boundary behavior for the outcome and the outage refusal.

## Scope
**Release unit**: E tests

Phase 6 of Plan `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md`. Change Responsibility (frozen row 17): Modify: assert outcome propagation through the dispatcher and the refusal after a Writer outage.

## Assumptions

- Shared row with Plan `auditsql003`, whose row 47 asserts the unavailable state at the boundary; this Plan adds the outcome-propagation assertions after that Plan, so the file is not restructured here. Confirmed: the unavailable-state assertions exist (e.g. lines 1132, 1156, 1180, 1220) and were not touched by this row.
- The file exists and passes today; the dispatcher boundary test covers all ten servers.
- Correction (2026-12-06): the outcome-propagation assertions were already present in the file at lines 195, 198, 212, 230, 250, 255 (same measurement as row 12), so this row's deliverable is the reconciliation-routing assertion, not the propagation set.
- Verification result (2026-12-06): reconciliation routing was already asserted for the lease-expiry and interrupted windows (lines 810, 997). This row added the attempt-cap case: `test_attempt_cap_outcome_unknown_matrix` now asserts refusal routed to reconciliation for both retry classes (lines 1045, 1061), replacing the assertion of the superseded degraded-dispatch behavior that was the allowed red state during row 11's cycle. The row is completed by that update; no new test was needed beyond it.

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

The updated matrix test is `tests/mcp_servers/test_mcp_dispatch.py` lines 1045 and 1061.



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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261206-174008 | 20261206-174008 | test_attempt_cap_outcome_unknown_matrix in `tests/mcp_servers/test_mcp_dispatch.py` updated to assert reconciliation routing for both retry classes; propagation assertions already present per row 12. |
| 2 | Add the boundary assertions per Validation plan | Completed | 20261206-174008 | 20261206-174008 | 177/177 pass; the row-11 allowed red state is resolved by this assertion update. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261206-174008 | 20261206-191148 | End-of-batch run for release unit D. Full suite (section 7 filter, --cov): 17618 passed, 4 skipped, 1 failed. diff-cover on changed lines 100 percent. The single failure tests/docs/test_command_docs_sync.py::test_memory_commands_in_registry is pre-existing, reproduced at HEAD 7df285b9c3aa with this cycle's doc edit stashed, so it is not attributed to this row. |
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
