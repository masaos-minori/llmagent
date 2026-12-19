## Goal

- Add a unit test for the unbound-`_dispatch_line` guard and pin the two existing unbound-`_repl_loop` guard tests to the corrected `bind()` message text, so every changed guard line in `scripts/agent/repl_input_loop.py` is executed and asserted (REQ-003: the corrected messages must be pinned by tests).

## Scope
**Release unit**: N/A: not part of a release unit

- **In-Scope**: `test_cmds_none_raises_runtime_error` (`tests/agent/test_repl.py:426`), `test_orchestrator_none_raises_runtime_error` (`tests/agent/test_repl.py:439`), and one new guard test placed after them.
- **Out-of-Scope**: the production guard code itself (procedure document `implementations/20261219-234443_01_scripts_agent_repl_input_loop.py.md`) and every other test in the file.

## Assumptions

- The two existing tests currently accept `(AssertionError, RuntimeError)` and assert no message text; pinning them to `RuntimeError` plus a `match=` on the new text is safe because the guards raise `RuntimeError` today (`rg -n "called before" tests/` has no active match, verified in the Plan's Step 3).
- This document's tests are written first (Plan Phase 1) and will fail red against the current `_init_components()` message text; they turn green only after procedure document 01's message edit lands. The red state is the expected intermediate, not a defect.
- The overlap with the replrev003 Plan on this test file is compatible: that Plan adds an injected-controller test in different test functions and changes no fixture or construction this file uses (recorded in both Plans' Assumptions; `tools/check_plan_target_overlaps.py` finding judged here).

## Design decisions

- Assert with `pytest.raises(RuntimeError, match=...)` on the message substring naming `bind()`, not on the full sentence, so the tests pin the corrected name without freezing punctuation.

## Alternatives considered

- N/A: the Plan prescribes test-first pinning; no alternative test design was considered.

## Implementation
### Target file
`tests/agent/test_repl.py`

### Procedure
1. Add `test_dispatch_line_unbound_raises_runtime_error` (new) after `test_orchestrator_none_raises_runtime_error`: build a repl with the file's `_make_bare_repl` helper, set `repl._input_loop._orchestrator = None`, and assert `await repl._input_loop._dispatch_line("x", repl._ctx)` raises `RuntimeError` with `match="_dispatch_line called before bind"`.
2. In `test_cmds_none_raises_runtime_error` and `test_orchestrator_none_raises_runtime_error`, replace `with pytest.raises((AssertionError, RuntimeError)):` with `with pytest.raises(RuntimeError, match="_repl_loop called before bind"):`.

### Method
- Existing construction pattern: both current tests already build the loop via `_make_bare_repl()`, null the loop attribute, and patch `_read_input`; the new test calls `_dispatch_line` directly and needs no input patch.

### Details
- The `_dispatch_line` guard sits behind `if self._orchestrator is None:` in the production file, so nulling only `_input_loop._orchestrator` reaches it before any other gate.
- Keep the existing `# type: ignore[assignment]` comments on the null assignments in the two pinned tests.

## Compatibility considerations

- No other test in `tests/agent/test_repl.py` asserts these messages, so pinning cannot break an unrelated test.

## Security considerations

- N/A: test code only.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

- Before procedure document 01's edit: `uv run pytest tests/agent/test_repl.py -q` shows the three message-match assertions fail (expected red, Plan Phase 1).
- After it: the same command passes, and `uv run pytest tests/agent/test_repl.py tests/agent/test_repl_error_handling.py tests/agent/test_repl_shutdown_machine.py tests/agent/test_agent_repl_tool_exec.py -q` passes with the previous count plus the new test (Plan Phase 3; 169 passed across the four modules at the Plan's evidence revision).
- Coverage: the `rules/toolchain.md` section 7 sequence then `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` covers `scripts/agent/repl_input_loop.py` line 287, which the coverage run at the Plan's evidence revision reported uncovered (Plan AC-4).

## Completion criteria

- All three guard lines (287, 419, 421 of `scripts/agent/repl_input_loop.py`) are executed by tests that assert a message naming `bind()`, and the four REPL test modules pass.

## Out of Scope

- Changes to the production guards or to any test outside this file.
- The replrev003 Plan's injected-controller test in this file (that Plan's own procedure documents it).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the unbound-`_dispatch_line` test and pin the two `_repl_loop` messages | Completed | 20261220-080755 | 20261220-080755 | Changed files: `tests/agent/test_repl.py`; red recorded (3 failed / 101 passed), green after document 01 |
| 2 | Add or update tests per Validation plan | N/A | — | — | This document's target is the test file itself |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261220-081930 | 20261220-081930 | Four REPL modules: 170 passed; ruff clean; end-of-batch coverage run + diff-cover pending |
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
- **Requirement ID**: `REQ-003` (guard messages pinned by tests)
- **Source issue**: `issues/20261219-215118_replrev001_stale-runtime-error-text.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261219-231518_replrev001_stale-runtime-error-text.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-234443
- **Related target files**: `tests/agent/test_repl.py`
