# Clear the current turn id even when the turn-end audit append is refused

## Priority
Medium

## Summary
`AuditEventEmitter.emit_turn_end` clears `ctx.turn.current_turn_id` only after the mandatory `append_event` call succeeds, and the orchestrator swallows the resulting `AuditUnavailableError` without re-raising. One refused audit append therefore leaves `current_turn_id` set on an idle session, and every session transition is then refused as "A turn is still running".

## Background
In `scripts/agent/audit_event_emitter.py`, `emit_turn_end` runs `append_event(...)` (fail-closed per the audit append protocol) and only then `ctx.turn.current_turn_id = None` — the only clear site for that field in `scripts/agent/`. `Orchestrator._execute_turn`'s `finally` catches `AuditUnavailableError` from the turn-end emit, logs "turn_end audit refused", reports via `_on_error`, and does not re-raise (a deliberate REQ-011 decision). `SessionTransitionService._ensure_idle` refuses `load` and `clear_new` whenever `ctx.turn.current_turn_id is not None`, and `SessionPersister.capture_snapshot` carries the stale turn id into `on_session_stop`. `services/session_transition.py`'s own docstring defines "turn active" as `current_turn_id` set, "cleared by the turn-end audit event". `tests/agent/services/test_session_transition.py` locks the refusal-while-running case; no test covers the audit-refusal stuck state.

## Problem
A transient audit-store outage at the turn-end moment silently leaves the session permanently marked busy: `/clear new` and `/session load` keep raising `SessionTransitionRefusedError` although the REPL is idle, until some later turn completes with both audit appends successful. The turn-start path has the mirror hazard in reverse (id set before its append, so a refused start append also leaves the id set with no turn running).

## Reason for Change
`issues/done/` turn004 established the invariant that turn-state clearing happens on every turn exit path; the audit-refusal branch is the surviving hole in that invariant. The stuck state is invisible: the only log line is the one-time "turn_end audit refused" warning.

## Implementation Intent
Make the turn-id clear independent of the audit append outcome: clear `current_turn_id` in a `finally` around the `emit_turn_end` append (mirroring the audit event's build data being unaffected), so a refused append still ends the turn cleanly while the refusal itself continues to be reported as it is today.

## Target Files or Areas
- `scripts/agent/audit_event_emitter.py` (`emit_turn_end`)
- `scripts/agent/orchestrator.py` (`_execute_turn` finally, reference)
- `tests/agent/services/test_session_transition.py` and the audit-emitter tests

## Required Changes
- `current_turn_id` is cleared on every `emit_turn_end` exit path, including `AuditUnavailableError`.
- A test asserts `current_turn_id is None` and `SessionTransitionService` stays usable after a refused `emit_turn_end` append.
- The existing REQ-011 reporting behavior (warning + `_on_error`) unchanged.

## Constraints
- The mandatory-append semantics of `append_event` (fail-closed audit) unchanged: the issue is the clear placement, not making the append optional.
- `emit_turn_start` ordering (id set before append) must be re-checked: if the start append can also fail, state the intended end state (turn considered active or rolled back) and lock it with the same test style.
- No re-raise of `AuditUnavailableError` at the orchestrator: REQ-011's non-swallow-but-don't-reraise decision stands.

## Acceptance Criteria
- After a simulated refused turn-end append, `ctx.turn.current_turn_id` is `None` and `load`/`clear_new` no longer raise the busy refusal.
- Existing session-transition refusal tests stay green.
- `uv run ruff check` and the CI mypy form report no finding on the changed files.

## Testing Expectations
Targeted pytest on `tests/agent/services/test_session_transition.py` and the audit-emitter test module; add the refused-append case. No full-suite run.

## Documentation Impact
None by default. If the audit-store or session documentation states that turn state is cleared by the turn-end event, confirm the sentence remains true after the clear moves into the `finally`.

## Out of Scope
The audit append protocol itself (`issues/done/` auditack001), the idle-vs-running signal redesign recorded as UNK-01 (`issues/20261221-010541_replrev004_explicit-turn-persistence-boundary.md`), and audit outage frequency measurement.

## Dependencies
- `issues/done/20261021-093421_turn004_turn-end-events-duplicated-or-missing.md` (landed) — the exit-path invariant this issue completes.
- `issues/done/20261211-103015_auditack001_audit-append-uncertainty.md` (landed) — the append-failure protocol that produces `AuditUnavailableError`.

## Unresolved Questions
- Intended `current_turn_id` state when `emit_turn_start`'s own append fails (`Needs confirmation`; the issue presumes "active" is the safe reading only if the turn actually runs).

## AI Implementation Instruction
Move only the clear into a `finally` within `emit_turn_end` and add the tests. Do not change `append_event`, the orchestrator's catch, or `_ensure_idle`. If the start-append case needs a different decision, report it instead of changing `emit_turn_start`.

## Traceability
- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261221-012931
- **Related target files**: `scripts/agent/audit_event_emitter.py`, `scripts/agent/orchestrator.py`, `tests/agent/services/test_session_transition.py`
