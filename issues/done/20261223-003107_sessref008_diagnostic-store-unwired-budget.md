# Record context-budget reasons through `DiagnosticStore.save_budget_reason`

## Priority
Low

## Summary
`DiagnosticStore.save_budget_reason` has no production caller, so context-budget evaluations are never recorded although the budget plan required it. Wire it at the enforcement point, unless the owner drops that requirement. Also remove the unread `session_id` attribute.

## Background
`plans/done/20261204-090845_amem007_context-budget-diagnostics.md` (REQ-009, REQ-010) added the writer to persist budget and reduction reasons as aggregate-only content. `implementations/done/20261204-102028_22_scripts_agent_commands_cmd_debug.py.md` recorded that it has no production caller and left a follow-up that was not filed. The placeholder `not tracked` rows of `/debug verbose` mentioned there were later removed (`issues/done/20261220-114226_cmdrev001_debug-placeholder-reason-rows.md`).

Verification 2026-12-23: **Corrected**.
- No production caller of `save_budget_reason` (tests only): confirmed.
- No diagnostics surface shows budget reasons: `/debug verbose` prints no budget row, and `DiagnosticStore.fetch` itself has no production caller. Stored diagnostic rows are read post mortem directly from `session_diagnostics`.
- Deleting the writer would contradict a requirement of a done plan, so wiring is the default.
- `self.session_id` is assigned and never read; no production construction passes `session_id`, but `tests/agent/test_regression_diagnostic_persist.py` does.

## Problem
A budget fail-closed (or any budget evaluation) leaves no record in `session_diagnostics`. The constructor's `session_id` parameter and attribute have no effect (Explicit in code).

## Reason for Change
A required post-mortem record is missing.

## Implementation Intent
Call `save_budget_reason` from `LLMTurnRunner._check_final_payload_budget` when the evaluation fails closed or would need a reduction, off the event loop like the other diagnostic writes, without letting a storage failure replace `ContextBudgetExceededError`. Do not add a `/debug` row (removed by cmdrev001).

## Target Files or Areas
- `scripts/agent/diagnostic_store.py`
- `scripts/agent/llm_turn_runner.py`
- `tests/agent/test_llm_turn_runner.py`
- `tests/agent/test_regression_diagnostic_persist.py`
- `tests/agent/test_diagnostic_store.py`
- `docs/23_agent/agent_10_05_operations-and-observability-monitoring.md`

## Required Changes
- Record the budget reason, per-category counts and stage reductions at the two raising branches that have an evaluation result.
- Add the `budget_reason` kind to the Diagnostic Kinds table.
- Remove the unread `session_id` parameter and attribute and update the tests that pass it.

## Constraints
Persisted diagnostics stay aggregate-only and encrypted as today; no `session_diagnostics` schema change. A diagnostic write failure must not change the turn outcome.

## Acceptance Criteria
- A turn that fails the budget check leaves one `budget_reason` row with aggregate content only, and still raises the same typed error when the write fails.
- No unread attribute remains.

## Testing Expectations
Production-path tests in the runner tests; existing diagnostic store security tests.

## Documentation Impact
Add the kind to the monitoring page.

## Out of Scope
Encryption and retention of diagnostics; `fetch`; `/debug` output.

## Dependencies
Do after `replref005` (context-budget gate extraction) if that lands first; it moves the call site. `memref002` concerns the same budget path.

## Unresolved Questions
Only if the owner wants to drop the amem007 persistence requirement instead of wiring it; otherwise none.

## AI Implementation Instruction
Wire; do not delete the writer without an explicit owner decision.

## Traceability
- **Workflow phase**: `python-code-review`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-003107
- **Related target files**: `scripts/agent/diagnostic_store.py`, `scripts/agent/llm_turn_runner.py`, `tests/agent/test_llm_turn_runner.py`, `tests/agent/test_regression_diagnostic_persist.py`, `tests/agent/test_diagnostic_store.py`, `docs/23_agent/agent_10_05_operations-and-observability-monitoring.md`
