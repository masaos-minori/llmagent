## Goal
- Make the `current_turn_id` clear in `AuditEventEmitter.emit_turn_end` independent of the mandatory audit append outcome, so a refused turn-end append can no longer leave an idle session permanently marked busy and refusing `load` / `clear_new`.

## Priority
Medium

## Scope
- **In-Scope**: moving the `ctx.turn.current_turn_id = None` clear into a `finally` inside `emit_turn_end`; tests locking the cleared state after a refused append and the still-usable `SessionTransitionService`; a comment-only docstring correction in `services/session_transition.py` where the "cleared by the turn-end audit event" sentence would otherwise become inaccurate; confirmation that the existing REQ-011 refusal reporting is unchanged.
- **Out-of-Scope**: changes to `append_event`, the orchestrator's `AuditUnavailableError` catch, `_ensure_idle`, or `emit_turn_start` code; the audit append protocol itself; the idle-vs-running signal redesign recorded as UNK-01 in the replrev004 issue; audit outage frequency measurement.
- **Dependencies**: N/A: none (the two predecessor issues, turn004 and auditack001, are landed; no ordering dependency between Plans or Issues remains open)
- **Depends on**: N/A: none

## Background
In `scripts/agent/audit_event_emitter.py`, `emit_turn_end` calls `append_event(...)` (fail-closed per the audit append protocol) and only then sets `ctx.turn.current_turn_id = None` — verified at HEAD as the only clear site for that field in `scripts/agent/` (the only assignment to `None`; all other `current_turn_id` mentions in `scripts/agent/` are reads or the `emit_turn_start` set). `Orchestrator._execute_turn`'s `finally` always calls `emit_turn_end` and catches `AuditUnavailableError`, logging "turn_end audit refused", reporting via `_on_error`, and not re-raising (a deliberate REQ-011 decision). `SessionTransitionService._ensure_idle` refuses `load` and `clear_new` whenever `ctx.turn.current_turn_id is not None`, and `SessionPersister.capture_snapshot` carries the stale turn id into `on_session_stop`. `services/session_transition.py`'s module docstring defines "turn active" as `current_turn_id` set, "cleared by the turn-end audit event". `tests/agent/services/test_session_transition.py` locks the refusal-while-running case; no test covers the audit-refusal stuck state.

## Problem
A transient audit-store outage at the turn-end moment leaves the session permanently marked busy: `/clear new` and `/session load` keep raising `SessionTransitionRefusedError` although the REPL is idle, until some later turn completes with both audit appends successful. The turn-start path has the mirror hazard in reverse (`emit_turn_start` sets the id before its own append, so a refused start append also leaves the id set with no turn running).

## Reason for Change
The landed turn004 issue established the invariant that turn-state clearing happens on every turn exit path; the audit-refusal branch is the surviving hole in that invariant. The stuck state is invisible: the only signal is the one-time "turn_end audit refused" warning.

## Implementation Intent
Clear `current_turn_id` in a `finally` around the `emit_turn_end` append/callback block, so a refused append still ends the turn cleanly while the refusal itself continues to be reported through the existing orchestrator route (warning + `_on_error`), unchanged.

## Requirements
- `REQ-001`: `ctx.turn.current_turn_id` is cleared on every `emit_turn_end` exit path, including when `append_event` raises `AuditUnavailableError`; the exception still propagates unchanged.
- `REQ-002`: The existing REQ-011 reporting behavior for a refused turn-end append (orchestrator warning "turn_end audit refused" + `_on_error`, no re-raise) is unchanged; `append_event`, the orchestrator catch, `_ensure_idle`, and `emit_turn_start` code are not modified.
- `REQ-003`: A test asserts `current_turn_id is None` and `SessionTransitionService.load` / `clear_new` no longer raise the busy refusal after a refused `emit_turn_end` append.
- `REQ-004`: Existing session-transition refusal tests and existing turn-end event tests stay green.
- `REQ-005`: Documentation and docstring statements about the clear semantics remain accurate after the clear moves into the `finally` (comment-only edit allowed).

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/audit_event_emitter.py` | Modify | Wrap the `emit_turn_end` append/callback block in `try`/`finally` and move `ctx.turn.current_turn_id = None` into the `finally`; no other change to the method. | REQ-001 | `scripts/agent/audit_event_emitter.py:143-154`: `append_event` runs first, clear is the last statement, no `finally`. | `tests/agent/test_orchestrator.py` new refused-append tests | Verified |
| `scripts/agent/services/session_transition.py` | Modify | Comment-only: correct the module docstring sentence "cleared by the turn-end audit event" to the post-fix semantics (cleared by the turn-end emit whether or not the append is accepted). No behavior or `_ensure_idle` change. | REQ-005 | `scripts/agent/services/session_transition.py:13` (module docstring sentence; verified manually in this cycle), `:137` (the refusal predicate inside the idle-check function, unchanged). | `tests/agent/services/test_session_transition.py` existing refusal tests | Verified |
| `tests/agent/test_orchestrator.py` | Modify | Add the refused turn-end append cases: emitter-level (`append_event` patched to raise `AuditUnavailableError` → id cleared, exception propagates) and orchestrator-level (warning + `_on_error`, no re-raise, `current_turn_id is None`). Use the real emitter with a failing `append_event`, not a mocked `emit_turn_end`. | REQ-001, REQ-002, REQ-003 | `tests/agent/test_orchestrator.py:1607,1630` (teardown clear assertions on success paths); no existing test patches `append_event` to raise `AuditUnavailableError` at turn end. | new tests in this file | Verified |
| `tests/agent/services/test_session_transition.py` | Modify | Add the audit-refusal stuck-state test: with the real ctx and a refused `emit_turn_end` append, `load` / `clear_new` no longer raise "turn is still running". | REQ-003 | `tests/agent/services/test_session_transition.py:335` (`test_active_turn_is_refused_without_any_change` locks the busy refusal; no refused-emit case exists). | new test in this file | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/orchestrator.py` | The `finally` (lines 221-244) always calls `emit_turn_end` and holds the REQ-011 `AuditUnavailableError` catch that must stay unchanged; it is the route the new orchestrator-level test exercises. | REQ-002 |
| `scripts/agent/tool_audit.py` | `append_event` fail-closed semantics (`mandatory=True` default, typed `AuditUnavailableError` refusal); must not be modified. | REQ-001, REQ-002 |
| `scripts/agent/session_persister.py` | `capture_snapshot` carries `ctx.turn.current_turn_id` into `on_session_stop` (line 181); motivation for the stale-id harm, unchanged. | REQ-001 |
| `scripts/agent/startup_component_init.py` | `on_turn_end=self._view.write_turn_end` wiring (line 122): the view callback stays skipped on a refused append — recorded observation, out of scope. | REQ-002 |
| `tests/agent/_session_test_store.py` | Shared session DDL / fake store used by the transition test fixture. | REQ-003 |

## Acceptance Criteria
- `AC-1` (REQ-001): With `append_event` raising `AuditUnavailableError`, `emit_turn_end` leaves `ctx.turn.current_turn_id is None` and the exception propagates to the caller.
- `AC-2` (REQ-002): A refused turn-end append still produces the "turn_end audit refused" warning and the `_on_error` report at the orchestrator, with no re-raise; `append_event`, the orchestrator catch, `_ensure_idle`, and `emit_turn_start` are byte-identical except the `session_transition.py` docstring comment.
- `AC-3` (REQ-003): After a simulated refused turn-end append, `SessionTransitionService.load` and `clear_new` complete without the busy refusal.
- `AC-4` (REQ-004): `tests/agent/services/test_session_transition.py` and the existing turn-end tests in `tests/agent/test_orchestrator.py` pass unchanged.
- `AC-5` (REQ-005): `scripts/agent/services/session_transition.py`'s docstring sentence matches the post-fix clear semantics.
- `AC-6` (all): `uv run ruff check` and the CI mypy form report no finding on the changed files.

## Tests
- New emitter-level test in `tests/agent/test_orchestrator.py`: patch `append_event` to raise `AuditUnavailableError`; call `emit_turn_end` through the real emitter; assert the id is cleared and the typed error propagates (REQ-001).
- New orchestrator-level test in `tests/agent/test_orchestrator.py`: full `_execute_turn` with a refused turn-end append; assert warning log, `_on_error` call, no re-raise of the audit error, and `current_turn_id is None` (REQ-002, REQ-003).
- New transition test in `tests/agent/services/test_session_transition.py`: real ctx with a set turn id, refused `emit_turn_end` append, then `load` / `clear_new` succeed (REQ-003).
- Regression: existing refusal-while-running, running-workflow refusal, and turn-end event tests stay green (REQ-004).
- Targeted pytest only (these two modules plus their dependencies); no full-suite run, per the issue's Testing Expectations.

## Documentation Impact
N/A: no `docs/*.md` change required. The only affected statement is the `scripts/agent/services/session_transition.py` module docstring (REQ-005), covered by a target-file row above; no document in `docs/00_index.md`'s task mapping states the clear semantics (repo-wide grep found the sentence only in that docstring).

## Assumptions
- `AuditUnavailableError` from `append_event` is the only typed refusal of a mandatory append (fail-closed protocol per auditack001, landed).
- `emit_turn_end` is reached on every turn exit path through `Orchestrator._execute_turn`'s `finally` (verified at HEAD; turn004 invariant).
- No `deploy.sh` change: all target files are existing modules already synced.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Intended `current_turn_id` state when `emit_turn_start`'s own append fails. Needs confirmation. Post-fix, the orchestrator `finally` still calls `emit_turn_end`, whose `finally` now clears the id, so the end state on that path becomes idle. The recommended reading is idle (the turn never ran), locked by a test asserting `current_turn_id is None` after a refused start append; `emit_turn_start` code itself is not changed per the issue's instruction. | Owner decision on whether "idle" is the required end state for a refused start append. | Confirm with the owner; if a different decision is required, report it instead of changing `emit_turn_start` (issue's AI Implementation Instruction). Recommended proposal: accept idle and lock it with the new emitter/orchestrator test style. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/audit_event_emitter.py` | Modify | Low: one method's clear placement; caller signature unchanged | 2 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/services/session_transition.py` | Modify | Low: docstring comment only | 7 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_orchestrator.py` | Modify | Low: test only | 15 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/services/test_session_transition.py` | Modify | Low: test only | 9 | High (100% single author) | not applicable (rsynced) |

## Design
- Clear placement: wrap the `emit_turn_end` body (`append_event` call plus the `on_turn_end` callback) in `try` and move `ctx.turn.current_turn_id = None` into the `finally`. The `AuditUnavailableError` still propagates to the orchestrator, whose catch and reporting stay byte-identical (REQ-002). This completes the turn004 exit-path invariant inside the emitter itself rather than by widening the orchestrator.
- Callback observation: on a refused append the `on_turn_end` view callback (`scripts/agent/startup_component_init.py:122`, `write_turn_end`) stays skipped — the current behavior today; the issue's instruction moves only the clear, so callback placement is deliberately unchanged. Recorded here as an observation, not a change.
- Start-side hazard: `emit_turn_start` sets `current_turn_id` (`scripts/agent/audit_event_emitter.py:80`) before its append (`:81-88`) (corrected in this cycle's adversarial verification; stale line numbers at plan time). On a start-append refusal the orchestrator `finally` still calls `emit_turn_end`, and after this change its `finally` clears the id even though that append is also refused by the same outage. Net effect: the start-side hazard is closed on the outage path without touching `emit_turn_start`. The intended end state for that path is UNK-01 (recommended: idle).
- Consumer scan (`scan_change_consumers.py --seed emit_turn_end`): `scripts/agent/orchestrator.py:223` is the only production caller — signature unchanged, not affected; `tests/agent/test_orchestrator.py:3832,3863,4092` replace `emit_turn_end` with mocks and bypass the clear — not affected (new tests must use the real emitter so the clear is actually exercised); testmon candidates (5 recorded tests execute `audit_event_emitter.py` via `tests/agent/test_orchestrator.py`; `tests/agent/workflow/test_adapter_store_ownership.py`) — regression-checked by REQ-004; docs references corrected in this cycle: no `docs/10_adr/` line currently cites `emit_turn_end` or the clear (`rg` finds none; the plan-time citations adr_01 index at line 251 and adr_02_02_001 at lines 183 and 222 are stale), so no ADR consumer is affected and the only wording consumer is the `session_transition.py` module docstring sentence (target row 2). Scan report states candidates only; testmon state line read.
- Predictable fallout check: no file adds a module or changes an inventory/tool list or a covered instruction file; `scripts/agent/audit_event_emitter.py` is 5702 bytes and shrinks or stays flat (one `try/finally` restructure), below the module-size threshold. Not affected.
- Module dependency direction: unchanged. `audit_event_emitter.py` imports (`agent.tool_audit`, `audit_store.events`, `shared.otel_tracer`) are unchanged and already conform to the import-layer contract in `skills/DESIGN.md`.
- Size class: Path B by the routing rule (4 `Implementation Target Files` rows exceed the Path A limit of 3; reclassified at the Step 8a sizing check). The change itself remains narrow: no new symbols, no signature change, no config or schema change. Path B analysis results:
  - Architecture: `lint-imports` reports 10 contracts kept, 0 broken; `audit_event_emitter.py` imports (`agent.tool_audit`, `audit_store.events`, `shared.otel_tracer`) are unchanged by this Plan, so no layer edge is added or removed.
  - Dependency graphing: `rg "from agent.audit_event_emitter import"` finds one production importer (`scripts/agent/orchestrator.py`); the concrete change list is exactly the 4 `Implementation Target Files` rows; `emit_turn_end` call sites are recorded in the Consumer scan bullet above.
  - Historical analysis: `Churn (30d)` and `Bus Factor` filled per `tools/fill_affected_areas.py` (`audit_event_emitter.py` 2, `session_transition.py` 7, `test_orchestrator.py` 15, `test_session_transition.py` 9; all single-author). High churn on `test_orchestrator.py` is test-only and mitigated by REQ-004 regression scope.
  - Operational dependency inspection: not applicable (no MCP server, DB, or dependency-upgrade change; `pip-audit` not run). Persisted schema check: not applicable (no DDL or migration).

## Implementation steps
1. **Phase 1: Preparation / Refactoring (if needed)**
   - [ ] Step 1: Add the failing tests first: emitter-level refused-append test and orchestrator-level refused turn-end append test (warning + `_on_error` + `current_turn_id is None`) in `tests/agent/test_orchestrator.py`; confirm the clear assertions fail against the current code (red) (REQ-001, REQ-002; `tests/agent/test_orchestrator.py`)
2. **Phase 2: Core Logic Implementation**
   - [ ] Step 2: Wrap the `emit_turn_end` append/callback block in `try`/`finally` and move `ctx.turn.current_turn_id = None` into the `finally`; no other change to the method, to `append_event`, to the orchestrator catch, to `_ensure_idle`, or to `emit_turn_start` (REQ-001; `scripts/agent/audit_event_emitter.py`)
   - [ ] Step 3: Add the transition test: after a refused `emit_turn_end` append on a real ctx with a set turn id, `load` and `clear_new` complete without the busy refusal (REQ-003; `tests/agent/services/test_session_transition.py`)
   - [ ] Step 4: Correct the `session_transition.py` module docstring sentence "cleared by the turn-end audit event" to match the post-fix semantics (comment-only) (REQ-005; `scripts/agent/services/session_transition.py`)
3. **Phase 3: Deployment & Verification**
   - [ ] Step 5: Run the targeted pytest modules, then `uv run python tools/run_validation_gates.py` for ruff/mypy on the changed files; existing refusal and turn-end tests stay green; no deploy.sh change (no new module) (REQ-004, AC-6; all Implementation Target Files)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/audit_event_emitter.py` | Unit (new refused-append cases) | `uv run pytest tests/agent/test_orchestrator.py` | New tests pass; id cleared on the refused path; typed error still propagates. |
| `scripts/agent/services/session_transition.py` | Integration-style (real ctx, refused emit, then transition) | `uv run pytest tests/agent/services/test_session_transition.py` | `load` / `clear_new` succeed after a refused turn-end append; existing refusal tests stay green. |
| `scripts/agent/orchestrator.py` (reference) | Unit (existing turn-end event tests) | `uv run pytest tests/agent/test_orchestrator.py` | Existing success-path and teardown-clear tests pass unchanged. |
| All changed files | Static gates | `uv run python tools/run_validation_gates.py` | ruff and mypy report no finding; pytest passes. |

## Risks
- **Risk**: New tests that mock `emit_turn_end` would bypass the clear and hide regressions. → **Mitigation**: the new refused-append tests use the real emitter with `append_event` patched to raise, per the Implementation Target Files row for `tests/agent/test_orchestrator.py`.
- **Risk**: The fix makes the refused start-append path end in an idle session while recording no audit event, so a refused turn produces a session transition-usable state with only a warning as trace. → **Mitigation**: accepted within REQ-011's reporting route (warning + `_on_error` remain); the state decision is tracked as UNK-01 for owner confirmation.
- **Risk**: Existing tests that replace `emit_turn_end` with mocks (lines 3832, 3863, 4092) no longer reflect production clear behavior. → **Mitigation**: unchanged (behavior-preserving for those tests); the new real-emitter tests provide the coverage, and REQ-004 keeps them green.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: Add the failing tests in `tests/agent/test_orchestrator.py` (REQ-001, REQ-002) | Completed | 2026-12-21 | 20261221-161915 | Newly generated procedure document this cycle; step mapping decided by owner (test row with its own document). Completed via procedure document 03: red-first verified, file green 149 passed. |
| 2 | Phase 2: Emitter `finally` change, transition test, docstring correction (REQ-001, REQ-003, REQ-005) | Completed | 2026-12-21 | 20261221-161915 | Newly generated procedure documents this cycle. Completed via procedure documents 01, 02, 04. |
| 3 | Phase 3: Run the targeted pytest modules and validation gates (REQ-004, AC-6) | Pending | — | — | Unmapped, check-only: carried out by code-implementation |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261221-144742_01_scripts_agent_audit_event_emitter.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261221-144742_02_scripts_agent_services_session_transition.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261221-144742_03_tests_agent_test_orchestrator.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261221-144742_04_tests_agent_services_test_session_transition.py.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261221-012931_sessrev001_audit-failure-stuck-turn.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261221-102818
- **Evidence revision**: 9df0c17934f21968ae3d8916a0d92c9b1ce7a492 — the 40-hex HEAD at which the evidence was verified; print it with tools/check_evidence_freshness.py record
- **Related target files**: `scripts/agent/audit_event_emitter.py`, `scripts/agent/services/session_transition.py`, `tests/agent/test_orchestrator.py`, `tests/agent/services/test_session_transition.py` — the full list of `File Path` values from `Implementation Target Files` above, once `Frozen`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes 1; Implementation Intent | `scripts/agent/audit_event_emitter.py` | 2 | AC-1 | `tests/agent/test_orchestrator.py` new refused-append tests | Confirmed by repository evidence |
| REQ-002 | Constraints 3; Required Changes 3 | `scripts/agent/audit_event_emitter.py` | 2 | AC-2 | existing orchestrator refusal-report behavior | Explicit in issue |
| REQ-003 | Required Changes 2; Acceptance Criteria 1 | `tests/agent/services/test_session_transition.py` | 3 | AC-3 | new transition test | Confirmed by repository evidence |
| REQ-001 | Required Changes 1 | `tests/agent/test_orchestrator.py` | 1 | AC-1 | new emitter/orchestrator tests | Confirmed by repository evidence |
| REQ-002 | Constraints 3 | `tests/agent/test_orchestrator.py` | 1 | AC-2 | new orchestrator-level refused-append test | Confirmed by repository evidence |
| REQ-004 | Acceptance Criteria 2 | `tests/agent/services/test_session_transition.py` | 5 | AC-4 | existing refusal-while-running tests | Confirmed by repository evidence |
| REQ-005 | Documentation Impact; Background (docstring sentence) | `scripts/agent/services/session_transition.py` | 4 | AC-5 | docstring review in Step 4 | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261221-144742 -->
