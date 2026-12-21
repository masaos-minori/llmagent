# Derive the round stop reason from the guard instead of hardcoding GUARD_STOP

## Priority
Low

## Summary
`execute_all_tool_calls` always finishes the normal path with `finish(ToolCallStopReason.GUARD_STOP)` regardless of whether any guard actually stopped the round. The label is correct today only because guard activation is currently the sole way a round ends with unanswered declared ids; any future early-exit path would write a false "stopped by a loop guard" row into history and the persisted batch.

## Background
`scripts/agent/tool_runner.py` `execute_all_tool_calls` ends its normal path with `await finish(ToolCallStopReason.GUARD_STOP)`. The signals that a guard fired — `_run_group_calls`'s `if guard.scan_empty_result_repeat(): break` and `_run_plan_batches`'s post-batch `break` — are not carried to `finish`. `scripts/agent/tool_result_pairing.py` `pair_round_results` applies `_STOP_TEXT[stop_reason]` to every unanswered id, so the text "Tool call not executed: the round was stopped by a loop guard." is written based on a constant. Today scheduler validation (`build_execution_groups` raising `DuplicateToolCallIdError` / `MissingToolSpecError`) means only guard activation leaves unanswered ids, so the label is accidentally true.

## Problem
The stop-reason vocabulary is asserted without evidence: the data flow cannot distinguish guard-stopped from otherwise-stopped rounds, so the false-fact risk activates the moment a second early-exit reason is added.

## Reason for Change
History rows and audit-visible text should state established facts; a hardcoded reason is a latent mislabel on a persistence path, matching the repository's pattern of deriving reported state from the mechanism that produced it.

## Implementation Intent
Give `ToolLoopGuard` a `stop_reason()` (or fired-flag) updated where its breaks happen; `execute_all_tool_calls` passes that value to `finish(...)`; when no guard fired and no ids are unanswered, `finish` runs with no synthesized rows (the current pairing already synthesizes only for unanswered ids, so the guard check only guards the reason text).

## Target Files or Areas
- `scripts/agent/tool_runner.py` (`execute_all_tool_calls`, `_run_group_calls`, `_run_plan_batches`)
- `scripts/agent/tool_loop_guard.py`
- `scripts/agent/tool_result_pairing.py` (consumer, reference)
- `tests/agent/test_tool_runner.py`

## Required Changes
- Guard-fired state produced where the breaks occur.
- `finish(...)` receives the derived reason; a test asserts no guard text appears when no guard fired.

## Constraints
- `ToolCallStopReason` members and existing stop texts unchanged.
- Pairing behavior for genuinely guard-stopped rounds unchanged.

## Acceptance Criteria
- A round ending with unanswered ids but no guard firing cannot be labeled `GUARD_STOP` (test-locked).
- Existing guard-stop tests stay green.

## Testing Expectations
Targeted pytest on `tests/agent/test_tool_runner.py` and the pairing tests. No full-suite run.

## Documentation Impact
If tool-execution docs describe the stop-reason vocabulary, confirm they stay accurate (no change expected).

## Out of Scope
`ROUND_INFLIGHT` keep-or-remove (issues/20261221-025649_mcpcallrev001_docs-cancellation-drift.md); guard threshold tuning.

## Dependencies
- `issues/done/20261101-073525_dupcallid001_duplicate-call-id-misexecution.md` (landed) — the preparation-side rejection that keeps the current label accidentally true.

## Unresolved Questions
- None.

## AI Implementation Instruction
Smallest change: a fired-flag on the guard suffices; do not generalize the stop-reason taxonomy.

## Traceability
- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261221-025652
- **Related target files**: `scripts/agent/tool_runner.py`, `scripts/agent/tool_loop_guard.py`, `scripts/agent/tool_result_pairing.py`
