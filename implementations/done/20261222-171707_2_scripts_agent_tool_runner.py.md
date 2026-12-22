## Goal
Make the round's stop reason derived: the runner clears the guard's round flag at the start of each round, sets it where a scan trips, and passes `guard.round_stop_reason()` to the final `finish()` instead of the constant `ToolCallStopReason.GUARD_STOP` (REQ-002; REQ-003; REQ-004).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Document 1 (earlier `seq`) adds `begin_round`, `mark_fired`, and `round_stop_reason` to `ToolLoopGuard`; the runner imports the guard only under `TYPE_CHECKING` (`scripts/agent/tool_runner.py:73`) and that stays so (REQ-005).
- Adversarial correction recorded in the Plan (Step 3a): the flag is round-scoped, so `begin_round()` runs at the start of `execute_all_tool_calls`; an empty batch returns before any trip and needs no clear.
- Mcpcallrev003's procedure (`implementations/20261222-171501_1_scripts_agent_tool_runner.py.md`) rewrites the same two helpers to return `None`; this document adds one `guard.mark_fired()` line inside each existing trip branch and is independent of whether it lands before or after it. Locate the branches by their `if guard.scan_empty_result_repeat():` text, not by line number.
- The change is behavior-preserving at HEAD: no reachable round has unanswered ids without a trip, so the new tests inject the no-trip shape by patching `agent.tool_runner._execute_with_dag`.

## Design decisions
- Both trip sites keep their `break`; `guard.mark_fired()` is called immediately before it, so the flag is true exactly when a scan stopped the round.
- The exception path (`except BaseException`) keeps `finish(ToolCallStopReason.ROUND_NOT_COMPLETED)` unchanged; only the normal-path call changes.

## Alternatives considered
- Derive at the end with a fresh `scan_empty_result_repeat()`: simpler, but it also reads true when the threshold is first reached by the last call, and it ties the label to counts rather than to the stop that happened; not chosen.

## Implementation
### Target file
`scripts/agent/tool_runner.py`

### Procedure
- In `execute_all_tool_calls` call `guard.begin_round()` once per round, right after the `if not tool_calls:` early return and before `state = RoundState(...)`.
- In `_run_group_calls` and `_run_plan_batches`, call `guard.mark_fired()` inside the existing `if guard.scan_empty_result_repeat():` branch, immediately before the `break`.
- Replace the final `await finish(ToolCallStopReason.GUARD_STOP)` with `await finish(guard.round_stop_reason())`.

### Method
- The new tests in `TestMidRoundGuardStop`: (1) patch `agent.tool_runner._execute_with_dag` to an async no-op, run one declared call through `execute_all_tool_calls` with a fresh guard, and assert the saved row text contains `did not complete` and not `stopped by a loop guard`; (2) trip the guard in a first round (reuse the existing three-call setup), then run a second round on the same guard with `_execute_with_dag` patched to a no-op and assert the second round's row is the round-not-completed text, proving `begin_round()` cleared the flag.

### Details
- Both existing guard tests additionally assert `guard.round_stop_reason() is ToolCallStopReason.GUARD_STOP` after the round; their other assertions stay untouched.
- `rg "finish\(ToolCallStopReason.GUARD_STOP\)" scripts` must report nothing afterwards.

### Companion test files
- `tests/agent/test_tool_runner.py`
  - Procedure: add `test_round_without_a_trip_is_not_labelled_a_guard_stop` (new) and `test_flag_from_an_earlier_round_does_not_label_a_later_round` (new) to `TestMidRoundGuardStop`, and assert `guard.round_stop_reason() is ToolCallStopReason.GUARD_STOP` in the two existing guard tests.
  - Validation: `uv run pytest tests/agent/test_tool_runner.py -q -k MidRoundGuardStop`.

## Compatibility considerations
N/A: no observable change at HEAD (a guard-stopped round still writes the guard text; no other round leaves unanswered ids); no stop-reason member or text changes.

## Security considerations
N/A: no input, path, or trust boundary changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/test_tool_runner.py tests/agent/test_tool_loop_guard.py tests/agent/test_tool_result_pairing.py tests/agent/test_tool_round_completion.py -q`.
- `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports`, `uv run python tools/run_validation_gates.py`; diff-cover `--fail-under=90` on the changed `scripts/` lines.

## Completion criteria
- `finish()` receives the derived reason and no literal `GUARD_STOP` call remains (AC-2); both trip sites mark activation and the round start clears it (AC-1); the two new tests pass and show no-trip and stale-flag rounds never produce the guard text (AC-4); existing guard, pairing, and round-completion pins pass unchanged (AC-3).

## Out of Scope
- The guard methods (document 1), `ToolCallStopReason` members and texts, the pairing algorithm, and the cancelled-round partition in `complete_round`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Call `begin_round()` at the start of `execute_all_tool_calls`, mark activation at the two trip sites, and pass the derived reason to `finish()` | Completed | 20261222-215755 | 20261222-215755 | Implemented 2026-12-22; targeted tests, gates, diff-cover passed |
| 2 | Add the no-trip negative test and the stale-flag second-round test, and assert activation on the two guard tests | Completed | 20261222-215755 | 20261222-215755 | Implemented 2026-12-22; targeted tests, gates, diff-cover passed |
| 3 | Run the validation sequence (`rules/toolchain.md`): targeted pytest, ruff, mypy, lint-imports, fast gates, diff-cover | Completed | 20261222-215755 | 20261222-215755 | Implemented 2026-12-22; targeted tests, gates, diff-cover passed |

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
- **Requirement ID**: `REQ-002` (derived reason at `finish()`), `REQ-003` (guard rounds unchanged), `REQ-004` (negative-case tests), `REQ-005` (no runtime import of the guard)
- **Source issue**: issues/20261221-025652_mcpcallrev004_always-guard-stop-reason.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-111717_mcpcallrev004_always-guard-stop-reason.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-171707
- **Related target files**: `scripts/agent/tool_runner.py`, `tests/agent/test_tool_runner.py`
