## Goal

Retain the outcome in Agent result handling so an applied call with a failed completion audit is not classified as an ordinary retryable failure, per `REQ-006` (retain in Agent result handling).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- The outcome reaches result handling as a structured field via documents 02 and 03; classification reads the field only.

## Design decisions

- `failed`/`completed` classification and failure stats must see the structured outcome (Plan reason); the declared-policy label in `scripts/agent/tool_call_identity.py:38` stays a planning-time label and is not changed here.

## Alternatives considered

- Rely on the retry guard alone while state/stats still count the call as an ordinary failure: rejected — REQ-006 names result handling as a distinct requirement (AC-2).

## Compatibility considerations

- Results without a classified outcome keep current classification behavior (AC-4, Plan Risk mitigation).

## Security considerations

- N/A: classification logic only.

## Rollback considerations

- N/A: revert the commit.

## Implementation
### Target file
`scripts/agent/tool_runner.py`

### Procedure
In `_finalize_state` (line 349), carry the outcome from the result into the state and failure-stats classification so an applied call with `applied_audit_failed` is not counted as an ordinary retryable failure.

### Method
Add the outcome lookup at the existing classification point; keep the existing failed/completed branches for outcomes outside the set.

### Details

- Verified: `_finalize_state` classifies without the outcome today; the guard-side override is document 12.
- Verification correction (2026-12-03 recheck): `_finalize_state` is defined at line 206; line 349 is its classification call site, and the failure-stats point is `_update_stats_for_result` (lines 393-405). An applied call with `applied_audit_failed` reaches the runner with `is_error=false` today, so no failed key is recorded at all; retaining the outcome here means recording it for the guard, which document 12 then reads.

### Companion test files
- `tests/agent/test_tool_runner.py` (row 20)
  - Procedure: assert result handling retains the outcome and does not classify an applied call as a retryable failure.
  - Validation: `uv run pytest tests/agent/test_tool_runner.py`

## Validation plan

- Classification retains outcome via the companion test above; full sequence per `rules/toolchain.md`.

## Completion criteria

- An applied call carrying `applied_audit_failed` is classified and counted per REQ-006 (AC-2, AC-3); other results keep current behavior.

## Out of Scope

- Stale reconciliation (`scripts/agent/workflow/tool_call_state_ops.py`, reference only); the guard override (document 12).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261203-221022 | 20261203-221022 | Executed: outcome recorded on the guard in execute_one_tool_call; classification and stats read is_error only, so an applied audit-failure call stays completed (per the recheck correction) |
| 2 | Add or update tests per Validation plan | Completed | 20261203-221022 | 20261203-221022 | Executed: 3 pins added in tests/agent/test_tool_runner.py (companion row 20) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261203-221022 | 20261203-221022 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | no documentation row matched this procedure's scope |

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
- **Requirement ID**: `REQ-006` (retain in Agent result handling)
- **Source issue**: `issues/20261130-093455_filemcp003_applied-audit-failed-outcome.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-160520_filemcp003_applied-audit-failed-outcome.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-201345
- **Related target files**: `scripts/agent/tool_runner.py`, `tests/agent/test_tool_runner.py`
