## Goal
- Give the in-flight turn the graceful window before it is cancelled in the shutdown-first race branch of `ReplInputLoop._await_turn`, make the timeout report reachable for a cooperative turn, and bring the two documentation sentences that describe the current cancel-first shape back in line with shipped behavior.

## Priority
Medium

## Scope
- **In-Scope**: reorder the shutdown-first race branch so `asyncio.wait_for` is the single mechanism that owns the timeout cancellation; two new test cases; a wording update to the one sentence in each of the two documentation pages that describe this branch.
- **Out-of-Scope**: signal delivery to the loop, the duration of the window itself, cancellation-handler work extending the window (`issues/done/20261118-141420_toolrun001_round-completion-cancellation-window.md`), and `_guarded_turn`'s exception taxonomy.
- **Dependencies**: cliplc004 (archived, landed) defines the bounded window this branch must honor; no open dependency.

## Background
`scripts/agent/repl_input_loop.py` `_await_turn` races the dispatch task against the shutdown event (`:337-344`). In the shutdown-first branch (`:356-371`), the code runs `dispatch_task.cancel()` (`:363`) and only then `await asyncio.wait_for(dispatch_task, timeout=window)` (`:364`); awaiting an already-cancelled task returns `CancelledError` at once, so the sibling `except TimeoutError` report (`:367-368`) is unreachable for a cooperative turn. The claim that the handler is dead is true only for cooperative turns: it is reachable when the turn swallows `CancelledError`, and the existing test `test_uncooperative_turn_is_bounded_by_the_budget` (`tests/agent/test_repl_shutdown_machine.py:190-230`) already reaches it through that path (confirmed in Step 2). The other path (shutdown already set before the wait, `:374-385`) does the reverse correctly via `asyncio.wait_for(dispatch_task, timeout=bounded)`. `_graceful_window` documents "How long a running turn may finish for once shutdown began" (`:143-147`). `docs/23_agent/agent_02_runtime-architecture.md:158` and `docs/23_agent/agent_07_05_cli-and-commands-repl-io.md:47` describe the branch as "the in-flight dispatch is cancelled and the wait for that cancellation is bounded", which states the current cancel-first shape, not the window-first design.

## Problem
The graceful window is unimplemented on the branch that actually races shutdown for the common case: a cooperative turn in flight when shutdown fires is cancelled with zero elapsed time and no chance to finish, so the operator-facing "shutdown timeout" report this path exists to produce can never appear for it. The two documentation sentences match today's shipped behavior and will become inaccurate once the order is inverted.

## Reason for Change
The bounded-shutdown design recorded in `plans/done/20261124-095950_cliplc004_bounded-shutdown-machine.md` specifies a bounded finishing window; the cancel-first ordering silently removes that bound on the main race path, and the unreachable report branch hides the removal.

## Implementation Intent
In the shutdown-first race branch, await the dispatch task with `asyncio.wait_for(dispatch_task, timeout=window)` and report via `_log_graceful_shutdown_timeout` on `TimeoutError` (wait_for cancels the awaited task on timeout); treat `CancelledError` as the turn already finishing its cancellation. Keep the window value from the shared shutdown clock. Exactly one mechanism owns the cancellation.

## Requirements
- `REQ-001`: In the shutdown-first race branch, remove the pre-emptive `dispatch_task.cancel()` and let `asyncio.wait_for(dispatch_task, timeout=window)` be the single mechanism; the window is spent on the turn, not on an already-cancelled future.
- `REQ-002`: `TimeoutError` reports the window via `_log_graceful_shutdown_timeout` and is reachable for a cooperative turn; `CancelledError` continues to mean the turn already finished its cancellation (input-controller path), reported unchanged; the `_TurnFlow.BREAK` decision after the race and the `_graceful_window` source stay unchanged.
- `REQ-003`: Tests assert a turn still running when shutdown fires gets the window (elapsed not zero), is cancelled at its end, and produces the timeout log line; a turn that finishes inside the window is not reported as a timeout; existing shutdown-machine tests stay green.
- `REQ-004`: The two documentation sentences describing this branch state the window-first order.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/repl_input_loop.py` | Modify: invert the shutdown-first race branch so wait_for owns the timeout cancellation | REQ-001 requires the window to bound the turn before cancellation; the branch at `:363-371` cancels at `:365` before the wait at `:367` | REQ-001; REQ-002 | `scripts/agent/repl_input_loop.py` `_await_turn` `:363-371`: cancel-first, `TimeoutError` handler `:370-371` unreachable for cooperative turns; correct mirror in the already-set path `:374-385` (checked in Step 2) | `tests/agent/test_repl_shutdown_machine.py` | Verified |
| `tests/agent/test_repl_shutdown_machine.py` | Modify: add the two race-branch cases (window-bounded cooperative turn, in-window finish) | REQ-003 locks the new order; the existing race-branch test `test_uncooperative_turn_is_bounded_by_the_budget` `:190-230` reaches the timeout report only via a cancellation-swallowing turn | REQ-003 | `tests/agent/test_repl_shutdown_machine.py` `:190-230` (passes under both orders), `:240-295` "Turn cancelled" tests do not enter the race branch (checked in Step 2) | itself | Verified |
| `docs/23_agent/agent_02_runtime-architecture.md` | Modify: update the shutdown sentence to the window-first order | REQ-004; `:158` states "the in-flight dispatch is cancelled and the wait for that cancellation is bounded", which describes the pre-fix shape | REQ-004 | `docs/23_agent/agent_02_runtime-architecture.md:158` (checked in Step 2) | N/A: documentation only | Verified |
| `docs/23_agent/agent_07_05_cli-and-commands-repl-io.md` | Modify: update the same shutdown sentence to the window-first order | REQ-004; `:47` carries the same wording | REQ-004 | `docs/23_agent/agent_07_05_cli-and-commands-repl-io.md:47` (checked in Step 2) | N/A: documentation only | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/shutdown_budget.py` | The window value comes from `_budget.remaining()` through `_graceful_window` (`repl_input_loop.py:143-147`); the reorder must not touch the shared clock | REQ-001 |

## Acceptance Criteria
- AC-1 (REQ-001, REQ-002): A test with a cooperative turn in flight at shutdown asserts the turn ran up to the window (elapsed not zero) and `_log_graceful_shutdown_timeout` was called when it did not finish.
- AC-2 (REQ-002): A turn that finishes inside the window after shutdown fires is not reported as a timeout.
- AC-3 (REQ-003): Existing shutdown-machine tests stay green, including `test_uncooperative_turn_is_bounded_by_the_budget`.
- AC-4 (REQ-004): The two documentation sentences match the shipped order after the fix.
- AC-5 (REQ-001, REQ-003): `uv run ruff check` and the CI mypy form report no finding on the changed files; the validation gates pass for the changed docs.

## Tests
- REQ-003: targeted pytest on `tests/agent/test_repl_shutdown_machine.py` (the two new race-branch cases plus the existing window and "Turn cancelled" cases); no full-suite run.
- REQ-003: diff-scoped coverage applies to `scripts/` lines: no changed `scripts/` lines exist at HEAD, so the implementation diff must reach `--fail-under=90` per `rules/toolchain.md` section 7.
- Pins checked in Step 3: `tests/agent/test_repl_shutdown_machine.py:225` (`elapsed < 1.5`, passes under the new order because the window 0.3 bounds the turn), `:230` (`0.0 < reported <= 0.3`, unchanged), no test asserts a zero-latency cancel on the race branch.

## Documentation Impact
Two documentation sentences are modification targets (the `agent_02 :158` and `agent_07_05 :47` rows above): both currently describe the cancel-first shape and become inaccurate after the fix; the update is the wording confirmation the Issue asks for, with no new documentation content. `tools/run_validation_gates.py` runs the documentation metadata checker on the changed files.

## Assumptions
- The documentation updates are limited to the single affected sentence in each page; no other shutdown wording changes.
- Step 3a finding (probed on Python 3.13.5, `asyncio.wait_for` semantics): with the current order a cooperative turn ends with `CancelledError` at once (0.00 s) and no timeout report; with the window-first order it runs the full window and ends with `TimeoutError` (0.30 s for a 0.3 s window), which confirms REQ-001 and REQ-002. The new cooperative-turn test must therefore assert both the timeout warning and an elapsed time near the window, since only that combination fails under the old order.
- Step 3a finding (residual, not changed here): `wait_for` bounds a turn only through its own second cancellation. A turn that swallows every `CancelledError` and keeps running is not bounded in either order (probe: 2.95 s cancel-first, 2.99 s window-first, window 0.3 s). `test_uncooperative_turn_is_bounded_by_the_budget` passes because its cleanup is one `sleep`, which the second cancel interrupts. This stays under the Out-of-Scope item on cancellation-handler work; a hard bound is a candidate for a separate Issue.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | The Issue's `Needs confirmation` item: whether any turn-cancellation timing test relies on the current cancel-first order | None remains — resolved during planning by inspecting `tests/agent/test_repl_shutdown_machine.py`: no test enters the race branch with a cooperative turn; `test_uncooperative_turn_is_bounded_by_the_budget` passes under both orders, and the "Turn cancelled" tests `:240-295` do not enter the race branch | Resolved; recorded for provenance | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/repl_input_loop.py` | Modify | Medium | 11 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_repl_shutdown_machine.py` | Modify | Low | 4 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_02_runtime-architecture.md` | Modify | Low | 6 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_07_05_cli-and-commands-repl-io.md` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |

## Design
- Architecture (Step 3 Path B): internal reorder of one private branch in `_await_turn`; no symbol rename, no new import edge, no boundary contract change. The 6 importers of `agent.repl_input_loop` call `ReplInputLoop` through `repl.py` and the tests; none reads the branch internals. The issue was provisional Path A (2 files) and reclassified to Path B at Step 3 because the documentation verification produced two additional modification targets (4 files total).
- Consumer scan: not triggered by `workflow-edge.md` (no changed public API, shared constant, rename, or deletion); the direct consumer scan for the module shows only `scripts/agent/repl.py` plus tests, and their behavior is unchanged except the intended race-branch fix.
- Predictable fallout: module size `repl_input_loop.py` 19674 B, below the 32768 B gate, no split row; pinned counts — `tests/agent/test_repl_shutdown_machine.py:225` (`elapsed < 1.5`) and `:230` (window report bounds) both hold under the new order; no tool inventory or covered instruction file change.
- Historical analysis: 30-day churn 11 (`repl_input_loop.py`), 4 (`test_repl_shutdown_machine.py`), 6 (`agent_02`), 3 (`agent_07_05`).
- Operational dependency inspection: no MCP server, DB, port, or package change; not applicable. Persisted-schema check: not applicable.

## Implementation steps
1. **Phase 1: Core Logic Implementation**
   - [ ] Invert the shutdown-first race branch of `ReplInputLoop._await_turn`: remove the pre-emptive `dispatch_task.cancel()`, await with `asyncio.wait_for(dispatch_task, timeout=window)`, keep the `TimeoutError` report and the `CancelledError` pass path (REQ-001; REQ-002; `scripts/agent/repl_input_loop.py`).
2. **Phase 2: Tests**
   - [ ] Add the cooperative-turn race case (window bounds the turn, timeout line reported) and the in-window finish case (no timeout report) (REQ-003; `tests/agent/test_repl_shutdown_machine.py`).
3. **Phase 3: Documentation**
   - [ ] Update the shutdown sentence in `docs/23_agent/agent_02_runtime-architecture.md` `:158` and `docs/23_agent/agent_07_05_cli-and-commands-repl-io.md` `:47` to the window-first order (REQ-004).
4. **Phase 4: Deployment & Verification**
   - [ ] Hand-off to `skills/deploy/SKILL.md`: the change is committed and pushed first, and deploying is the user's decision (approval gate); then run targeted pytest on `tests/agent/test_repl_shutdown_machine.py` and the fast validation gates for the changed files (REQ-003; REQ-004; `scripts/agent/repl_input_loop.py`, `tests/agent/test_repl_shutdown_machine.py`, `docs/23_agent/agent_02_runtime-architecture.md`, `docs/23_agent/agent_07_05_cli-and-commands-repl-io.md`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/repl_input_loop.py` | Unit (async race with a small window) | `uv run pytest tests/agent/test_repl_shutdown_machine.py` | New cases pass: window bounds the cooperative turn, timeout line reported, in-window finish not reported |
| `tests/agent/test_repl_shutdown_machine.py` | Unit (self) | `uv run pytest tests/agent/test_repl_shutdown_machine.py` | Existing shutdown-machine tests stay green |
| All changed files | Static checks + doc metadata | `uv run python tools/run_validation_gates.py` | ruff and mypy clean; diff-cover reaches `--fail-under=90` on changed `scripts/` lines; doc checker passes on the two changed pages |

## Risks
- **Risk**: a cooperative turn that previously died immediately at shutdown now can run up to the window, lengthening shutdown time on this path → **Mitigation**: this is the intended design bound from cliplc004; the window continues to come from the shared shutdown clock, so the bound is already configured by `shutdown_deadline_seconds`.
- **Risk**: `wait_for` on a future that completes with `CancelledError` before the window ends must still route through the unchanged `CancelledError` path → **Mitigation**: the `CancelledError` handler stays as a pass-through to the existing flow; AC-3 keeps the "Turn cancelled" tests green.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Invert the shutdown-first race branch | In Progress | — | — |  |
| 2 | Add the two race-branch test cases | In Progress | — | — |  |
| 3 | Update the two documentation sentences | In Progress | — | — |  |
| 4 | Deploy hand-off and targeted verification | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261222-101726_01_scripts_agent_repl_input_loop.py.md | 1,4 | Procedure | Superseded | — | — |
| implementations/20261222-101726_03_docs_23_agent_agent_02_runtime-architecture.md.md | 3,4 | Procedure | Superseded | — | — |
| implementations/20261222-101726_04_docs_23_agent_agent_07_05_cli-and-commands-repl-io.md.md | 3,4 | Procedure | Superseded | — | — |

## Withdrawal
Withdrawn on 2026-12-22 before implementation. The premise (the graceful window should let a cooperative turn finish) contradicts the documented, test-pinned design: `docs/23_agent/agent_02_runtime-architecture.md` and `agent_07_05_cli-and-commands-repl-io.md` state that the in-flight dispatch is cancelled and the wait for that cancellation is bounded, and `tests/agent/test_repl.py::TestMidTurnSignalIsBounded` pins a cooperative turn ending without a timeout warning. A window-first trial passed `test_repl_shutdown_machine.py` but failed four `test_repl.py` tests. The Plan's check had read only `test_repl_shutdown_machine.py`. Residual, not changed: the `_graceful_window` docstring says "may finish for" while the mid-turn branch uses it as the cancellation-unwind bound.

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261221-010539_replrev002_graceful-window-cancel-first.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261221-095651
- **Evidence revision**: 9f687a55ed489b2de5dddf1718ef1e8cead41e42
- **Related target files**: `scripts/agent/repl_input_loop.py`, `tests/agent/test_repl_shutdown_machine.py`, `docs/23_agent/agent_02_runtime-architecture.md`, `docs/23_agent/agent_07_05_cli-and-commands-repl-io.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes; cancel-first verified at `scripts/agent/repl_input_loop.py:365-367` | `scripts/agent/repl_input_loop.py` | Phase 1 | AC-1 | Validation plan row 1 | Confirmed by repository evidence |
| REQ-002 | Required Changes + Constraints; unreachable report for cooperative turns verified at `:370-371`, reachable only via cancellation-swallowing turns (`tests/agent/test_repl_shutdown_machine.py:190-230`) | `scripts/agent/repl_input_loop.py` | Phase 1 | AC-1, AC-2 | Validation plan row 1 | Confirmed by repository evidence |
| REQ-003 | Testing Expectations + Acceptance Criteria; existing pins `:225` `:230` checked in Step 3 | `tests/agent/test_repl_shutdown_machine.py` | Phase 2 | AC-3 | Validation plan row 2 | Explicit in issue |
| REQ-004 | Documentation Impact; both sentences verified at `docs/23_agent/agent_02_runtime-architecture.md:158`, `docs/23_agent/agent_07_05_cli-and-commands-repl-io.md:47` | `docs/23_agent/agent_02_runtime-architecture.md`, `docs/23_agent/agent_07_05_cli-and-commands-repl-io.md` | Phase 3 | AC-4 | Validation plan row 3 | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261222-101726 -->
