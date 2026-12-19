## Goal

- Add an optional `controller` parameter to `ReplInputLoop.__init__` that defaults to the process-shared controller, and state the budget-fallback contract in the class docstring (REQ-003: the shared controller gains an injection seam mirroring `SignalHandler`; REQ-001: the `budget=None` keep decision is recorded where the fallback lives).

## Scope
**Release unit**: N/A: not part of a release unit

- **In-Scope**: `ReplInputLoop.__init__` (parameter and the `self._input` assignment) and the `ReplInputLoop` class docstring in `scripts/agent/repl_input_loop.py`.
- **Out-of-Scope**: `scripts/agent/repl.py` (the production construction at `scripts/agent/repl.py:94-96` stays unchanged, AC-2), the shared accessor itself (row 3's document), and every guard or method body outside `__init__`.

## Assumptions

- Owner decisions (Plan UNK-003, non-blocking, resolved with the recommended option): the `budget=None` case stays a documented "no budget configured" contract; the shared controller instance is kept (no per-loop instantiation). Recorded in Unknowns: making `budget` required would be a separate follow-up touching the coordinator constants and seven test constructions.
- The seam mirrors `SignalHandler`: an injected field with fallback to the accessor (`scripts/agent/signal_handler.py:98,110-112`); the loop resolves once at construction because it reads the controller in more than one method.
- The overlap on this file with the replrev001 and replrev002 Plans is compatible: replrev001 edits only the three `RuntimeError` message strings at `scripts/agent/repl_input_loop.py:287`, `scripts/agent/repl_input_loop.py:419` and `scripts/agent/repl_input_loop.py:421` (its procedure: `implementations/20261219-234443_01_scripts_agent_repl_input_loop.py.md`), replrev002 edits `_report_degraded_refusal` at `scripts/agent/repl_input_loop.py:154` and its call site (its procedure: `implementations/20261219-235139_01_scripts_agent_repl_input_loop.py.md`); none of those touch `__init__` or the class docstring (recorded in all three Plans' Assumptions; the `check_plan_target_overlaps.py` finding is judged here).
- The injected-controller test is written first (Plan Phase 1) and is red against the current `__init__` until this document's parameter lands (companion procedure document `implementations/20261219-235452_07_tests_agent_test_repl.py.md`).

## Design decisions

- The parameter is keyword-only and additive: `controller: ReplInputController | None = None` placed after `budget` in the keyword-only block; the default resolves exactly today's `get_input_controller()` call, so every existing construction (seven in tests, one in `scripts/agent/repl.py`) behaves identically.
- The keep decision for item 1 is stated in the class docstring's Shutdown coordination block as a contract sentence, not as a code comment at each use, because the three use sites (`_accepts_work`, `_graceful_window`, `_report_shutdown_refusal`) all read the same `self._budget`.

## Alternatives considered

- Per-loop `ReplInputController()` instantiation: rejected; the four production call sites must share one instance so a cancel affects every prompt path (Plan Design; `scripts/agent/signal_handler.py`, `scripts/agent/commands/cmd_session.py`, `scripts/agent/tool_approval.py` read the same shared object).
- Resolving the injected controller lazily per read (like `SignalHandler._controller_obj()`): rejected for the loop because it reads the controller in more than one method; resolving once at construction keeps those reads identical (Plan Design).

## Implementation
### Target file
`scripts/agent/repl_input_loop.py`

### Procedure
1. In `__init__`, add `controller: "ReplInputController | None" = None` as the last keyword-only parameter after `budget`.
2. Replace `self._input: ReplInputController = get_input_controller()` with `self._input: ReplInputController = controller if controller is not None else get_input_controller()`.
3. In the class docstring's Shutdown coordination block, extend the budget bullet with the keep decision: when no budget is attached, the graceful window is the loop's own `_GRACEFUL_TIMEOUT_S`, and a `budget=None` loop is a supported no-budget-configured construction, not a legacy path.

### Method
- Additive optional parameter plus a ternary at the single assignment; the `get_input_controller` import stays used for the default. No signature of any other method changes.

### Details
- `ReplInputController` is already imported in the module (used by `self._input`'s annotation); a forward-reference string annotation matches the file's existing style for context types.
- The class docstring currently ends its Shutdown coordination block with "the graceful window is its remaining deadline rather than a window owned here"; the added sentence must not contradict it: it states the no-budget branch of the same policy.

## Compatibility considerations

- AC-5 (Plan): no deletion — `rg -n "_GRACEFUL_TIMEOUT_S|get_input_controller" scripts/agent/repl_input_loop.py` still reports the constant and the accessor call (now behind the fallback).
- The shared accessor's own contract is unchanged; `scripts/agent/signal_handler.py`, `scripts/agent/commands/cmd_session.py` and `scripts/agent/tool_approval.py` keep calling `get_input_controller()` directly.

## Security considerations

- N/A: constructor parameter only; no new external input reaches the loop (a caller-supplied controller is by definition trusted construction wiring, the same shape `SignalHandler` already accepts).

## Rollback considerations

- N/A: revert the commit; the parameter is additive so any caller built against the new signature keeps working if it is removed again without passing `controller`.

## Validation plan

- After the companion test document lands: `uv run pytest tests/agent/test_repl.py -q` shows the injected-controller test green (Plan Phase 2, AC-2).
- `uv run pytest tests/agent/test_repl.py tests/agent/test_repl_shutdown_machine.py tests/agent/test_repl_error_handling.py tests/agent/test_agent_repl_tool_exec.py -q` passes with unchanged REPL behavior (Plan Phase 2).
- `rg -n "ReplInputLoop\(" scripts/agent/repl.py` shows the production construction unchanged (AC-2).
- `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` covers the changed `__init__` lines (Plan Phase 4, AC-6).

## Completion criteria

- `ReplInputLoop.__init__` accepts `controller` and defaults to the shared instance, the class docstring states the no-budget contract, the companion test asserts both halves, and the production construction in `scripts/agent/repl.py` is unchanged.

## Out of Scope

- Deleting the shared accessor or instantiating per-loop controllers.
- Making `budget` a required parameter (Plan UNK-003 follow-up).
- The replrev001 and replrev002 message and signature edits to this file (their own procedure documents).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the `controller` parameter and the fallback resolution; add the budget-fallback sentence to the class docstring | Completed | 20261220-082810 | 20261220-082922 | Plan Phase 2; execute after the companion red test lands (Plan Phase 1) Changed files: scripts/agent/repl_input_loop.py; controller param added, ternary at self._input, class docstring bullet extended |
| 2 | Add or update tests per Validation plan | N/A | — | — | Test change belongs to `implementations/20261219-235452_07_tests_agent_test_repl.py.md` |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261220-083615 | 20261220-083615 | Plan Phase 4; includes AC-5 rg set and coverage |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | The docs statement for this Plan belongs to row 6's document (coordinator constants) |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker | N/A: no blocker | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-003` (controller injection seam); `REQ-001` (budget-fallback decision recorded); `REQ-006` (no deletion)
- **Source issue**: `issues/20261219-215120_replrev003_repl-compat-fallbacks.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261219-232936_replrev003_repl-compat-fallbacks.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-235452
- **Related target files**: `scripts/agent/repl_input_loop.py`
