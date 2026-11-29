## Goal
- Suspend the periodic `_dlq_loop` before the first lifespan of `test_restart_with_pending_rows`, state the cause in its comment, and prove 100 of 100 runs pass under load (`REQ-001` to `REQ-003`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `tests/eventbus/test_eventbus_dlq_outbox.py` only.

## Assumptions
- Cause (reproduced in Step 2: 5 of 100 runs fail under 10 busy-loop neighbors at `assert report["generated"] == 1`): the first lifespan runs the real loop; its first cycle can write the artifact after `_promote` and be cancelled before the row is completed, so the second lifespan's explicit cycle takes the idempotence branch (`scripts/eventbus/dlq.py:508-513`) and reports `generated == 0`.
- Production code is unchanged: the idempotence branch is the designed crash-window behavior.
- Verified at the Plan's evidence revision (`tools/check_evidence_freshness.py check`: 3 unchanged, 0 changed); the Plan's line citations (`:352-399`, `:392`, `:397`) were re-read in Step 3a and hold.
- Overlap judgment (Step 2): `check_plan_target_overlaps.py` lists no overlap for this Plan.

## Design decisions
- Reuse the existing `_no_loop` stub of the test; only its placement changes, so every assertion stays as written.
- Remove the later duplicate `monkeypatch.setattr` so the suppression has one definition for both lifespans.

## Alternatives considered
Retry the test (`pytest-rerunfailures`) or add a sleep, rejected: the Issue forbids retries and a wait would keep the race.

## Implementation
### Target file
`tests/eventbus/test_eventbus_dlq_outbox.py`

### Procedure
Edit `test_restart_with_pending_rows` (`:352-399`): the `_no_loop` definition and the two `monkeypatch.setattr(eb_app, "_dlq_loop", _no_loop)` points.

### Method
Use Edit on the test body only; no assertion, fixture, or other test changes.

### Details
1. Keep the `async def _no_loop(app: Any) -> None:` definition (`:377`) and move `monkeypatch.setattr(eb_app, "_dlq_loop", _no_loop)` from `:392` to directly above `with TestClient(eb_app.app) as c1:` (`:380`).
2. Delete the later `monkeypatch.setattr(eb_app, "_dlq_loop", _no_loop)` line (`:392`).
3. Replace the `_no_loop` docstring and the comment at `:389-391` with text that says: the periodic loop is suspended for both lifespans because its first cycle can write the artifact between promotion and shutdown, which makes the explicit cycle take the idempotence branch (`generated == 0`) under load; the test drives the only cycle.

## Compatibility considerations
N/A: one test of the module; the module's `client` fixture already suppresses the loop the same way.

## Security considerations
N/A: test code only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/eventbus/test_eventbus_dlq_outbox.py::test_restart_with_pending_rows -q`, then 100 runs of it with `-p no:randomly` under 10 busy-loop neighbors (start them with `python3 -c "while True: pass"` in the background, run the loop, then stop only those processes by their pids, never with a pattern that matches the shell).
- `uv run pytest tests/eventbus/ -q`.
- `uv run ruff format`, `ruff check`, `mypy` on the file.

## Completion criteria
The loop suppression is above the first lifespan, no assertion changed, 100 of 100 runs pass under load, `tests/eventbus/` passes, and no `scripts/` file changed.

## Out of Scope
- `scripts/eventbus/dlq.py` and every other `scripts/` file; other tests of the module.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Move the `_dlq_loop` suppression above the first lifespan, remove the duplicate, update the comment | Completed | 20261129-121500 | 20261129-121500 | Changed tests/eventbus/test_eventbus_dlq_outbox.py (loop suppressed before the first lifespan, duplicate removed, cause in the comment); stale check clean |
| 2 | N/A: the test itself is the check | Completed | 20261129-121500 | 20261129-121500 | N/A: the test itself is the check |
| 3 | Run the test 100 times under load, `tests/eventbus/`, ruff, mypy | Completed | 20261129-121500 | 20261129-121500 | ruff, mypy pass; 100 of 100 runs pass under 10 busy-loop neighbors (before the change: 5 of 100 failed); tests/eventbus 556 passed; full suite 16513 passed |
| 4 | N/A: no documentation | Completed | 20261129-121500 | 20261129-121500 | N/A: no documentation |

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
- **Requirement ID**: `REQ-001` (suspend the loop before the first lifespan), `REQ-002` (state the cause), `REQ-003` (stable under load)
- **Source issue**: issues/20261127-120104_flowopt006_eventbus-outbox-flake.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261129-113904_flowopt006_eventbus-outbox-flake.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261129-114937
- **Related target files**: `tests/eventbus/test_eventbus_dlq_outbox.py`
