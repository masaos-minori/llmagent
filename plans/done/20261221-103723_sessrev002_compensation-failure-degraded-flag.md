## Goal
- Make `TurnPersistence.rollback_partial_turn` mark the session degraded when its compensation itself fails, closing the asymmetry with `_fail_from_error` so the documented REQ-004 divergence circuit-breaker engages on both entry points.

## Priority
Medium

## Scope
- **In-Scope**: adding `session.mark_degraded()` to the failing-compensation branch of `rollback_partial_turn`; documenting the boolean return semantics for a failed compensation in its docstring; a `TestRollbackPartialTurn` case injecting a `sqlite3.Error` from `_compensate` and asserting the degraded state and the audit-visible consequence.
- **Out-of-Scope**: the partial-text derivation on the same orchestrator branch (replrev003); compensation internals (`_compensate` itself); the degraded-flag lifecycle beyond this site; the orchestrator's `except BaseException` branch code.
- **Dependencies**: N/A: none (REQ-004/AC-3 and the state-model docs already state the invariant this Plan enforces on the second entry point; no ordering dependency between Plans or Issues)
- **Depends on**: N/A: none

## Background
In `scripts/agent/turn_persistence.py`, `_fail_from_error` wraps `_compensate()` in `try/except sqlite3.Error`, sets `CompensationStatus.FAILED`, calls `session.mark_degraded()` (lines 317-318), and raises `ConversationPersistenceError` with the status (REQ-004/AC-3, covered by `TestCompensationStatus`, including `test_failed_compensation_reports_failed_and_marks_degraded` at `tests/agent/test_turn_persistence.py:722`). `rollback_partial_turn` (lines 329-348, corrected in this cycle's adversarial verification; stale line numbers at plan time) — used when a non-persistence exception reaches `Orchestrator._execute_turn`'s `except BaseException` branch after a committed write (verified at HEAD, `scripts/agent/orchestrator.py:216-220`) — wraps the same `_compensate()` call, but its `except sqlite3.Error` only logs; the `finally` restores memory history and the undo floor, and the method returns `True`. `TestRollbackPartialTurn` (`tests/agent/test_turn_persistence.py:225-275`) holds only the True/False pair with no failing-compensation case. `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` (line 62) states unconditionally that a session whose compensation failed is marked degraded and the next turn is refused at the turn entry — the gate is `scripts/agent/repl_input_loop.py:448` (`ctx.session.is_degraded`), verified at HEAD.

## Problem
When compensation itself fails on this path, the DB keeps the turn's partial rows while memory is rolled back, the session stays non-degraded, and the audit line reports `was_compensated=True` as a successful compensation. The next turn runs against diverged memory/DB state, and the repository's chosen divergence circuit-breaker (`is_degraded` gating) never engages.

## Reason for Change
The docs and REQ-004 already define compensation failure as a degraded-session condition; one of the two entry points silently bypasses it, and no test exercises that bypass.

## Implementation Intent
On compensation failure inside `rollback_partial_turn`, call `session.mark_degraded()` before returning, so both entry points enforce the same REQ-004 consequence. Keep the boolean return contract and define in the docstring what `True` means when the compensation failed, rather than changing the return type.

## Requirements
- `REQ-001`: The failing-compensation path of `rollback_partial_turn` (its `except sqlite3.Error` branch) calls `self.session.mark_degraded()`, mirroring `_fail_from_error`'s REQ-004 consequence.
- `REQ-002`: The boolean return contract is kept; the docstring explicitly defines the value for a failed compensation (`True` = compensation was attempted; on failure the DB may retain partial rows and the session is degraded), so the audit `was_compensated` mapping is defined rather than redefined silently.
- `REQ-003`: The `finally` memory restore (`restore_messages`, undo-floor reset) is unchanged; the `_write_committed` early-return (`False`) is unchanged; `ConversationPersistenceError` taxonomy is unchanged and this path raises no new exception type.
- `REQ-004`: A `TestRollbackPartialTurn` case injects a `sqlite3.Error` from `_compensate` and asserts the degraded state (`session.is_degraded`), the unchanged memory restore, and the audit-visible consequence (the `True` return that the orchestrator maps to `was_compensated="true"`, matching the docstring semantics).
- `REQ-005`: Existing tests stay green: the `TestRollbackPartialTurn` True/False pair, `TestCompensationStatus`, and the orchestrator failure-path tests that already assert `was_compensated == "true"` (`tests/agent/test_orchestrator.py:1683,1711`).

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/turn_persistence.py` | Modify | In `rollback_partial_turn`'s `except sqlite3.Error` branch, call `self.session.mark_degraded()` alongside the existing error log; extend the method docstring to define the `True` value for a failed compensation (attempted; rows may remain; session degraded). No change to `_compensate`, the `finally` restore, the early return, or `_fail_from_error`. | REQ-001, REQ-002 | `scripts/agent/turn_persistence.py:329-348` (no `mark_degraded` in the failure branch; corrected this cycle), `:317-318` (`_fail_from_error` mirror site). | `tests/agent/test_turn_persistence.py` new case | Verified |
| `tests/agent/test_turn_persistence.py` | Modify | Add a `TestRollbackPartialTurn` case: committed write, `_compensate` failing with `sqlite3.Error`, `rollback_partial_turn()` returns `True`, `session.is_degraded` is `True`, memory history and undo floor are restored. | REQ-004, REQ-003 | `tests/agent/test_turn_persistence.py:225-275` (`TestRollbackPartialTurn` has only the True/False pair); failure-injection fixture pattern at `:363` (`test_failing_restore_leaves_rows_and_raises`); degraded pattern at `:722`. | new case in this file | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/orchestrator.py` | The `except BaseException` branch (lines 216-220) calls `rollback_partial_turn` and maps its return to `was_compensated`; unchanged, but defines the audit-visible consequence the new test locks. | REQ-002, REQ-004 |
| `scripts/agent/session.py` | `is_degraded` (line 88) and `mark_degraded` (line 98) — the state the new call sets. | REQ-001 |
| `scripts/agent/repl_input_loop.py` | Line 448 `ctx.session.is_degraded` turn-entry gate — the circuit-breaker that the fix makes engage; unchanged. | REQ-001 |
| `tests/agent/test_orchestrator.py` | Existing failure-path assertions `was_compensated == "true"` (lines 1683, 1711) lock the audit mapping; regression scope, no edit expected. | REQ-005 |
| `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` | Line 62 states the degraded-on-compensation-failure invariant and the turn-entry refusal; the code catches up to this text, docs stay as written. | REQ-001 |

## Acceptance Criteria
- `AC-1` (REQ-001): With compensation failing inside `rollback_partial_turn`, `session.is_degraded` is `True` (new test).
- `AC-2` (REQ-002): The `rollback_partial_turn` docstring states the meaning of `True` for a failed compensation, and the new test asserts the `True` return on that path (the value the orchestrator records as `was_compensated="true"`).
- `AC-3` (REQ-003): On the failing-compensation path the memory history and undo floor are still restored and no new exception is raised (new test assertions).
- `AC-4` (REQ-005): `tests/agent/test_turn_persistence.py` passes with the new case; the orchestrator failure-path tests stay green.
- `AC-5` (all): `uv run ruff check` and the CI mypy form report no finding on the changed files.

## Tests
- New `TestRollbackPartialTurn` case in `tests/agent/test_turn_persistence.py`: committed turn write, compensation failing with `sqlite3.Error` (fixture failure-injection per the existing `wired` pattern), assert `True` return, `session.is_degraded`, history and undo-floor restore (REQ-004, REQ-003).
- Regression: existing `TestRollbackPartialTurn` True/False pair, `TestCompensationStatus`, and `tests/agent/test_orchestrator.py` failure-path tests (already asserting `was_compensated == "true"`) pass unchanged (REQ-005).
- Targeted pytest on `tests/agent/test_turn_persistence.py` plus the orchestrator failure-path tests; no full-suite run, per the issue's Testing Expectations.

## Documentation Impact
N/A: no `docs/*.md` change required. The shipped state-model doc already states the invariant (line 62) and the code catches up to it; the only new text is the `rollback_partial_turn` docstring (REQ-002), inside a target file.

## Assumptions
- `mark_degraded()` is a plain state setter on `AgentSession` and cannot itself fail on this path (verified signature at `scripts/agent/session.py:98`).
- The turn-entry degraded gate (`scripts/agent/repl_input_loop.py:448`) and the transition-based clearing (generation advance, per the state-model doc) already behave correctly once the flag is set; this Plan only makes the flag get set.
- The `wired` fixture's failure-injection hook can make the compensation delete/restore raise `sqlite3.Error` (pattern already used at `tests/agent/test_turn_persistence.py:363`).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether `was_compensated=True` for a failed compensation is acceptable as "the compensation attempt ran" or must become distinguishable in audit. Needs confirmation. Recommended proposal: keep the boolean (attempted semantics, documented in the docstring); the distinguishing signal is the degraded session state plus the error log, not the audit field. | Audit-consumer reading of the `was_compensated` field. | Owner decision. Per the issue's instruction, if a distinct audit representation is required, record it in the docstring and audit docs rather than silently redefining the boolean; report the need instead of changing the representation in this Plan. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/turn_persistence.py` | Modify | Low: one branch of one method plus its docstring; caller mapping unchanged | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_turn_persistence.py` | Modify | Low: test only | 5 | High (100% single author) | not applicable (rsynced) |

## Design
- Fix shape: add `self.session.mark_degraded()` inside `rollback_partial_turn`'s existing `except sqlite3.Error` branch, mirroring `_fail_from_error` (lines 317-318). No `CompensationStatus` is produced on this path and the return type stays `bool`, per the issue's constraint; the alternative (`returning CompensationStatus`) is rejected because it would change the caller's `was_compensated = bool(compensated)` derivation (`scripts/agent/orchestrator.py:219`) and the audit value silently — exactly what the issue's instruction forbids.
- Audit semantics: `True` is re-documented as "compensation ran (attempted)", which already matches the existing orchestrator tests that assert `was_compensated == "true"` on compensated failure paths (`tests/agent/test_orchestrator.py:1683,1711`); a failed attempt keeps `True` and the degraded flag is the distinguishing signal. Tracked as UNK-01.
- Circuit-breaker effect: the flag engages the existing turn-entry gate (`scripts/agent/repl_input_loop.py:448`); no gate change is planned. Clearing remains out of scope (per the issue's Out-of-Scope and the state-model doc's "clearing is a separate follow-up work item").
- Consumer scan (`scan_change_consumers.py --seed rollback_partial_turn`): production caller `scripts/agent/orchestrator.py:217` — return contract unchanged, not affected; import candidates are all test modules (`test_llm_turn_executor.py`, `test_llm_turn_runner.py`, `test_orchestrator.py`, `test_repl_error_handling.py`, `test_tool_round_completion.py`, `test_turn_persistence.py`) importing the module's other symbols — not affected; testmon state line: 7 recorded test files execute `scripts/agent/turn_persistence.py` — these form the REQ-005 regression scope beyond the two named modules. Scan report states candidates only; testmon state line read.
- Predictable fallout check: no new module, inventory/tool change, or covered instruction file text; `scripts/agent/turn_persistence.py` is 15037 B and gains a few lines, within the module-size headroom. Not affected.
- Module dependency direction unchanged: no new imports in `turn_persistence.py`; `lint-imports` was reported 10 contracts kept, 0 broken at this HEAD in the same batch, and this change adds no import edge.
- Size class: Path A (2 target rows, direct verification of the target files and their tests).

## Implementation steps
1. **Phase 1: Preparation / Refactoring (if needed)**
   - [ ] Step 1: Add the failing `TestRollbackPartialTurn` compensation-failure case (injected `sqlite3.Error`, assert `True` return, `session.is_degraded`, history and undo-floor restore); confirm it fails against the current code (red) (REQ-004, REQ-003; `tests/agent/test_turn_persistence.py`)
2. **Phase 2: Core Logic Implementation**
   - [ ] Step 2: Add `self.session.mark_degraded()` to `rollback_partial_turn`'s `except sqlite3.Error` branch and extend its docstring with the failed-compensation semantics of `True`; no change to `_compensate`, the `finally`, the early return, or `_fail_from_error` (REQ-001, REQ-002; `scripts/agent/turn_persistence.py`)
3. **Phase 3: Deployment & Verification**
   - [ ] Step 3: Run targeted pytest on `tests/agent/test_turn_persistence.py` and the orchestrator failure-path tests, then `uv run python tools/run_validation_gates.py` for ruff/mypy on the changed files; no deploy.sh change (no new module) (REQ-005, AC-5; all Implementation Target Files)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/turn_persistence.py` | Unit (new failing-compensation case) | `uv run pytest tests/agent/test_turn_persistence.py` | New case passes: degraded set, `True` return, memory restored. |
| `scripts/agent/orchestrator.py` (reference) | Unit (existing failure-path tests) | `uv run pytest tests/agent/test_orchestrator.py` | Existing `was_compensated == "true"` assertions stay green. |
| `scripts/agent/turn_persistence.py` (regression) | Unit (testmon-adjacent modules) | `uv run pytest tests/agent/test_turn_persistence.py tests/agent/test_repl_error_handling.py` | No regression in modules that exercise the file per the consumer scan. |
| All changed files | Static gates | `uv run python tools/run_validation_gates.py` | ruff and mypy report no finding; pytest passes. |

## Risks
- **Risk**: Newly engaging the degraded flag turns a previously-silent compensation failure into a refused next turn at the REPL — a user-visible behavior change. → **Mitigation**: this is the documented invariant (`docs/23_agent/agent_04_01_state-and-persistence-state-model.md` line 62); the session transition starts a fresh non-degraded session (generation advance), so recovery remains available.
- **Risk**: `was_compensated=True` on a failed compensation can still read as "successful" to audit consumers. → **Mitigation**: docstring defines the attempted semantics (REQ-002); the degraded flag and the error log carry the distinction; UNK-01 records the owner confirmation before any representation change.
- **Risk**: The failure-injection test could exercise the wrong compensation path (pre-rewrite image restore vs append-only delete). → **Mitigation**: mirror the existing injection patterns (`tests/agent/test_turn_persistence.py:363` for failing restore, the append-only pair at 225-275 for the committed-write precondition).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: Add the failing compensation-failure case in `tests/agent/test_turn_persistence.py` (REQ-004, REQ-003) | Completed | 2026-12-21 | 20261221-164910 | Newly generated procedure document this cycle; step mapping decided by owner (test row with its own document). Completed via procedure document 02: red-first verified, file green 28 passed. |
| 2 | Phase 2: Add `mark_degraded()` to the failing branch and the docstring semantics (REQ-001, REQ-002) | Completed | 2026-12-21 | 20261221-164910 | Newly generated procedure document this cycle. Completed via procedure document 01. |
| 3 | Phase 3: Run targeted pytest and validation gates (REQ-005, AC-5) | Pending | — | — | Unmapped, check-only: carried out by code-implementation |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261221-150457_01_scripts_agent_turn_persistence.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261221-150457_02_tests_agent_test_turn_persistence.py.md | 1,3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261221-012932_sessrev002_compensation-failure-degraded-flag.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261221-103723
- **Evidence revision**: a3f83d5809f3e769857d172fa4dab53b89fec9c9
- **Related target files**: `scripts/agent/turn_persistence.py`, `tests/agent/test_turn_persistence.py` — the full list of `File Path` values from `Implementation Target Files` above, once `Frozen`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes 1; Implementation Intent | `scripts/agent/turn_persistence.py` | 2 | AC-1 | new `TestRollbackPartialTurn` case | Confirmed by repository evidence |
| REQ-002 | Implementation Intent; Acceptance Criteria 2 | `scripts/agent/turn_persistence.py` | 2 | AC-2 | docstring + new case `True` assertion; `tests/agent/test_orchestrator.py:1683,1711` mapping | Confirmed by repository evidence |
| REQ-003 | Constraints 1-3 | `scripts/agent/turn_persistence.py` | 2 | AC-3 | new case restore assertions | Explicit in issue |
| REQ-004 | Required Changes 2; Testing Expectations | `tests/agent/test_turn_persistence.py` | 1 | AC-1, AC-2, AC-3 | new case in this file | Confirmed by repository evidence |
| REQ-005 | Acceptance Criteria 3 | `tests/agent/test_turn_persistence.py` | 3 | AC-4 | targeted pytest run; orchestrator failure-path tests | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261221-150457 -->
