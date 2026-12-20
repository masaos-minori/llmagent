# Remove the ordering work the production caller of _execute_with_dag discards

## Priority
Low

## Summary
`_execute_with_dag` flattens and sorts its results into declared-call order and returns them, but `execute_all_tool_calls` calls it without reading the return value; the order that actually persists is `complete_round`'s `_merge_in_declared_order`. The runner's sort exists only to support test assertions and mislabels ownership of the ordering guarantee.

## Background
`scripts/agent/tool_runner.py` `execute_all_tool_calls` calls `await _execute_with_dag(ctx, approved_calls, guard, state.collected, force_serial=..., dispatched=...)` with no assignment. `_execute_with_dag` ends with `results.sort(key=lambda r: call_order.get(r[0], 0))` and `return results`. The persistence owner is `scripts/agent/tool_round_completion.py` `complete_round`, which merges via `_merge_in_declared_order(tool_calls, [*state.collected.values(), *state.prep_failures])`. `rg` finds return-value reads of `_execute_with_dag` only in `tests/agent/test_tool_runner.py`.

## Problem
Two modules both implement "declared order" while only one owns the durable guarantee; a maintainer reading the runner would believe the runner's sort decides persisted order, and the tests pin a value production never consumes.

## Reason for Change
Single-owner clarity on the ordering contract is this repository's recurring architecture rule; duplicated ordering code that nothing reads is deletion-first material.

## Implementation Intent
Delete the flatten/sort/return from `_execute_with_dag` (return `None`), or — if the owner wants the runner to own order — make the production path consume the returned list instead of `complete_round` re-merging; the first option is smaller and matches current ownership. Move the ordering assertions to `tests/agent/test_tool_round_completion.py`.

## Target Files or Areas
- `scripts/agent/tool_runner.py` (`_execute_with_dag`, `_run_plan_batches`, `_run_group_calls`)
- `tests/agent/test_tool_runner.py`, `tests/agent/test_tool_round_completion.py`

## Required Changes
- `_execute_with_dag` no longer sorts/returns under the deletion route; its docstring states that persistence ordering is owned by `complete_round`.
- Ordering test claims relocated to the round-completion test module.

## Constraints
- The declared-order persistence guarantee itself unchanged (still proven by round-completion tests).
- `state.collected` insertion semantics unchanged.

## Acceptance Criteria
- `rg` shows no unused return-value computation in `_execute_with_dag`.
- Round-completion tests assert declared order.

## Testing Expectations
Targeted pytest on `tests/agent/test_tool_runner.py` and `tests/agent/test_tool_round_completion.py`. No full-suite run.

## Documentation Impact
None expected.

## Out of Scope
The merge algorithm itself; DAG scheduling semantics.

## Dependencies
- `issues/done/20261118-141420_toolrun001_round-completion-cancellation-window.md` (landed) — the round-completion ownership this issue reinforces.

## Unresolved Questions
- None blocking.

## AI Implementation Instruction
Deletion route by default. Do not restructure the DAG execution itself.

## Traceability
- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261221-025651
- **Related target files**: `scripts/agent/tool_runner.py`, `scripts/agent/tool_round_completion.py`
