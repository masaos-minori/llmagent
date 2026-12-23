## Goal
A context-budget refusal that has an evaluation result is recorded in `session_diagnostics` before the typed error is raised (REQ-001, REQ-002, REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit
- In scope: `scripts/agent/context_budget_gate.py`.
- Out of scope: Tokenizer-failure and unresolved-window raises (no evaluation result), and the budget rules.

## Assumptions
- The gate extraction (replref005) and the runner refactor (replref004) are implemented, so `scripts/agent/context_budget_gate.py` exists and holds the only enforcement point `check_final_payload_budget`.
- The Owner decision (wire the writer) is recorded in the Plan Design; tokenizer-failure and unresolved-window raises have no evaluation result and write no row.

## Design decisions
- Wire the existing writer at the enforcement point; delete the unread constructor parameter.

## Alternatives considered
N/A: the Plan Design recorded the owner decision and the rejected alternative.

## Implementation
### Target file
`scripts/agent/context_budget_gate.py`

### Procedure
Add the private coroutine `_record_budget_reason` (new) and await it before each of the two `raise ContextBudgetExceededError` statements that follow `evaluate_budget` in `check_final_payload_budget`.

### Method
Edit the file.

### Details
- `async def _record_budget_reason(ctx, result: BudgetResult, reason: str) -> None`: return when `ctx.diagnostics is None`; otherwise `await asyncio.to_thread(ctx.diagnostics.save_budget_reason, ctx.session.session_id, reason=reason, counts=result.counts, reductions=result.reductions)` inside `try` / `except Exception` (justified `noqa: BLE001`) that logs a warning `Failed to persist budget_reason diagnostic for %s` with `exc_info=True`.
- Branch `result.fail_closed`: record with `result.reason`, then raise as before.
- Branch `tokens_reduced`: record with `REASON_IRREDUCIBLE_OVERFLOW`, then raise as before.
- A fitting payload reaches no record call. Add `import asyncio` and `import logging` with a module logger.

### Companion test files
- `tests/agent/test_llm_turn_runner.py`
  - Procedure: In `TestPayloadBudgetEnforcement` add cases: an oversized payload through `_stream_llm` leaves one `save_budget_reason` call with the session id, reason, counts, and reductions; the would-need-reduction branch records `REASON_IRREDUCIBLE_OVERFLOW`; a writer that raises still yields the same `ContextBudgetExceededError` and logs a warning; a fitting payload and `ctx.diagnostics = None` make no call.
  - Validation: `uv run pytest tests/agent/test_llm_turn_runner.py -q -p no:randomly`: pass.

## Compatibility considerations
Raised errors, counts, and reasons are unchanged; the only addition is one best-effort row per refusal.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/test_llm_turn_runner.py -q -p no:randomly`: pass.
- `uv run mypy scripts/agent/context_budget_gate.py`: no issue.
- `uv run python tools/check_module_size.py`: ok.
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-1`, `AC-2`, `AC-3`: one writer call per refused payload, a failing writer still yields the same typed error, a fitting payload or a `None` store makes no call.

## Out of Scope
- Tokenizer-failure and unresolved-window raises (no evaluation result), and the budget rules.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-123716 | 20261223-123716 | Implemented; gates and tests/agent pass |
| 2 | Run the targeted tests and the checkers per Validation plan | Completed | 20261223-123716 | 20261223-123716 | Implemented; gates and tests/agent pass |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-123716 | 20261223-123716 | Implemented; gates and tests/agent pass |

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
- **Requirement ID**: REQ-001, REQ-002, REQ-003
- **Source issue**: issues/20261223-003107_sessref008_diagnostic-store-unwired-budget.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-015439_sessref008_diagnostic-store-unwired-budget.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-123447
- **Related target files**: `scripts/agent/context_budget_gate.py`, `tests/agent/test_llm_turn_runner.py`
