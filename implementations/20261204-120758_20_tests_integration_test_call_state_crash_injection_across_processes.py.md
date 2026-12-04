## Goal

Make the two crash windows identifiable from persisted state across processes.

## Scope
**Release unit**: E tests

Phase 6 of Plan `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md`. Change Responsibility (frozen row 20): Modify: add the two crash points — after the intent commit and before dispatch, and after dispatch and before completion — as cross-process cases.

## Assumptions

- The file exists and covers the call-state crash matrix across processes; the integration marker excludes it from the default run.

## Design decisions

- Crash windows must be identified from persisted state, not from in-process memory.

## Alternatives considered

N/A: an in-process assertion cannot show what a second process sees.

## Implementation
### Target file
`tests/integration/test_call_state_crash_injection_across_processes.py`

### Procedure
Add the two cross-process crash cases: after the intent commit and before dispatch, and after dispatch and before completion.

### Method
Inject the crash at each point and assert the persisted state distinguishes never-dispatched from dispatched-with-uncommitted-completion.

### Details
The state-store side is Plan row 5.



## Compatibility considerations

Excluded from the default run by the `integration` marker.

## Security considerations

N/A: test change.

## Rollback considerations

Revert the commit.

## Validation plan

- `uv run pytest tests/integration/test_call_state_crash_injection_across_processes.py -q -m integration`.
- Full validation per `rules/toolchain.md`.

## Completion criteria

Both crash windows are asserted across processes and the integration run passes.

## Out of Scope

The crash-window implementation (Plan row 5).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | |
| 2 | Add the two crash cases per Validation plan | Pending | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) and the integration run | Pending | — | — | |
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
- **Requirement ID**: REQ-007, REQ-011; AC-6
- **Source issue**: `issues/20261201-182229_auditsql004_audit-intent-before-dispatch.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-112240
- **Related target files**: `tests/integration/test_call_state_crash_injection_across_processes.py`
