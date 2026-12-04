## Goal

Prove the preview guarantee rather than assume it.

## Scope
**Release unit**: E tests

Phase 6 of Plan `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md`. Change Responsibility (frozen row 16): Modify: assert that a prepared preview call produces no intent event and no side-effecting state row.

## Assumptions

- Baseline (2026-12-04): `scripts/agent/tool_preparation.py` sets `execution_mode` at line 189 (`new_execution_context()`, line 172); the `execution_mode == "preview"` guard is at `scripts/agent/tool_runner.py` line 172; the test exists and passes today.

## Design decisions

- The red line must fail before the gate lands and pass after it, per the test-first pairing of the unit.

## Alternatives considered

N/A: the plan requires the guarantee to be proven by a test.

## Implementation
### Target file
`tests/agent/test_tool_preparation.py`

### Procedure
Add the assertion that a preview call produces no intent event and no state row.

### Method
Assert zero client calls and no `tool_call_state` row for a prepared preview call.

### Details
The runner implementation is Plan row 6.



## Compatibility considerations

Test change only.

## Security considerations

N/A: test change.

## Rollback considerations

Revert the commit.

## Validation plan

- `uv run pytest tests/agent/test_tool_preparation.py -q`.
- Full validation per `rules/toolchain.md`.

## Completion criteria

The preview exclusion is asserted and the file passes.

## Out of Scope

The runner implementation (Plan row 6).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | |
| 2 | Add the preview assertion per Validation plan | Pending | — | — | |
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
- **Requirement ID**: REQ-008, REQ-011; AC-7
- **Source issue**: `issues/20261201-182229_auditsql004_audit-intent-before-dispatch.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-112240
- **Related target files**: `tests/agent/test_tool_preparation.py`
