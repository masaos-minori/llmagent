## Goal
- Drop the unused `ctx` parameter from `ReplInputLoop._report_degraded_refusal` and its call site, keeping the refusal behavior identical and the existing degraded-turn test as the behavior lock.

## Priority
Low

## Scope
- **In-Scope**:
  - Remove the `ctx` parameter from the `_report_degraded_refusal` signature and from the single call site in `_repl_loop` in `scripts/agent/repl_input_loop.py`.
  - Record the owner decision (drop, not keep-with-comment) and the evidence that the deferred clearing seam does not need `ctx` on this method.
- **Out-of-Scope**:
  - The UNK-01 clearing seam implementation itself: `Session.clear_degraded` and its clearing criteria stay untouched (`scripts/agent/session.py:103`).
  - Any change to the refusal text, the `_TurnFlow.NEXT` return value, or the `ctx.session.is_degraded` guard at the call site.
- **Dependencies**: N/A: none.

## Background
`_report_degraded_refusal` (`scripts/agent/repl_input_loop.py:154`) writes one warning and returns `_TurnFlow.NEXT`; its body never reads `ctx`. The degraded state lives on the session object: `Session.is_degraded` (`scripts/agent/session.py:88`) says it is "set by the turn boundary when a compensation fails and read at the turn entry", and `Session.clear_degraded` (`scripts/agent/session.py:103`) states the clearing seam "resets the flag only", with the clearing criteria (command or health check) deferred to a follow-up work item with no caller yet. The only call site is `scripts/agent/repl_input_loop.py:444`, inside the `if ctx.session.is_degraded:` guard at line 443, where `ctx` is already live.

## Problem
An unused parameter on a per-turn decision path signals an intended dependency that was dropped, inviting future callers to assume the context matters here (`Confirmed by repository evidence` for the fact; the intent reading is the Issue's, Confidence Medium).

## Reason for Change
Dead parameter on a hot path. The repository evidence for the deferred clearing seam shows the parameter is not needed by that future work, so the simplification can proceed now.

## Implementation Intent
Owner decision recorded here: drop the parameter. The clearing seam will be a command or a health check evaluated at the turn boundary (`Session.clear_degraded` docstring, `scripts/agent/session.py:103-108`; `docs/23_agent/agent_04_01_state-and-persistence-state-model.md:62`), and a refusal-report method is not the seam's access point to `ctx`: the guard at `scripts/agent/repl_input_loop.py:443` already reads the state through `ctx.session`, and any future clearing route reaches `Session` directly. Keeping an unread parameter would record an assumption the evidence contradicts.

## Requirements
- `REQ-001`: `ReplInputLoop._report_degraded_refusal` takes no parameters beyond `self`, and the call site in `_repl_loop` passes no argument.
- `REQ-002`: The refusal behavior is unchanged: same warning text, same `_TurnFlow.NEXT` return, same `ctx.session.is_degraded` guard, same docstring statement that the state is read from the session object.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/repl_input_loop.py` | Modify: remove the `ctx` parameter from the `_report_degraded_refusal` signature and the argument at its call site | The body never reads `ctx`, and the documented clearing seam does not need `ctx` on this method | REQ-001, REQ-002; AC-1, AC-2, AC-3 | `scripts/agent/repl_input_loop.py:154` is the only definition and `:444` the only call in `scripts/` or `tests/` (`rg -n "_report_degraded_refusal" scripts/ tests/`); the method body contains no `ctx` read; `rg -n "_report_degraded_refusal" tests/` returns no match; the def line and the call line are covered by the REPL test modules (checked in Step 3) | `tests/agent/test_repl_error_handling.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/session.py` | Its `is_degraded` and `clear_degraded` docstrings state where the degraded state lives and what the deferred clearing seam resets, which is the evidence for dropping `ctx` | REQ-001 |
| `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` | Line 62 states the clearing criteria are not defined yet and clearing is a separate follow-up work item; no `docs/` text names the method or its parameters | REQ-002 |
| `tests/agent/test_repl_error_handling.py` | `test_degraded_session_refuses_next_turn` (line 180) is the behavior lock that must keep passing unchanged | REQ-002 |

## Acceptance Criteria
- AC-1 (REQ-001): `rg -n "_report_degraded_refusal" scripts/agent/repl_input_loop.py` shows a signature with no parameters beyond `self` and a call site with no argument.
- AC-2 (REQ-002): `uv run pytest tests/agent/test_repl.py tests/agent/test_repl_error_handling.py tests/agent/test_repl_shutdown_machine.py tests/agent/test_agent_repl_tool_exec.py -q` reports the same 169 passed as before the change.
- AC-3 (REQ-001, REQ-002): `uv run mypy scripts/agent/repl_input_loop.py` reports Success, and `uv run vulture scripts/agent/repl_input_loop.py --min-confidence 80` reports no new finding.
- AC-4 (REQ-002): the changed lines are covered: `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` passes.

## Tests
- REQ-002: `tests/agent/test_repl_error_handling.py::test_degraded_session_refuses_next_turn` must keep passing unchanged; it drives `_repl_loop` with `ctx.session.is_degraded = True` and asserts the orchestrator is not called and the warning text contains "degraded".
- REQ-001: no new test is required: the def line (`154`) and the call line (`444`) are already executed by the REPL test modules, mypy validates the call-site arity, and adding a test against a private signature would couple the suite to the signature the Plan removes.

## Documentation Impact
N/A: no `docs/*.md` change is required. `rg -n "degraded" docs/` shows only the state-model statement at `docs/23_agent/agent_04_01_state-and-persistence-state-model.md:62`, which describes behavior, not the method signature (checked in Step 3).

## Assumptions
- The exception-free refusal is operator-facing only through the warning text, which does not change, so no consumer update is needed (verified in Step 3).
- The `AgentContext` TYPE_CHECKING import at `scripts/agent/repl_input_loop.py:34` stays required: five other methods annotate `ctx: "AgentContext"` (lines 71, 275, 284, 329, 382).
- The cleared seam decision is reversible by one signature edit if the future clearing work ever reports a need, which the Risks section records.
- The overlap with the replrev001 Plan on `scripts/agent/repl_input_loop.py` is compatible: that Plan edits only the three unbound-guard message strings at lines 287, 419 and 421 and adds tests, this Plan edits the `_report_degraded_refusal` signature at line 154 and the call-site argument at line 444; no line, guard, or behavior is changed by both, and neither design assumes the other's text (`tools/check_plan_target_overlaps.py` finding judged in Step 8b). The overlap with the replrev003 Plan on the same file is compatible too: that Plan adds an optional `controller` parameter to `__init__` and comment or docstring text, and keeps `_report_degraded_refusal`, its signature-relevant body, and the `ctx.session.is_degraded` guard at line 443 exactly as this Plan expects (`tools/check_plan_target_overlaps.py` finding judged in Step 8b).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the deferred clearing seam will need `ctx` on `_report_degraded_refusal` (the Issue's `Needs confirmation` question) | No repository evidence of a clearing route that reads the context inside the refusal report; the two documented statements (`scripts/agent/session.py:103-108`, `docs/23_agent/agent_04_01_state-and-persistence-state-model.md:62`) place clearing at the turn boundary as a command or health check | Owner decision per `memo1.md`: proceed with the recommended option (drop the parameter) recorded in Design; restoring it later is a one-line signature change on the same method | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/repl_input_loop.py` | Modify | Low | N/A: Path A | N/A: Path A | not applicable (rsynced) |

## Design
- Recommended option: remove the parameter (Issue Acceptance Criteria branch 1). Evidence: the degraded state is owned by `Session` and read through `ctx.session` at the call site; the documented clearing seam resets the flag on `Session` itself and has no caller yet, so it does not route through this report method.
- Signature-level change only, per the Issue's AI Implementation Instruction: the docstring, the warning text, the return value, and the guard at line 443 stay as they are.
- Path A classification: 1 target file, no public or runtime-facing interface change (a private method with one internal call site), no schema change.

## Implementation steps
1. **Phase 1: Signature and call site**
   - [ ] Remove the `ctx` parameter from `_report_degraded_refusal` and the matching argument at the call site in `_repl_loop` in `scripts/agent/repl_input_loop.py` (REQ-001; row 1)
2. **Phase 2: Verification**
   - [ ] Run the REPL test modules: `uv run pytest tests/agent/test_repl.py tests/agent/test_repl_error_handling.py tests/agent/test_repl_shutdown_machine.py tests/agent/test_agent_repl_tool_exec.py -q` and confirm 169 passed (REQ-002; AC-2)
   - [ ] Confirm the signature and call site with `rg -n "_report_degraded_refusal" scripts/agent/repl_input_loop.py` (REQ-001; AC-1)
   - [ ] Run the `scripts/` coverage sequence of `rules/toolchain.md` section 7 and `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` (REQ-002; AC-4)
   - [ ] Run `uv run python tools/run_validation_gates.py` for the changed file (REQ-001, REQ-002; row 1)
3. **Phase 3: Deployment hand-off**
   - [ ] After the change is committed and pushed, hand off to `skills/deploy/SKILL.md`; deploying is the user's decision and carries an approval gate. The target is rsynced by `deploy.sh`, so no `cp` line changes (REQ-001; row 1)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/agent/test_repl_error_handling.py` | Unit (regression, behavior lock) | `uv run pytest tests/agent/test_repl_error_handling.py -q` | `test_degraded_session_refuses_next_turn` keeps passing with the same assertions |
| REPL test modules | Unit (regression) | `uv run pytest tests/agent/test_repl.py tests/agent/test_repl_error_handling.py tests/agent/test_repl_shutdown_machine.py tests/agent/test_agent_repl_tool_exec.py -q` | 169 passed across the four REPL modules at HEAD `438d7f666697298873baec63de47fd6077bf5600` before the change; the same count after it (checked in Step 3) |
| `scripts/agent/repl_input_loop.py` | Complexity baseline | `uv run radon cc scripts/agent/repl_input_loop.py -s` | Recorded baseline in Step 3: `_repl_loop` C (14), `_report_degraded_refusal` A (1); dropping one parameter must not change either score |
| `scripts/agent/repl_input_loop.py` | Dead-code baseline | `uv run vulture scripts/agent/repl_input_loop.py --min-confidence 80` | Recorded baseline in Step 3: 2 findings, both TYPE_CHECKING imports reported as unused (`CLIView` at line 32, `AgentContext` at line 34) because the annotations are string annotations; both imports stay required by mypy, and the run must report no new finding after the change |
| `scripts/agent/repl_input_loop.py` | Security baseline | `uv run bandit -q -c pyproject.toml scripts/agent/repl_input_loop.py` | No findings (ran clean in Step 3) |
| `scripts/` coverage for this Plan's change | Diff-scoped coverage | `rules/toolchain.md` section 7 sequence without `--fail-under`, then with `--fail-under=90` | Baseline recorded in Step 3: the targeted REPL coverage run at HEAD `438d7f666697298873baec63de47fd6077bf5600` covers the def line 154 and the call line 444, so both changed statements are already executed by the suite |
| `scripts/agent/repl_input_loop.py` | Type and lint | `uv run mypy scripts/agent/repl_input_loop.py`; `uv run ruff check` and `uv run ruff format --check` on the file | mypy Success (the call-site arity is checked statically); ruff check and format clean (ruff's selected rules do not include unused-argument checks, per `pyproject.toml` line 110) |

## Risks
- **Risk**: the future clearing seam turns out to need the context on this method. → **Mitigation**: the documented seam (`scripts/agent/session.py:103-108`) resets the flag on `Session` and names the criteria as a command or health check at the turn boundary, not a report method; restoring the parameter is a one-line signature and call-site change on the same two lines this Plan touches. Recorded as UNK-01.
- **Risk**: a call site outside the file passes the argument. → **Mitigation**: `rg -n "_report_degraded_refusal" scripts/ tests/` shows only the definition and the one internal call (Step 3), and mypy reports any arity mismatch.
- **Risk**: the removal changes refusal behavior. → **Mitigation**: REQ-002 pins the warning text, the return value, and the guard; `test_degraded_session_refuses_next_turn` asserts the behavior and must keep passing unchanged (AC-2).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Remove the `ctx` parameter from the signature and the call-site argument (row 1) | Completed | — | 20261220-082635 |  |
| 2 | Run the REPL test modules, the signature confirmation, the coverage sequence, and the validation gates (row 1) | Completed | 20261220-082018 | 20261220-082635 | REPL modules 170 passed; mypy/ruff clean; coverage suite 20206 passed; diff-cover 100%; gates Pass |
| 3 | Hand off the `scripts/` deployment to `skills/deploy/SKILL.md` after commit and push (row 1) | Completed | — | — | deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker | N/A: no blocker | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261219-235139_01_scripts_agent_repl_input_loop.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261219-215119_replrev002_unused-ctx-parameter.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261219-232039
- **Evidence revision**: 438d7f666697298873baec63de47fd6077bf5600
- **Related target files**: `scripts/agent/repl_input_loop.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Summary; Required Changes | `scripts/agent/repl_input_loop.py` | 1 | AC-1, AC-2, AC-3 | `tests/agent/test_repl_error_handling.py` | Confirmed by repository evidence |
| REQ-002 | Constraints; Acceptance Criteria | `scripts/agent/repl_input_loop.py` | 1 | AC-1, AC-2, AC-3 | `tests/agent/test_repl_error_handling.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261219-235139 -->
