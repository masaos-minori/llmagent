## Goal
- Make a shutdown-time memory finalization that stopped at the deadline visible and retryable (REQ-004): `persist_session_memories` passes a deadline callable built from its `deadline`, records the finalized mark only when the call completed, and warns on a partial run with the same posture as the existing deadline skip.

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `persist_session_memories` in `scripts/agent/session_persister.py` and the companion test file.
- Plan: `plans/20261221-094458_memrev004_dedup-full-scan-shutdown.md`, row 3 (companion: row 5).

## Assumptions
- Order: implement after the facade document (`implementations/20261221-101805_02_scripts_agent_memory_services.py.md`), whose `on_session_stop` returns the completion result.
- A partial finalization is not recorded as finalized, because the method already documents that the finalized record is written only after success, and `_already_finalized` skips a finalized history; a later stop can then complete it.
- Non-blocking caveat (Needs confirmation): the Plan checked that no `on_session_stop` test double returns a falsy value that a test relies on to see the mark recorded (default `AsyncMock()` results are truthy mocks). Before implementing, re-run `rg -n "on_session_stop" tests` and confirm no double is configured with `return_value=None` or `False` where the mark is asserted; if one is found, adjust that test in this cycle instead of changing the gating rule.
- `_deadline_spent(None)` is `False`, so a callable built from `deadline=None` never stops the run.

## Design decisions
- Build the callable as `lambda: _deadline_spent(deadline)` inside the method and reuse the existing module function; add no third copy of the helper.
- Gate the mark on a truthy completion result: `if completed:` record it, `else:` warn and skip.

## Alternatives considered
N/A: the design is fixed by the Plan (no worker thread, no new helper).

## Implementation
### Target file
`scripts/agent/session_persister.py`

### Procedure
1. In the `try` block, call `completed = await services.memory.on_session_stop(session_id=snap.session_id, history=self._history_messages(snap), turn_id=snap.turn_id, deadline_spent=lambda: _deadline_spent(deadline))`.
2. Record `self._ctx.session.record_memory_finalized(snap.session_id, len(snap.history))` only when `completed` is truthy.
3. When it is not truthy, log a warning and call `self._view.write_warning(f"{OutputTag.NON_FATAL} Session memories were only partially persisted: the shutdown deadline was spent")`, mirroring the existing skip message.
4. Update the docstring: a run that stopped at the deadline is reported and not recorded as finalized.

### Method
- Keep the exception handling (`RuntimeError`, `sqlite3.Error`, `OSError`) and the pre-call deadline skip unchanged.

### Details
- Do not change `_already_finalized`, `_snapshot_is_live`, or the capacity refusal.

### Companion test files
- `tests/agent/test_session_persister.py`
  - Procedure: In the memories tests, add a case where the `on_session_stop` double returns `False` and assert `record_memory_finalized` is not called and a warning is written; add a case where it returns `True` and assert the mark is recorded; add a case asserting `on_session_stop` receives a callable `deadline_spent` keyword that returns `True` once the deadline has passed and `False` before it.
  - Validation: `uv run pytest tests/agent/test_session_persister.py -q`

## Compatibility considerations
- The facade's new parameter is optional and the result is new; callers outside this module are unchanged. Only a falsy result changes behavior (the mark is not recorded and a warning is written).

## Security considerations
N/A: no new input handling.

## Rollback considerations
N/A: revert the commit; an unrecorded mark only causes a later retry.

## Validation plan
- `uv run pytest tests/agent/test_session_persister.py tests/agent/test_repl.py tests/agent/test_repl_error_handling.py -q` (the other callers' doubles)
- `uv run ruff check scripts/agent/session_persister.py tests/agent/test_session_persister.py` and `uv run mypy scripts/agent/session_persister.py`

## Completion criteria
- A partial finalization records no finalized mark and shows a warning; a complete one records it.
- The callable passed to the facade reflects the persister's `deadline`.

## Out of Scope
- The shutdown deadline design, the ingestion logic, and the WAL checkpoint manager helper.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Pass the callable, gate the finalized mark on completion, and warn on a partial run | Completed | 20261221-154307 | 20261221-154328 | Re-check `on_session_stop` doubles first (see Assumptions) Files: scripts/agent/session_persister.py, tests/agent/test_session_persister.py |
| 2 | Add the partial, complete, and callable cases to `test_session_persister.py` | Completed | 20261221-154328 | 20261221-154328 | targeted: test_session_persister.py 44 passed |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261221-155338 | 20261221-155338 |  |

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
- **Requirement ID**: `REQ-004` (pass the callable, gate the mark on completion, report a partial run)
- **Source issue**: issues/20261221-022835_memrev004_dedup-full-scan-shutdown.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-094458_memrev004_dedup-full-scan-shutdown.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-101805
- **Related target files**: `scripts/agent/session_persister.py`, `tests/agent/test_session_persister.py`
