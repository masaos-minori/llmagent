## Goal
- A degraded session can be left with `/session load <id>` or `/clear new`, and the new session is not degraded, without restarting the process.

## Priority
Medium

## Scope
- **In-Scope**: Derive `is_degraded` from the generation at which the session was marked, let only the two transition commands pass the REPL degraded gate, add tests, and state the accepted commands in the state model.
- **Out-of-Scope**: Same-session clearing criteria, a clearing command or health check, rollback or compensation logic, and the generation advancement rules.
- **Dependencies**: The unused write-path removal (sessref003) edits the same session module and document and runs after this Plan; the shutdown-waiter Plan (replref001) edits other methods of the input loop.

## Background
The degraded flag blocks further turns after a failed turn-rollback compensation. A 2026-11-27 user decision implemented marking and refusal only and deferred the clearing criteria; the same change added the state-model sentence that a transition starts a non-degraded session, which was never made true in code. An archived plan relies on that sentence.

## Problem
`mark_degraded()` sets `_degraded`; only `clear_degraded()` resets it and nothing calls it. The REPL gate refuses every line while degraded, so the transition commands cannot be issued at all. The `is_degraded` docstring and the state model claim transition-based recovery.

## Reason for Change
After one compensation failure the only recovery is a process restart, while the documentation promises recovery by session transition.

## Implementation Intent
Record the generation in `mark_degraded()` and derive `is_degraded` by comparing it with the current generation, so a transition rollback through `restore_identity` keeps the old session degraded without extra code. Allow exactly `/clear new` and `/session load <id>` through the degraded gate.

## Requirements
- `REQ-001`: `mark_degraded()` records the current generation and `is_degraded` is true only while that generation is current; `clear_degraded()` stays as the same-session clearing seam.
- `REQ-002`: `turn_boundary` refuses on `is_degraded`.
- `REQ-003`: While degraded, the REPL dispatches `/session load <id>` and `/clear new` and refuses every other line, including `/undo`, `/compact`, and normal turns.
- `REQ-004`: After a successful transition, including a load of the same id, the session is not degraded; after a failed transition the previous session is still degraded.
- `REQ-005`: The state model states which commands are accepted while degraded.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/session.py` | Modify the degraded state to hold the marked generation and make `turn_boundary` read `is_degraded`; correct the docstrings. | A transition never clears the boolean flag. | `REQ-001`, `REQ-002`, `REQ-004` / `AC-1`, `AC-3` | `scripts/agent/session.py` `_degraded: bool = False`, `self._degraded = True`, `if self._degraded:`, `def restore_identity(` (checked in Step 2) | `tests/agent/test_agent_session.py`, `tests/agent/test_turn_persistence.py` | Verified |
| `tests/agent/test_agent_session.py` | Add cases: mark then `switch_session` (also the same id) and `start()`, and mark then a failed transition that calls `restore_identity`. | No coverage of the flag across transitions. | `REQ-001`, `REQ-004` / `AC-1`, `AC-3` | `tests/agent/test_agent_session.py` has no degraded case (checked in Step 2) | itself | Verified |
| `tests/agent/test_turn_persistence.py` | Add a case that `turn_boundary` refuses while degraded and accepts after a generation advance. | The boundary changes what it reads. | `REQ-002` / `AC-2` | `tests/agent/test_turn_persistence.py` `assert session.is_degraded` (checked in Step 2) | itself | Verified |
| `scripts/agent/repl_input_loop.py` | Modify `_repl_loop` so the degraded gate lets the two transition commands reach `_guarded_turn`. | The gate refuses every line. | `REQ-003` / `AC-4` | `scripts/agent/repl_input_loop.py` `if ctx.session.is_degraded:`, `flow = self._report_degraded_refusal()` (checked in Step 2) | `tests/agent/test_repl_error_handling.py` | Verified |
| `tests/agent/test_repl_error_handling.py` | Add a loop case that the two transition commands are dispatched and `/undo`, `/compact`, `/session list`, and a turn are refused. | New gate behavior. | `REQ-003` / `AC-4` | `tests/agent/test_repl_error_handling.py` `async def test_degraded_session_refuses_next_turn` (checked in Step 2) | itself | Verified |
| `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` | Modify the degraded-session paragraph to state the accepted commands. | It does not say how a transition can be issued. | `REQ-005` / `AC-5` | `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` `a session transition starts a fresh, non-degraded session because it advances the generation` (checked in Step 2) | `N/A: documentation` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/services/session_transition.py` | `load` and `clear_new` call `switch_session` or `start` and roll back with `restore_identity`. | `REQ-004` |
| `scripts/agent/turn_persistence.py` | Calls `mark_degraded()` on a failed compensation. | `REQ-001` |
| `scripts/agent/commands/cmd_context.py` | `/compact` reads `is_degraded`. | `REQ-001` |
| `plans/done/20261126-211240_cliplc010_strict-turn-persistence.md` | UNK-01 records the decision that defers clearing criteria. | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`, `REQ-004`): After a successful transition `is_degraded` is false.
- `AC-2` (`REQ-002`): A degraded session cannot open a turn boundary.
- `AC-3` (`REQ-004`): After a failed transition the previous session is still degraded.
- `AC-4` (`REQ-003`): In a degraded session the two transition commands are dispatched and a normal turn, `/compact`, and `/undo` are refused; `test_degraded_session_refuses_next_turn` passes.
- `AC-5` (`REQ-005`): The state model names the accepted commands and the documentation gates pass.

## Tests
- `REQ-001`, `REQ-004`: Session cases.
- `REQ-002`: Boundary case.
- `REQ-003`: REPL loop case.
- `REQ-005`: Documentation gates.

## Documentation Impact
Update `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` (`REQ-005`), in English.

## Assumptions
- The failed turn has cleared `ctx.turn.current_turn_id` and the workflow flag, so the transition is not refused as busy.
- Old-session finalization of a degraded session only warns on failure, as for any transition.
- Overlap judgment: compatible. The unused-TurnResult-members Plan (replref002) corrects a different bullet of the state-model document.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/session.py` | Modify | Low | 9 | High (93% single author) | not applicable (rsynced) |
| `tests/agent/test_agent_session.py` | Modify | Low | 8 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_turn_persistence.py` | Modify | Low | 7 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/repl_input_loop.py` | Modify | Low | 10 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_repl_error_handling.py` | Modify | Low | 5 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` | Modify | Low | 11 | High (100% single author) | not applicable (rsynced) |

## Design
- Path B: changes how a degraded session behaves at the REPL.

### Owner decision: does a session transition count as recovery?
- The Issue's Unresolved Question, with the instruction not to implement before the decision. The owner's written instruction (`memo-issue.md`) is: "オーナーに確認が必要な事項があれば、事項を詳細に検討し、推奨案ですすめてください。" (examine such items in detail and proceed with the recommended option). The choice below is adopted under that instruction; it is not an individually given approval.
- Option A (chosen): a transition recovers. It matches the `is_degraded` docstring, the state model, and the risk mitigation of the archived compensation plan; the Issue recommends it. It does not define same-session clearing, which the 2026-11-27 decision deferred.
- Option B: restart only, correct the two texts. Rejected: it keeps a restart as the only recovery although the degraded state is bound to one session's inconsistent rows.
- Consequence to note: `/session load` of the current id is a transition and clears the state, because it reloads history from the database. This is what the Issue's Option A specifies.

### Change
- `_degraded_generation: int | None`; `is_degraded` returns `_degraded_generation == _generation`; `clear_degraded()` sets `None`.
- Allow-list: the line split on whitespace equals `/clear new`, or is `/session load` plus exactly one argument. An allow-list is required because `/undo` has no degraded guard.
- Consumer scan (`rg`): `_degraded` of the session is read only in `session.py` (the config reload modules have an unrelated field); `is_degraded` readers are the loop and `cmd_context.py`.
- Predictable fallout check: both modules stay under 32768 B; no public symbol changes.

## Implementation steps
1. **Phase 1: Session state**
   - [ ] Change the state and the boundary check (`REQ-001`, `REQ-002`, `REQ-004`; `scripts/agent/session.py`).
   - [ ] Add the session and boundary cases (`REQ-001`, `REQ-002`, `REQ-004`; `tests/agent/test_agent_session.py`, `tests/agent/test_turn_persistence.py`).
2. **Phase 2: REPL gate**
   - [ ] Add the allow-list to the gate (`REQ-003`; `scripts/agent/repl_input_loop.py`).
   - [ ] Add the loop case (`REQ-003`; `tests/agent/test_repl_error_handling.py`).
3. **Phase 3: Documentation**
   - [ ] Update the paragraph (`REQ-005`; `docs/23_agent/agent_04_01_state-and-persistence-state-model.md`).
4. **Phase 4: Verification and deployment hand-off**
   - [ ] Run the Validation plan commands (`REQ-003`; `scripts/agent/repl_input_loop.py`).
   - [ ] Hand off deployment to `skills/deploy/SKILL.md` after commit and push; deploying is the user's decision (`REQ-001`; `scripts/agent/session.py`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Session, persistence, REPL, transition, compaction tests | Unit / Integration | `uv run pytest tests/agent/test_agent_session.py tests/agent/test_turn_persistence.py tests/agent/test_repl_error_handling.py tests/agent/services/test_session_transition.py tests/agent/test_history_compression_consistency.py` | All pass | Pass (existing cases) |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass (ruff clean; mypy no issues) |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed `scripts/` lines against master |
| `docs/`, `tools/` gates | Checkers | `uv run python tools/run_validation_gates.py` | Pass | Pass |

## Risks
- **Risk**: A transition out of a degraded session runs memory extraction from the rolled-back history. → **Mitigation**: Its failure only warns; behavior is the same as for any transition.
- **Risk**: The generation gate also protects task freshness. → **Mitigation**: The advancement rules are not changed; only the marked value is compared.
- **Risk**: A looser match lets an unguarded command run while degraded. → **Mitigation**: Match the two forms exactly and keep the refusal cases.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Generation-bound flag | Completed | — | 20261223-113649 |  |
| 2 | Allow the transition commands | Completed | — | 20261223-113649 |  |
| 3 | Update the state model | Completed | — | 20261223-113649 |  |
| 4 | Validate and hand off | Completed | — | 20261223-113649 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-113409_1_scripts_agent_session.py.md | 1,4 | Procedure | Completed | — | — |
| implementations/20261223-113409_4_scripts_agent_repl_input_loop.py.md | 2,4 | Procedure | Completed | — | — |
| implementations/20261223-113409_6_docs_23_agent_agent_04_01_state-and-persistence-state-model.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-003100_sessref001_degraded-flag-transition.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-014541
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `scripts/agent/session.py`, `tests/agent/test_agent_session.py`, `tests/agent/test_turn_persistence.py`, `scripts/agent/repl_input_loop.py`, `tests/agent/test_repl_error_handling.py`, `docs/23_agent/agent_04_01_state-and-persistence-state-model.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Implementation Intent | `scripts/agent/session.py` | 1, 4 | AC-1, AC-3 | `tests/agent/test_agent_session.py`, `tests/agent/test_turn_persistence.py` | Explicit in issue |
| REQ-002 | Required Changes | `scripts/agent/session.py` | 1, 4 | AC-1, AC-3 | `tests/agent/test_agent_session.py`, `tests/agent/test_turn_persistence.py` | Confirmed by repository evidence |
| REQ-004 | Acceptance Criteria | `scripts/agent/session.py` | 1, 4 | AC-1, AC-3 | `tests/agent/test_agent_session.py`, `tests/agent/test_turn_persistence.py` | Derived from confirmed evidence |
| REQ-001 | Implementation Intent | `tests/agent/test_agent_session.py` | 1 | AC-1, AC-3 | `tests/agent/test_agent_session.py` | Explicit in issue |
| REQ-004 | Acceptance Criteria | `tests/agent/test_agent_session.py` | 1 | AC-1, AC-3 | `tests/agent/test_agent_session.py` | Derived from confirmed evidence |
| REQ-002 | Required Changes | `tests/agent/test_turn_persistence.py` | 1 | AC-2 | `tests/agent/test_turn_persistence.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes | `scripts/agent/repl_input_loop.py` | 2, 4 | AC-4 | `tests/agent/test_repl_error_handling.py` | Explicit in issue |
| REQ-003 | Required Changes | `tests/agent/test_repl_error_handling.py` | 2 | AC-4 | `tests/agent/test_repl_error_handling.py` | Explicit in issue |
| REQ-005 | Documentation Impact | `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` | 3 | AC-5 | Documentation gates | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-113409 -->
