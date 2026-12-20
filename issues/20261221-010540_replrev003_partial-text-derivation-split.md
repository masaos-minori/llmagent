# Remove the duck-typed partial-text derivation the production turn path can no longer reach

## Priority
Medium

## Summary
`Orchestrator._execute_turn` derives `had_partial_text` in its `except BaseException` branch via `getattr(exc, "partial_text", "")`, but production LLM failures no longer reach that branch as partial-text-bearing exceptions: the workflow adapter converts them into a typed return value. The surviving duck-typed derivation is exercised only by tests that construct a shape production does not deliver. Align the derivation with the real failure taxonomy.

## Background
On the success path, `_execute_turn` already receives `returned_is_partial` from `WorkflowEngineAdapter.execute_turn`. Inside `scripts/agent/workflow_engine_adapter.py`, an LLM-stage failure raises `WorkflowStageFailure(..., is_partial=...)`, which the adapter's own handler consumes and reports through the typed tuple; `scripts/agent/llm_turn_runner.py` `_handle_llm_error` converts `LLMTransportError` into a fail `TurnResult` before any transport error can propagate. The only place `had_partial_text` is derived from the exception itself is the `except BaseException` branch in `scripts/agent/orchestrator.py`, and `tests/agent/test_orchestrator.py` exercises it by constructing a real `LLMTransportError` with `partial_text` — a shape the adapter prevents in production.

## Problem
Two derivations of the same audit signal (`had_partial_text` feeding turn audit's `partial_completion`) exist with different reachability, and a test pins audit behavior for an exception shape production cannot produce. Auditors reading `partial_completion` cannot tell whether it reflects production behavior or a test-only construction. The `getattr` form also conflicts with the repository's type-coercion policy in `rules/coding.md`.

## Reason for Change
Audit-signal honesty: a signal computed by duck-typing on an unreachable exception is drift, not coverage, and the typed adapter tuple already provides the same signal for the reachable path.

## Implementation Intent
First verify from current source whether any production exception reaching that branch can carry partial text. If none can, drop the `getattr` derivation in the `except BaseException` branch (record `had_partial_text = False` there) and change `tests/agent/test_orchestrator.py` to exercise partial-text reporting through the adapter-shaped path (`returned_is_partial` / `WorkflowStageFailure` semantics), not by raising a raw transport error at the orchestrator boundary.

## Target Files or Areas
- `scripts/agent/orchestrator.py` (`_execute_turn`)
- `tests/agent/test_orchestrator.py`
- `scripts/agent/workflow_engine_adapter.py` (behavior reference)

## Required Changes
- One derivation of `had_partial_text` on reachable paths.
- Tests assert partial-text audit behavior using the exception/result shapes production produces.
- No change to the audit record fields themselves.

## Constraints
- Compensation behavior (`boundary.rollback_partial_turn()`, `was_compensated`) unchanged.
- `ConversationPersistenceError` branch semantics unchanged.
- Audit field names and values unchanged; only their derivation source changes.

## Acceptance Criteria
- `rg` for `partial_text` under `scripts/agent/orchestrator.py` shows no duck-typed `getattr` derivation (or a typed `except` of a documented exception that production can raise, if verification finds one).
- Orchestrator tests exercise the adapter-shaped partial-text path and still assert `partial_completion` in the audit record.
- `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` reports no new finding.

## Testing Expectations
Targeted pytest on `tests/agent/test_orchestrator.py` and the workflow-adapter tests it leans on; no full-suite run.

## Documentation Impact
None by default. If audit documentation describes `partial_completion` as coming from the exception, keep it aligned with the chosen derivation.

## Out of Scope
The shutdown-window mechanics (issues/20261221-010539_replrev002_graceful-window-cancel-first.md); the adapter's stage-failure taxonomy itself; compensation semantics.

## Dependencies
- `rules/coding.md` type-coercion policy — the constraint that makes the `getattr` derivation non-compliant.
- `scripts/agent/workflow_engine_adapter.py` `WorkflowStageFailure` handling — the production shape the replacement must match.

## Unresolved Questions
- Whether any non-LLM production failure can still reach the `except BaseException` branch with partial text (`Needs confirmation`: trace adapter re-raise paths for non-`llm_failure` kinds before deleting the derivation).

## AI Implementation Instruction
Trace the adapter's reachable exception taxonomy first; only then simplify the orchestrator branch. If the trace shows a reachable partial-text-bearing exception, keep a narrow typed `except` for it instead of the `getattr`, and record which exception in the test names.

## Traceability
- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261221-010540
- **Related target files**: `scripts/agent/orchestrator.py`, `tests/agent/test_orchestrator.py`, `scripts/agent/workflow_engine_adapter.py`
