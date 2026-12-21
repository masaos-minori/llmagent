## Goal

Move the `ctx.turn.current_turn_id = None` clear in `AuditEventEmitter.emit_turn_end` into a `finally` so it runs on every exit path, including a refused `append_event` (REQ-001: clear independent of the mandatory append outcome).

## Scope
**Release unit**: N/A: not part of a release unit

Frozen row 1 of `plans/20261221-102818_sessrev001_audit-failure-stuck-turn.md`. One file is modified: this module, the `emit_turn_end` method only.

## Assumptions

- Re-verified 2026-12-21 at HEAD `a3f83d580`: `emit_turn_end` body is `append_event(...)` then the optional `on_turn_end` callback, with the clear as the last statement at `scripts/agent/audit_event_emitter.py:143-154` (no `finally`); the clear is the only assignment to `None` for the field in `scripts/agent/` (Plan Background, citation check pass).
- `AuditUnavailableError` from `append_event` is the only typed refusal of a mandatory append (Plan Assumption, fail-closed protocol per landed auditack001).
- UNK-01 (Needs confirmation, non-blocking, recommended: idle): on a refused start append the end state becomes idle through this `finally`; the recommendation is recorded here, `emit_turn_start` itself is not changed. Pending with the owner.
- `build_turn_end_event` does not read `current_turn_id`, so the clear after the append preserves event content; confirmed by reading the method at HEAD (`:112-124`, details dict reads stats only).

## Design decisions

- The `finally` stays inside `emit_turn_end` rather than widening the orchestrator: this completes the landed turn004 exit-path invariant inside the emitter itself (Plan Design).
- On the success path the observable order stays append → callback → clear, so the restructure is behavior-preserving except on exception paths.

## Alternatives considered

- Clearing inside the orchestrator `finally` after the existing catch: rejected by the Plan — the orchestrator catch and reporting stay byte-identical (REQ-002).
- Clearing before the append: rejected — the current turn id must still be available to the append path; event content would change.

## Implementation
### Target file
`scripts/agent/audit_event_emitter.py`

### Procedure

Wrap the `emit_turn_end` body (`append_event` call plus the `on_turn_end` callback) in `try` and move `ctx.turn.current_turn_id = None` into the `finally`. No other change to the method; no `except` clause — the exception propagates unchanged.

### Method

Single-method restructure; the elapsed-time computation before the append stays as is.

### Details

- The `AuditUnavailableError` still propagates to the orchestrator, whose catch at `scripts/agent/orchestrator.py:223` and reporting stay unchanged (REQ-002).
- Test consumers that replace `emit_turn_end` with mocks (`tests/agent/test_orchestrator.py:3832,3863,4092`) bypass this clear and are not affected; the new tests in row 3 use the real emitter with `append_event` patched to raise.

## Compatibility considerations

- `tests/agent/test_orchestrator.py:1607,1630` assert the clear on success paths — unchanged behavior (Plan REQ-004).
- Overlap candidates judged compatible: row 2's docstring wording consumer; no other file depends on the clear placement.

## Security considerations

- N/A: no trust boundary, config, or secret change.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

| Check | Command | Expected |
|---|---|---|
| Refused-append tests | `uv run pytest tests/agent/test_orchestrator.py` | New tests pass; id cleared on the refused path; typed error propagates |
| Gates | `uv run python tools/run_validation_gates.py` | ruff and mypy report no finding |

## Completion criteria

- With `append_event` raising `AuditUnavailableError`, `current_turn_id is None` and the exception propagates (REQ-001, AC-1).
- Success-path order and reporting behavior byte-identical (REQ-002, AC-2).

## Out of Scope

- `append_event`, the orchestrator catch, `_ensure_idle`, `emit_turn_start` code; the docstring row (row 2); the test rows (rows 3, 4).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 2 | Wrap the `emit_turn_end` body in `try`/`finally` and move the clear into the `finally` (REQ-001) | Completed | 20261221-155139 | 20261221-155139 | Files changed: `scripts/agent/audit_event_emitter.py`. Step 2 stale check clean; full re-verification (freshness exit 2) confirmed `finally` absent at HEAD `a3f83d580`, single `None` assignment, orchestrator catch and `build_turn_end_event` unchanged. UNK-01 executed per recorded recommendation (idle end state on refused append); no change to `emit_turn_start`. |
| 3 | Run the validation sequence (`rules/toolchain.md`) (AC-6) | Completed | 20261221-155139 | 20261221-161915 | Gates fast mode Pass (module size, mock patch targets, reference table, docstrings, ADR checks, ruff format/check); mypy 713 files clean; lint-imports 10 kept; bandit single-file 0 findings (full-scan Medium 8/High 33 are pre-existing baseline, unaffected by this diff); no-bare-except ast-grep no hits. New tests land via documents 03/04; existing `tests/agent/test_orchestrator.py` run green 147 passed (success-path clear locks unchanged, REQ-004). End-of-batch full suite: 20213 passed, 1 skipped; diff-cover 100% on changed lines (`scripts/agent/audit_event_emitter.py`). One flaky failure in `tests/tools/test_workitem_status_update.py` (unrelated to this change, passed alone and on the rerun). |
| 5 | Documentation update per `docs/00_index.md` task-scope mapping | Completed | 20261221-155139 | 20261221-155139 | N/A: no docs/00_index.md task-scope mapping for `scripts/agent/audit_event_emitter.py` |
| 6 | Validate documentation | Completed | 20261221-155139 | 20261221-155139 | N/A: no documentation changes to validate |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-001`
- **Source issue**: `issues/20261221-012931_sessrev001_audit-failure-stuck-turn.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261221-102818_sessrev001_audit-failure-stuck-turn.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-144742
- **Related target files**: `scripts/agent/audit_event_emitter.py`
