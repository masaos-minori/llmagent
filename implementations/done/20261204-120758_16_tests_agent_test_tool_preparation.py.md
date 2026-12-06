## Goal

Prove the preview guarantee rather than assume it.

## Scope
**Release unit**: E tests

Phase 6 of Plan `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md`. Change Responsibility (frozen row 16): Modify: assert that a prepared preview call produces no intent event and no side-effecting state row.

## Assumptions

- Baseline (2026-12-04): `scripts/agent/tool_preparation.py` sets `execution_mode` at line 189 (`new_execution_context()`, line 172); the `execution_mode == "preview"` guard is at `scripts/agent/tool_runner.py` line 172; the test exists and passes today.
- Correction (re-measured 2026-12-06, HEAD `7df285b9c3aa`): `tool_preparation.py` line 189 and `new_execution_context()` at line 172 are as claimed. The `tool_runner.py` line 172 citation is stale: it falls inside an exception handler. The preview guards are the state-row guard at line 228 (`_record_pending_state`, REQ-009) and the intent gate reaching `_commit_intent` with no state key at lines 107-108 (REQ-008, AC-7).
- Verification result (2026-12-06): the red-first pairing of the Design decisions is not observable in this cycle because the runner implementation (Plan row 6, archived procedure 06) landed before this row was processed; the new assertion passed on its first run against the existing guard. Asserting the pairing against the guard as landed is the achievable form of the row here.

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

The assertion landed at `tests/agent/test_tool_preparation.py` line 502, in
TestPrepareToolCallsExecutionMode.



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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261206-174008 | 20261206-174008 | Added test_prepared_preview_call_writes_no_intent_and_no_row in `tests/agent/test_tool_preparation.py` (TestPrepareToolCallsExecutionMode); imports _commit_intent and _record_pending_state from agent.tool_runner per the existing cross-module private-import convention. |
| 2 | Add the preview assertion per Validation plan | Completed | 20261206-174008 | 20261206-174008 | 30/30 pass; the red-first pairing is not observable this cycle because Plan row 6 landed first (see Assumptions correction). |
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
- **Requirement ID**: REQ-008, REQ-011; AC-7
- **Source issue**: `issues/20261201-182229_auditsql004_audit-intent-before-dispatch.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-112240
- **Related target files**: `tests/agent/test_tool_preparation.py`
