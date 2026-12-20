## Goal

Delete the `context is None` guard in `_record_pending_state` and the three `pc.context is not
None` guards in `scripts/agent/tool_runner.py` (REQ-003), keeping the `not key` fail-closed denial
(REQ-005, the denial must still fire for side-effecting calls without a logical call id).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `scripts/agent/tool_runner.py` is modified by this document.

## Assumptions

- This change lands after `PreparedToolCall.context` is required (row 1 document) and after the
  test fixture retarget (row 4 document).
- No test asserts the `None` branch or its message (Plan evidence), so no test retarget beyond row
  4 is needed.

## Design decisions

- The denial condition `if pc.grant is None or pc.context is None` (line 337) becomes
  `if pc.grant is None`; the fail-closed path for a missing logical call id remains the `not key`
  condition in `_record_pending_state` (line 235), which stays.
- The error message branch that distinguishes "no logical call id" from "recorder/task context
  unwired" is simplified only for the removed `context is None` term; the message wording for the
  `not key` case is unchanged (AC-2, no test pins it).

## Alternatives considered

N/A: fixed by the Plan decision.

## Implementation
### Target file
`scripts/agent/tool_runner.py`

### Procedure
1. In `_record_pending_state`, remove `context is None` from the compound condition at line 235.
2. Remove the `pc.context is not None` guards at lines 228 and 335 (the mode checks become direct
   attribute reads).
3. Change the denial condition at line 337 to `if pc.grant is None:`.

### Method
Four condition simplifications; control flow for every reachable shape is unchanged.

### Details

- The denial log line `tool_runner.grant_denied` and the exception paths stay; only the
  unreachable `None` term is removed.

## Compatibility considerations

- `test_missing_logical_id_denies_side_effecting_call` keeps passing via the empty-`call_id`
  retargeted shape (row 4 document), which exercises the `not key` gate through the real contract
  (Constraint).

## Security considerations

N/A: fail-closed semantics preserved (the denial itself is not weakened; only an unreachable term
is removed).

## Rollback considerations

N/A: revert the commit.

## Validation plan

- Tests: `uv run pytest tests/agent/test_tool_runner.py`, then the full tool-runtime group and the
  transport invariant tests per the Plan's Validation plan.
- Gates: `uv run python tools/run_validation_gates.py`; diff coverage per `rules/toolchain.md`
  section 7 threshold 90 when the change lands.

## Completion criteria

- No `context is None` / `pc.context is not None` condition remains in the file; the `not key`
  denial and the grant denial still raise/deny as before; the denial test passes.

## Out of Scope

- The idempotency-key contract (mcpdl001 REQ-003); approval-grant behavior.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | Lands after rows 1 and 4 Claim-verified against current source; executed in Plan Phase 1 order (fixture retargets first). |
| 2 | Run the validation sequence (`rules/toolchain.md`) including the targeted test file | Completed | — | — | Targeted pair: 233 passed; primary mypy clean; ruff clean; import contract 10 kept/0 broken. End-of-batch run: filtered full suite 20204 passed/1 skipped; diff-cover 100%. Step 5/6 N/A: no task-scope mapping in docs/00_index.md and no doc claim affected. |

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
- **Requirement ID**: `REQ-003` (guard deletion), `REQ-005` (fail-closed denial preserved)
- **Source issue**: issues/20261219-215124_mcpcallrev004_legacy-null-context.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261220-000602_mcpcallrev004_legacy-null-context.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-080504
- **Related target files**: `scripts/agent/tool_runner.py`
