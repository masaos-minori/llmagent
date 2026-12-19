## Goal

- Replace the nonexistent method name `_init_components()` with the real binding method `bind()` in the three `RuntimeError` message strings of `scripts/agent/repl_input_loop.py`, without touching the guard conditions (REQ-001: the guard text must name the method that actually binds `_cmds` and `_orchestrator`).

## Scope
**Release unit**: N/A: not part of a release unit

- **In-Scope**: the three message string literals at `scripts/agent/repl_input_loop.py:287`, `:419`, `:421`.
- **Out-of-Scope**: the guard conditions they sit behind, `bind()` itself, and the class docstring `_cmds lifecycle` claim at line 64 (Plan UNK-01, non-blocking, left out of the Plan scope).

## Assumptions

- The three message texts are matched only by this Plan's companion test row's tests (procedure document `implementations/20261219-234443_03_tests_agent_test_repl.py.md`): no other test or document pins the current `_init_components()` text, so renaming them breaks nothing outside that test file.
- The overlap on this file with the replrev002 and replrev003 Plans is compatible: replrev002 edits `scripts/agent/repl_input_loop.py:154` and its call-site argument at `scripts/agent/repl_input_loop.py:444`, replrev003 adds an optional `controller` parameter to `__init__` plus comment text, and neither touches `scripts/agent/repl_input_loop.py:287`, `scripts/agent/repl_input_loop.py:419`, `scripts/agent/repl_input_loop.py:421` or the guard conditions this document edits (recorded in all three Plans' Assumptions; the `check_plan_target_overlaps.py` finding is judged here).
- Implementation order follows the Plan's Phase 1: the row 3 test changes land first and must show the red state against the current text before this document's edit turns them green.

## Design decisions

- Change only the string literals: the guards, their conditions (`self._orchestrator is None`, `self._cmds is None`), and their positions stay byte-identical apart from the message text.

## Alternatives considered

- N/A: text-only fix; the Plan's decision table already records the alternative (correcting line 64) as UNK-01, out of scope.

## Implementation
### Target file
`scripts/agent/repl_input_loop.py`

### Procedure
1. In `_dispatch_line`, replace the message string `"_dispatch_line called before _init_components()"` at line 287 with `"_dispatch_line called before bind()"`.
2. In `_repl_loop`, replace both message strings `"_repl_loop called before _init_components()"` at lines 419 and 421 with `"_repl_loop called before bind()"`.

### Method
- Two targeted string replacements inside the existing `raise RuntimeError(...)` calls; `bind` is the method at line 89 that sets `self._cmds` and `self._orchestrator`, so the message names the real precondition.

### Details
- Line 287 sits behind `if self._orchestrator is None:` inside `_dispatch_line`; lines 419 and 421 sit behind the `self._cmds is None` and `self._orchestrator is None` guards inside `_repl_loop`. Neither condition changes.
- No import, signature, or behavior change; the raised exception type stays `RuntimeError`.

## Compatibility considerations

- N/A: `rg -n "_init_components" scripts/ docs/` reports only these three lines and the one `scripts/agent/factory.py` docstring line (row 2's target); no other active reference consumes the old text.

## Security considerations

- N/A: message-text change only.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

- `uv run pytest tests/agent/test_repl.py tests/agent/test_repl_error_handling.py tests/agent/test_repl_shutdown_machine.py tests/agent/test_agent_repl_tool_exec.py -q` — all pass once the row 3 tests pin the new messages (Plan Phase 3).
- `rg -n "_init_components" scripts/agent/repl_input_loop.py` reports no match; `rg -n "called before bind" scripts/agent/repl_input_loop.py` reports exactly three matches, the three guards listed in Procedure.
- `rg -n "is None" scripts/agent/repl_input_loop.py` shows the guard conditions unchanged (Plan Phase 3, AC-5).

## Completion criteria

- The three guards raise messages naming `bind()`, the guard conditions are unchanged, and the row 3 tests that pin these messages pass.

## Out of Scope

- The class docstring `_cmds lifecycle` claim at `scripts/agent/repl_input_loop.py:64` (Plan UNK-01: file a follow-up Issue if the owner wants it aligned).
- Any `_init_components` reference in `implementations/done/` or other archived documents.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace the three message strings with `bind()` text | Completed | 20261220-080818 | 20261220-080818 | Changed files: `scripts/agent/repl_input_loop.py`; guards unchanged (lines 286, 418, 420) |
| 2 | Add or update tests per Validation plan | N/A | — | — | Test changes belong to `implementations/20261219-234443_03_tests_agent_test_repl.py.md` |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261220-081920 | 20261220-081920 | Four REPL modules: 170 passed; ruff clean; end-of-batch coverage run + diff-cover pending |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | No `docs/` change in this Plan for this file |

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
- **Requirement ID**: `REQ-001` (guard messages name `bind()`)
- **Source issue**: `issues/20261219-215118_replrev001_stale-runtime-error-text.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261219-231518_replrev001_stale-runtime-error-text.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-234443
- **Related target files**: `scripts/agent/repl_input_loop.py`
