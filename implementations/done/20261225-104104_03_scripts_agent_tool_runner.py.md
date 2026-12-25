## Goal
- Make the failed-round path in `scripts/agent/tool_runner.py` propagate a `ConversationPersistenceError` raised while finishing a round that is already failing, instead of logging and dropping it (`REQ-003`), and add the missing in-flight-exception test case to the companion test module.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Re-verified this cycle at HEAD `c0fee9eb4` after citation re-anchoring (Plan row evidence now reads `:565` and `:569`): in `execute_all_tool_calls` (through `execute_all_tool_calls`'s `BaseException` path), `except BaseException:` at `scripts/agent/tool_runner.py:565`, `try:` at `:566`, `await finish(ToolCallStopReason.ROUND_NOT_COMPLETED)` at `:567`, the swallowing handler `except Exception:  # noqa: BLE001 ...` at `:568` and `logger.exception("tool round completion failed")` at `:569`.
- `ConversationPersistenceError` is not imported or caught in `tool_runner.py` (`rg` this cycle) — the change is not yet implemented. Import insertion slot: the `agent.` group's `from agent.tool_run_recorder import (` block ends at `:59` (verified this cycle); `agent.turn_persistence` sorts after `agent.tool_run_recorder`, so the import goes after that block, keeping ruff/isort order with the following `agent.` imports.
- UNK-01 (non-blocking): three tests in `tests/agent/test_tool_runner.py` failed at the evidence revision (`76528f25faaa`) before any change and are not in `tools/known_test_failures_baseline.txt`; that file has since been modified. Resolution path fixed by the Plan: re-run `uv run pytest tests/agent/test_tool_runner.py -q` before implementation; if failures persist, treat them as pre-existing and file a separate issue — they do not block this cycle.
- Overlap judgment (frozen Plan Assumptions, re-confirmed this cycle): the `ctxasm001` Plan also targets `scripts/agent/tool_runner.py` (token limits); compatible — its code is already in HEAD (commit `1350d356b`) and this Plan changes only the failed-round path.
- Not gated: `tools/compute_plan_dependency_order.py` reports no blocking item for this Plan.
- File size: 22784 B at plan time, under the 32768 B module gate.

## Design decisions
- Plan Decision D-3 (swallow path): completion normally never replaces the round's exception; a persistence error is the one exception to that rule, because the turn has already been rolled back and no further attempt is valid. Python chains the original round exception as `__context__` (`AC-5`).

## Alternatives considered
- Re-raising the completion error only after re-raising the round exception manually — rejected: the plain `raise` inside the nested `try` already propagates the persistence error with `__context__` chaining; no manual chaining is needed.

## Implementation
### Target file
`scripts/agent/tool_runner.py`

### Procedure
1. Add a runtime import `from agent.turn_persistence import ConversationPersistenceError` after the `from agent.tool_run_recorder import (` block (ends `:59`), in ruff/isort order (`REQ-003`).
2. Inside the `except BaseException:` path (`:565`), insert `except ConversationPersistenceError:` followed by `raise` between `await finish(ToolCallStopReason.ROUND_NOT_COMPLETED)` (`:567`) and the generic `except Exception:` handler (`:568`): a persistence error from round completion now propagates out of `execute_all_tool_calls` carrying the in-flight round exception as `__context__` (`AC-5`).
3. Keep the generic handler and its log line `logger.exception("tool round completion failed")` (`:569`) unchanged for non-persistence completion failures, and keep the trailing `raise` of the original exception intact (`REQ-004`).

### Method
- One import line plus a two-line clause via Edit. No signature or schema change.

### Details
- `complete_round` persists tool rows through the boundary (`scripts/agent/tool_round_completion.py`, Plan Reference Files); the compensation inside `turn_persistence._fail_from_error` runs before the error is raised, so propagation here is what prevents the retry on compensated history.

### Companion test files
- `tests/agent/test_tool_round_completion.py`
  - Procedure: add an in-flight-exception case to the test class holding the existing `pytest.raises(ConversationPersistenceError)` case (near `tests/agent/test_tool_round_completion.py:406`): while a round exception is in flight, `complete_round` fails its write with `ConversationPersistenceError`; assert the persistence error propagates and `exc.__context__` is the original round exception (`AC-5`), reusing the class's `boundary`/ctx fixtures.
  - Validation: `uv run pytest tests/agent/test_tool_round_completion.py -q` passes and proves the propagation and chaining asserted by `AC-5`.

## Compatibility considerations
- Only the failed-round path changes (frozen overlap judgment with `ctxasm001`). `tests/agent/test_tool_runner.py` expectations are unaffected by the new clause except through UNK-01's pre-existing failures; the filtered run must show no new failure.

## Security considerations
- N/A: error-propagation control flow only.

## Rollback considerations
- Revert the single commit (import + clause + companion test).

## Validation plan
- New companion test proves `AC-5` (propagation plus `__context__` chaining).
- `uv run pytest tests/agent/test_tool_round_completion.py tests/agent/test_tool_runner.py -q` shows no new failure (after re-running per UNK-01).
- `uv run ruff check scripts tests`, `uv run mypy scripts`, `uv run lint-imports` clean.

## Completion criteria
- The tool-round path re-raises persistence errors with chaining intact, the companion test passes, non-persistence completion failures are still logged and dropped, and the validation sequence passes.

## Out of Scope
- The engine retry loop (document seq 01), the adapter wrap sites (document seq 02), the new workflow test module (document seq 04), the documentation page (document seq 06), `complete_round` internals, and compensation behavior in `scripts/agent/turn_persistence.py`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-run `tests/agent/test_tool_runner.py` and record the UNK-01 status before editing | Completed | 20261225-120529 | 20261225-120529 | UNK-01: 3 failures at `76528f25faaa`; file changed since — if still failing, pre-existing, file a separate issue UNK-01 closed: pytest tests/agent/test_tool_runner.py -q = 124 passed, 0 failures at HEAD c0fee9eb4 (the 3 failures at 76528f25faaa no longer reproduce; no separate issue needed) |
| 2 | Add the import, the re-raise clause, and the companion in-flight test case (`REQ-003`, `AC-5`) | Completed | 20261225-120529 | 20261225-121143 | Cycle baseline at `c0fee9eb4`: `:565` BaseException, `:567` finish call, `:568-569` swallow+log Edited scripts/agent/tool_runner.py: runtime import ConversationPersistenceError after the tool_state_rows block (the isort-correct slot; the doc text said after the tool_run_recorder block but agent.tool_scheduler/tool_state_rows sort before agent.turn_persistence - ruff I rules pass); except ConversationPersistenceError: raise inserted inside the nested finish try ahead of the generic swallow. Generic handler + log line unchanged (REQ-004). Companion: added TestCompleteRoundRoundAtomicity.test_inflight_round_exception_propagates_persistence_error to tests/agent/test_tool_round_completion.py - real boundary harness reused; deviation recorded: the boundary write is made to raise ConversationPersistenceError directly (the real harness injects sqlite3.OperationalError, which the boundary wraps with its own chaining, so it cannot carry the in-flight exception as __context__); assert persistence error propagates with __context__ is the in-flight KeyboardInterrupt (AC-5). Files: scripts/agent/tool_runner.py, tests/agent/test_tool_round_completion.py |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-125423 | 20261225-125423 | 3e: ruff format/check, mypy tool_runner, lint-imports 10 kept, taxonomy --changed no findings; combined run pytest tests/agent/test_tool_round_completion.py tests/agent/test_tool_runner.py -q = 137 passed no new failure. Row 3 stays In Progress until end-of-batch full run + diff-cover |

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
- **Requirement ID**: `REQ-003` (no swallow in the failed-round path)
- **Source issue**: issues/20261224-211806_sess001_persistence-failure-stage-retry.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-091615_sess001_persistence-failure-stage-retry.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-104104
- **Related target files**: `scripts/agent/tool_runner.py`, `tests/agent/test_tool_round_completion.py`
