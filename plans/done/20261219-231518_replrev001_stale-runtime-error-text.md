## Goal
- Make the REPL unbound-state guards and the `factory.py` docstring name the method that actually binds them (`bind()`), and pin all three guard messages with unit tests so the corrected text is both asserted and covered.

## Priority
Low

## Scope
- **In-Scope**:
  - Replace `_init_components()` with `bind()` in the three `RuntimeError` messages in `scripts/agent/repl_input_loop.py` (lines 287, 419, 421), without touching the guard conditions they sit behind.
  - Replace the stale `AgentREPL._init_components()` reference in the `build_agent_context` docstring of `scripts/agent/factory.py` (line 181) with the wiring the code actually performs: `ReplInputLoop.bind()`, called from `AgentREPL.run()`.
  - Add a unit test for the unbound-`_dispatch_line` guard and pin the two unbound-`_repl_loop` messages with an explicit message match, so every changed guard line is executed by a test.
- **Out-of-Scope**:
  - The binding logic itself: `bind()`, the guard conditions, and their positions are unchanged.
  - The class docstring's `_cmds lifecycle` claim at `scripts/agent/repl_input_loop.py:64` (see UNK-01).
  - Any other reference to the historical `_init_components` name in archived `implementations/done/` or `requires/done/` documents.
- **Dependencies**: N/A: none.

## Background
`ReplInputLoop` binds the startup results through `bind()` (`scripts/agent/repl_input_loop.py:89`), called from `AgentREPL.run()` at `scripts/agent/repl.py:186`. The three guards that refuse to run before binding still carry the pre-rename method name in their exception text, and `scripts/agent/factory.py:181` still describes that removed method as the wiring point. No method named `_init_components` exists in `scripts/` or `tests/`.

## Problem
The error text names a method that no longer exists, so an operator reading the exception and anyone searching for the name chase a symbol that cannot appear in a traceback, and the `factory.py` docstring points a reader at a wiring path that does not exist (`Confirmed by repository evidence`, Confidence High).

## Reason for Change
Message and documentation drift left over from a rename; the correction is a one-pass text fix that current evidence fully supports.

## Implementation Intent
Correct only the wording: the three exception messages name `bind()`, and the `factory.py` docstring names the current binding call. Add the missing guard test first so the corrected text is asserted by tests and every changed `scripts/` line is covered.

## Requirements
- `REQ-001`: The three unbound-state guards in `scripts/agent/repl_input_loop.py` raise a `RuntimeError` whose message names `bind()`, with the guard conditions and their order unchanged.
- `REQ-002`: The `build_agent_context` docstring in `scripts/agent/factory.py` describes the current wiring point (`ReplInputLoop.bind()`, called from `AgentREPL.run()`) instead of the removed `AgentREPL._init_components()`.
- `REQ-003`: Unit tests assert each of the three guard messages, including the currently untested `_dispatch_line` guard, so the changed guard lines are executed by the suite.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/repl_input_loop.py` | Modify: replace the method name in three `RuntimeError` message strings | The guard text names `_init_components()`, a method that does not exist; the bound method is `bind()` | REQ-001; AC-1, AC-2 | `rg -n "_init_components" scripts/agent/repl_input_loop.py` names lines 287, 419, 421; `def bind(...)` is at line 89 and `def _init_components` matches no file in `scripts/` or `tests/` (checked in Step 3) | `tests/agent/test_repl.py` (row 3) | Verified |
| `scripts/agent/factory.py` | Modify: one sentence of the `build_agent_context` docstring | The docstring names `AgentREPL._init_components()` as the wiring point, which no longer exists | REQ-002; AC-1, AC-3 | `scripts/agent/factory.py:181` reads "wired by AgentREPL._init_components() after this returns"; the actual call is `self._input_loop.bind(self._cmds, self._orchestrator)` at `scripts/agent/repl.py:186` inside `async def run()` at line 136 (checked in Step 3) | no test asserts docstring text; `uv run python tools/check_docstrings.py` runs through `uv run python tools/run_validation_gates.py` (checked in Step 3) | Verified |
| `tests/agent/test_repl.py` | Modify: add one unbound-`_dispatch_line` guard test and pin the message match in the two existing unbound-`_repl_loop` guard tests | No test asserts the message text, and the `_dispatch_line` guard line is not executed by the REPL test modules, so the corrected text would be unasserted and the changed line uncovered | REQ-003; AC-2, AC-4 | `tests/agent/test_repl.py:426` `test_cmds_none_raises_runtime_error` and `:439` `test_orchestrator_none_raises_runtime_error` assert only the exception type; `rg -n "called before" tests/` returns no match; a coverage run of the four REPL test modules reports `repl_input_loop.py` line 287 uncovered and lines 419 and 421 covered (checked in Step 3) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/repl.py` | Its `run()` (line 136) is the call site of `bind()` at line 186, which is the wording the corrected docstring must state | REQ-002 |
| `tests/agent/test_repl_error_handling.py` | Calls `ReplInputLoop._repl_loop` in four tests; they must keep passing unchanged | REQ-001 |
| `tests/agent/test_repl_shutdown_machine.py` | Calls `_repl_loop` and `_dispatch_line` with bound state; must keep passing unchanged | REQ-001, REQ-003 |

## Acceptance Criteria
- AC-1 (REQ-001, REQ-002): `rg -n "_init_components" scripts/agent/repl_input_loop.py scripts/agent/factory.py` returns no match.
- AC-2 (REQ-001, REQ-003): each of the three guards raises `RuntimeError` with a message naming `bind()`, proven by a test that asserts the message text.
- AC-3 (REQ-002): the `factory.py` docstring names `ReplInputLoop.bind()` and its call site, and `tools/check_docstrings.py` reports no finding for the file.
- AC-4 (REQ-003): the changed lines of `scripts/agent/repl_input_loop.py` are covered; `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` passes.
- AC-5 (REQ-001): the guard conditions and their order are unchanged: `if self._orchestrator is None:` at line 286, `if self._cmds is None:` at line 418, `if self._orchestrator is None:` at line 420.

## Tests
- REQ-003: new test in `tests/agent/test_repl.py` that constructs a `ReplInputLoop` with `_orchestrator` unset and calls `_dispatch_line`, asserting `RuntimeError` with a message that names `bind()`.
- REQ-003: the existing `test_cmds_none_raises_runtime_error` and `test_orchestrator_none_raises_runtime_error` keep passing and additionally match the corrected message text.
- REQ-001: unchanged cases that must keep passing: `tests/agent/test_repl_error_handling.py` and `tests/agent/test_repl_shutdown_machine.py` REPL-loop cases.

## Documentation Impact
N/A: no `docs/*.md` change is required. `rg -n "_init_components" docs/` and `rg -n "called before" docs/` both return no match, so no documentation restates the stale name or the message text (checked in Step 3). The only documentation text in scope is the `factory.py` docstring under REQ-002.

## Assumptions
- The exception message text is operator-facing text, not an API contract: no test and no `docs/` file asserts it, so changing it needs no consumer update (verified in Step 3).
- The corrected name is `bind()`, the method defined at `scripts/agent/repl_input_loop.py:89`; no new name is introduced.
- The docstring line of `scripts/agent/factory.py` is not a coverage-measured statement, so REQ-002 adds no coverage obligation by itself.
- The overlap with the replrev002 Plan on `scripts/agent/repl_input_loop.py` is compatible: this Plan edits only the three unbound-guard message strings at lines 287, 419 and 421 and adds tests, that Plan edits the `_report_degraded_refusal` signature at line 154 and the call-site argument at line 444; no line, guard, or behavior is changed by both (`tools/check_plan_target_overlaps.py` finding judged in Step 8b). The overlap with the replrev003 Plan is compatible on both shared files: that Plan adds an optional `controller` parameter to `__init__` plus comment and docstring text in the same `scripts/` file and a separate injected-controller test in `tests/agent/test_repl.py`, and it keeps the three guards and their messages this Plan corrects (`tools/check_plan_target_overlaps.py` findings judged in Step 8b).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the class docstring claim at `scripts/agent/repl_input_loop.py:64` that `_cmds` is "Checked in `_repl_loop` as the single authoritative precondition" should be corrected in the same pass, because `_dispatch_line` also carries a guard at line 286 | No repository evidence records which guard is authoritative; the sentence and the second guard coexist in the current file | Left out of this Plan's scope (the Issue excludes the binding logic). If the owner wants the sentence aligned, file a follow-up Issue against the same file | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/repl_input_loop.py` | Modify | Low | N/A: Path A | N/A: Path A | not applicable (rsynced) |
| `scripts/agent/factory.py` | Modify | Low | N/A: Path A | N/A: Path A | not applicable (rsynced) |
| `tests/agent/test_repl.py` | Modify | Low | N/A: Path A | N/A: Path A | not applicable (`deploy.sh` syncs `scripts/` and `registry/`, not `tests/`) |

## Design
- Text-only correction: no guard condition, guard order, or binding path changes, per the Issue's AI Implementation Instruction. The three messages become `<method> called before bind()`, naming the guard each message belongs to.
- The `factory.py` docstring states the wiring as the code performs it (`ReplInputLoop.bind()` called from `AgentREPL.run()`), so a future rename of the call site is visible in one place rather than pointing at a removed private method.
- Test-first order: the guard tests land before the text change so the corrected strings are asserted and the currently uncovered `_dispatch_line` guard line becomes covered, which is what the `rules/toolchain.md` section 7 diff-coverage threshold requires for a `scripts/` edit.
- Path A classification: 3 target rows (2 `scripts/` files, 1 test file); no public or runtime-facing interface change; no database schema change.

## Implementation steps
1. **Phase 1: Failing tests first**
   - [ ] Add the unbound-`_dispatch_line` guard test to `tests/agent/test_repl.py` asserting a `RuntimeError` message that names `bind()`, and add the message match to `test_cmds_none_raises_runtime_error` and `test_orchestrator_none_raises_runtime_error` (REQ-003; row 3)
   - [ ] Run `uv run pytest tests/agent/test_repl.py -q` and record the red state: the three message assertions fail against the current text (REQ-003; rows 1 and 3)
2. **Phase 2: Correct the message and docstring text**
   - [ ] Replace `_init_components()` with `bind()` in the three `RuntimeError` messages in `scripts/agent/repl_input_loop.py` without changing any guard condition (REQ-001; row 1)
   - [ ] Replace the stale wiring sentence in the `build_agent_context` docstring of `scripts/agent/factory.py` (REQ-002; row 2)
3. **Phase 3: Verification**
   - [ ] Run the REPL test modules: `uv run pytest tests/agent/test_repl.py tests/agent/test_repl_error_handling.py tests/agent/test_repl_shutdown_machine.py tests/agent/test_agent_repl_tool_exec.py -q` (REQ-001, REQ-003; rows 1 and 3)
   - [ ] Confirm the text goal with `rg -n "_init_components" scripts/agent/repl_input_loop.py scripts/agent/factory.py` (no match) and the unchanged guard conditions with `rg -n "is None" scripts/agent/repl_input_loop.py` (REQ-001, REQ-002; AC-1, AC-5)
   - [ ] Run the `scripts/` coverage sequence of `rules/toolchain.md` section 7 and `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` (REQ-003; AC-4)
   - [ ] Run `uv run python tools/run_validation_gates.py` for the two `scripts/` files and the test file (REQ-001, REQ-002, REQ-003; rows 1, 2 and 3)
4. **Phase 4: Deployment hand-off**
   - [ ] After the change is committed and pushed, hand off to `skills/deploy/SKILL.md`; deploying is the user's decision and carries an approval gate. Both `scripts/` targets are rsynced by `deploy.sh`, so no `cp` line changes (REQ-001, REQ-002; rows 1 and 2)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/agent/test_repl.py` | Unit | `uv run pytest tests/agent/test_repl.py -q` | Red before Phase 2 on the three message assertions, green after; the existing guard tests still pass with the message pinned |
| `tests/agent/test_repl_error_handling.py`, `tests/agent/test_repl_shutdown_machine.py`, `tests/agent/test_agent_repl_tool_exec.py` | Unit (regression) | `uv run pytest tests/agent/test_repl_error_handling.py tests/agent/test_repl_shutdown_machine.py tests/agent/test_agent_repl_tool_exec.py -q` | 169 passed across the four REPL modules at HEAD `438d7f666697298873baec63de47fd6077bf5600` before the change; the same count passes after it (checked in Step 3) |
| `scripts/agent/repl_input_loop.py` | Complexity baseline | `uv run radon cc scripts/agent/repl_input_loop.py -s` | Recorded baseline in Step 5: `_await_turn` C (19), `_repl_loop` C (14), `_read_input` B (9), `_guarded_turn` B (8), `_dispatch_line` B (6); a text-only edit must not change any score |
| `scripts/agent/factory.py` | Complexity baseline | `uv run radon cc scripts/agent/factory.py -s` | Recorded baseline in Step 5: highest score A (5) at `_resolve_branch_for_memory`; unchanged |
| both `scripts/` targets | Dead-code and security baseline | `uv run vulture scripts/agent/repl_input_loop.py scripts/agent/factory.py --min-confidence 80`; `uv run bandit -q -c pyproject.toml scripts/agent/repl_input_loop.py scripts/agent/factory.py` | No findings; both files were scanned in Step 5 |
| `scripts/` coverage for this Plan's change | Diff-scoped coverage | `rules/toolchain.md` section 7 sequence without `--fail-under`, then with `--fail-under=90` | Baseline recorded in Step 5: no measurable diff-coverage lines at HEAD `438d7f666697298873baec63de47fd6077bf5600` (the working tree is clean, so no `scripts/` line is changed yet). The targeted REPL coverage run at this HEAD shows `repl_input_loop.py` line 287 uncovered and lines 419 and 421 covered, so 2 of the 3 changed statements need REQ-003 to reach the section 7 threshold of 90 percent |
| both `scripts/` targets | Type and lint | `uv run mypy scripts/agent/repl_input_loop.py scripts/agent/factory.py`; `uv run ruff check` and `uv run ruff format --check` on the three target files | mypy Success; ruff check and format clean |

## Risks
- **Risk**: a test or document elsewhere asserts the current message text and breaks. → **Mitigation**: `rg -n "called before" tests/` and `rg -n "_init_components" docs/` return no match (Step 3); Phase 3 runs the four REPL modules and the validation gates.
- **Risk**: the corrected `_dispatch_line` guard line stays uncovered and `diff-cover` fails the 90 percent threshold. → **Mitigation**: REQ-003 adds the guard test for line 287; lines 419 and 421 are already executed by `test_cmds_none_raises_runtime_error` and `test_orchestrator_none_raises_runtime_error`, so all three changed statements are covered.
- **Risk**: a text edit accidentally alters a guard condition. → **Mitigation**: AC-5 pins the three `is None` conditions; Phase 3 confirms them with `rg -n "is None" scripts/agent/repl_input_loop.py`.
- **Risk**: the docstring names a call site that later moves, reintroducing the same drift. → **Mitigation**: the sentence names both the method (`ReplInputLoop.bind()`) and its caller (`AgentREPL.run()`), which is the pair the current code shows at `scripts/agent/repl.py:186`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the guard tests and message assertions in `tests/agent/test_repl.py` and record the red state (row 3) | Completed | — | 20261220-081930 |  |
| 2 | Replace the three message strings in `scripts/agent/repl_input_loop.py` and the docstring sentence in `scripts/agent/factory.py` (rows 1 and 2) | Completed | — | 20261220-081930 |  |
| 3 | Run the REPL test modules, the text and guard confirmations, the coverage sequence, and the validation gates (rows 1, 2 and 3) | Completed | 20261220-080818 | 20261220-081500 | REPL modules 170 passed; rg text/guard confirmations done; coverage suite 20206 passed; diff-cover 100%; gates Pass |
| 4 | Hand off the `scripts/` deployment to `skills/deploy/SKILL.md` after commit and push (rows 1 and 2) | Completed | — | — | deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker | N/A: no blocker | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261219-234443_01_scripts_agent_repl_input_loop.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261219-234443_02_scripts_agent_factory.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261219-234443_03_tests_agent_test_repl.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261219-215118_replrev001_stale-runtime-error-text.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261219-231518
- **Evidence revision**: 438d7f666697298873baec63de47fd6077bf5600
- **Related target files**: `scripts/agent/repl_input_loop.py`, `scripts/agent/factory.py`, `tests/agent/test_repl.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Summary; Required Changes | `scripts/agent/repl_input_loop.py` | 2 | AC-1, AC-2 | `tests/agent/test_repl.py` | Confirmed by repository evidence |
| REQ-002 | Summary; Required Changes | `scripts/agent/factory.py` | 2 | AC-1, AC-3 | uv run python tools/check_docstrings.py | Confirmed by repository evidence |
| REQ-003 | Testing Expectations; Constraints (diff-coverage threshold, rules/toolchain.md section 7) | `tests/agent/test_repl.py` | 1 | AC-2, AC-4 | `tests/agent/test_repl.py` | Derived from confirmed evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261219-234443 -->
