## Goal

- Add one test to `tests/agent/test_repl.py` that builds a `ReplInputLoop` with an injected controller and asserts the loop uses it instead of the shared instance, and asserts the default construction still resolves the shared instance (REQ-003: the injection seam must be asserted on both halves).

## Scope
**Release unit**: N/A: not part of a release unit

- **In-Scope**: one new test function in `tests/agent/test_repl.py` and the file's `agent.repl_input_controller` import line.
- **Out-of-Scope**: the seam code itself (procedure document `implementations/20261219-235452_01_scripts_agent_repl_input_loop.py.md`), the existing autouse reset fixture, and every other test in the file.

## Assumptions

- The test is written first (Plan Phase 1) and is red against the current `__init__` (`TypeError: unexpected keyword argument 'controller'`); it turns green only after row 1's parameter lands. The red state is the expected intermediate, not a defect.
- The autouse `_isolate_shared_reader` fixture already calls `reset_input_controller()` around every test, so `get_input_controller()` returns the fresh shared instance the new test can compare identity against.
- The overlap with the replrev001 Plan on this file is compatible: that Plan adds the unbound-`_dispatch_line` test and pins the two `_repl_loop` messages in different test functions (its procedure: `implementations/20261219-234443_03_tests_agent_test_repl.py.md`), touching no fixture or construction this file uses (recorded in both Plans' Assumptions; the `check_plan_target_overlaps.py` finding is judged here).

## Design decisions

- Assert identity (`is`), not equality: the seam's contract is "uses the injected object" and "defaults to the one shared object", both of which are identity properties today.
- Plain synchronous test function: constructing the loop needs no event loop, so no asyncio marker is added.

## Alternatives considered

- Monkeypatching `get_input_controller` to prove the call: rejected; identity against `get_input_controller()` under the reset fixture asserts the same fact without patching production names.

## Implementation
### Target file
`tests/agent/test_repl.py`

### Procedure
1. Extend the existing import line `from agent.repl_input_controller import reset_input_controller` to also import `ReplInputController` and `get_input_controller`.
2. After the helpers section (module level, near the loop-level constructions), add `def test_input_loop_uses_injected_controller() -> None:` that: builds `injected = ReplInputController()`; builds `loop = ReplInputLoop(MagicMock(), MagicMock(), shutdown_event=None, controller=injected)`; asserts `loop._input is injected`; builds a second loop without `controller` and asserts its `_input is get_input_controller()`.

### Method
- New standalone test function using the file's existing MagicMock construction pattern; no fixture changes.

### Details
- `ReplInputLoop` is already imported at module level (`from agent.repl_input_loop import ReplInputLoop`).
- The second construction proves the default half of AC-2 with the same call shape the production construction and the six existing test constructions use.

## Compatibility considerations

- The new import additions are used, so no lint finding is introduced; no existing test's construction changes.

## Security considerations

- N/A: test code only.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

- Before row 1 lands: `uv run pytest tests/agent/test_repl.py -q` shows the new test failing with `TypeError` (expected red, Plan Phase 1).
- After it: the same command passes, and `uv run pytest tests/agent/test_repl.py tests/agent/test_repl_shutdown_machine.py tests/agent/test_repl_error_handling.py tests/agent/test_agent_repl_tool_exec.py -q` passes with the previous count plus the new test (Plan Phase 2).
- `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` covers the changed `scripts/agent/repl_input_loop.py` `__init__` lines (Plan Phase 4, AC-6).

## Completion criteria

- The new test asserts both halves of the seam (injected wins; default is the shared instance) and passes after row 1's parameter lands.

## Out of Scope

- Changes to production code (row 1's document).
- The replrev001 Plan's guard-message tests in this file (that Plan's own procedure documents them).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the injected-controller test and the import additions | Completed | 20261220-082755 | 20261220-082755 | Plan Phase 1; write before row 1's edit, record the red run Changed files: tests/agent/test_repl.py; red recorded (1 failed / 104 passed), green 171 passed after row 1 |
| 2 | Add or update tests per Validation plan | N/A | — | — | This document's target is the test file itself |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261220-083615 | 20261220-083615 | Red recording, then green after row 1; coverage per Validation plan |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | No `docs/` change for this row |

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
- **Requirement ID**: `REQ-003` (injection seam pinned by a test)
- **Source issue**: `issues/20261219-215120_replrev003_repl-compat-fallbacks.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261219-232936_replrev003_repl-compat-fallbacks.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-235452
- **Related target files**: `tests/agent/test_repl.py`
