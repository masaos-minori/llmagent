## Goal
Make `emit_turn_start` and `emit_turn_end` in `scripts/agent/audit_event_emitter.py` append with `mandatory=False`, for `REQ-001`. Plan: `plans/20261224-172235_auditrec001_lifecycle-audit-best-effort.md`.

## Scope
**Release unit**: best-effort-switch
- In scope: the two append calls and the two docstrings of `AuditEventEmitter`.

## Assumptions
- `emit_turn_start` is awaited inside the turn `try` of `Orchestrator._execute_turn` (`scripts/agent/orchestrator.py`), so today a refusal fails the turn there (code-read only; Plan UNK-04). The new unit test is the evidence after the change.
- UNK-02 (non-blocking): a refused `turn_end` is now counted and warned by `count_and_report` and no longer reaches `on_error` with the typed refusal. Read the `on_error` consumers of `Orchestrator` before the edit to confirm that no consumer depends on it; the warning and counter remain the report.
- The orchestrator `turn_end` handler stays as a defensive guard; Case H and I keep exercising it because they patch the emitter's `append_event_async` to raise.

## Design decisions
- Pass `mandatory=False` at both `append_event_async` calls and change nothing else: the `finally` block that clears `ctx.turn.current_turn_id`, the cancellation branch and the `on_turn_end` callback keep their order.

## Alternatives considered
- Catching `AuditUnavailableError` inside the emitter: rejected, the shared append path already counts and reports it, and a second handler would double count.

## Implementation
### Target file
`scripts/agent/audit_event_emitter.py`

### Procedure
1. In `emit_turn_start`, add `mandatory=False` to the `append_event_async(...)` call.
2. In `emit_turn_end`, add `mandatory=False` to the `append_event_async(...)` call inside the inner `try`.
3. Update both docstrings to say the record is best-effort (counted and reported on refusal, never raised).

### Method
- Verify the import shape first: `rg -n "^from|^import" scripts/agent/audit_event_emitter.py`; `append_event_async` is imported from `agent.tool_audit`, so no import edit is expected.
- Do not reorder statements; the turn id is assigned before the append in `emit_turn_start` and cleared in the `finally` of `emit_turn_end`.

### Details
- Keep the keyword form (`mandatory=False`) so the flag is visible at the call site, as `audit_tool_exec` does.

## Compatibility considerations
- No signature change. `tests/agent/services/test_session_transition.py` patches `agent.audit_event_emitter.append_event_async` to raise and still expects the typed error from `emit_turn_end`; it passes because the patch replaces the function the emitter calls.
- `tests/agent/test_orchestrator.py` Case H and I (`test_refused_turn_end_append_clears_turn_id` and its sibling) keep passing for the same reason.

## Security considerations
- None: lifecycle records carry no side effect; the mandatory `tool_exec` record still guards side-effecting calls (ADR-018 INV-04).

## Rollback considerations
- Revert the commit; no persisted state changes.

## Validation plan
- `uv run pytest tests/agent/test_lifecycle_audit_best_effort.py tests/agent/test_orchestrator.py tests/agent/services/test_session_transition.py -q` passes.
- `uv run ruff check scripts/agent/audit_event_emitter.py` and `uv run mypy scripts/agent/audit_event_emitter.py` are clean.

## Completion criteria
- A refused `turn_start` or `turn_end` append does not raise, increases `audit_failure_count()` by one and logs one counted warning; a turn without a side-effecting call completes with a refusing client.

## Out of Scope
- The orchestrator handler (kept), `tool_audit.py`, and the session-title writer.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Read the `on_error` consumers of `Orchestrator` and record the UNK-02 outcome (`REQ-001`) | Completed | 20261224-184621 | 20261224-184621 |  |
| 2 | Pass `mandatory=False` in `emit_turn_start` and `emit_turn_end` (`REQ-001`) | Completed | 20261224-184621 | 20261224-184621 |  |
| 3 | Update the two docstrings (`REQ-001`) | Completed | 20261224-184621 | 20261224-184621 |  |
| 4 | Run the validation sequence for `scripts/agent/audit_event_emitter.py` (`rules/toolchain.md`) | In Progress | 20261224-184621 | — | Blocked: full suite fails in tests/agent/test_tool_runner.py (3 cases pin the old round_exec refusal); the file is outside this procedure scope |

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
- **Requirement ID**: REQ-001
- **Source issue**: issues/20261224-170116_auditrec001_lifecycle-audit-best-effort.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-172235_auditrec001_lifecycle-audit-best-effort.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-175020
- **Related target files**: `scripts/agent/audit_event_emitter.py`
