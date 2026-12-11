## Goal
Pin the checkpoint-on-last-close behavior in `tests/eventbus/test_eventbus_shutdown.py` (`REQ-003`): after the lifespan shutdown sequence completes on a written database, no unconsumed WAL remains (the `-wal` sidecar is absent or zero-length), and the database still passes `PRAGMA integrity_check` — without changing runtime code.

## Scope
**Release unit**: N/A: not part of a release unit (the Plan declares every phase validates alone)

Plan Phase 3, independent of the seq 01 `rotate` change (it tests the shutdown path, not the archive path). It validates existing behavior, so it may land before or after seq 01.

## Assumptions
- Evidence verified at the Plan's `Evidence revision` `e0993f03d6b0dd8488dc510afa5ba502f96147c3`; `tools/check_evidence_freshness.py check` reported this document's cited files unchanged (both `changed` findings adjudicated in the seq 01 document).
- The file already drives `lifespan()` directly (the module docstring explains the bypass of `TestClient`; `test_shutdown_waits_for_inflight_sweep_before_closing_db` at `tests/eventbus/test_eventbus_shutdown.py:52-103` shows the `async with eb_app.lifespan(eb_app.app)` pattern and releasing a held sweep shortly after shutdown code begins).
- The lifespan close path closes the shared connection last (`scripts/eventbus/app.py:137-142`, read-only), and SQLite checkpoints and removes the `-wal` sidecar when the last connection closes (Plan Assumptions); no approved rule mandates an explicit shutdown checkpoint (Plan Pending decisions, UNK-02), so this test pins the existing behavior rather than adding a call.
- WAL mode is enforced on every open (`scripts/eventbus/schema.py:22`), so a written database necessarily has a WAL sidecar during the run.

## Design decisions
- Assert after a clean lifespan close within one fixture instance only (Plan Risks mitigation): the sidecar state then belongs solely to that instance, so a stale sidecar from another run can never leak into the assertion.
- Accept "absent or zero-length" rather than "absent": SQLite's observable end state varies between removal and a zero-length sidecar depending on version and close order; both mean no unconsumed frames (REQ-003 wording).

## Alternatives considered
- Add an explicit `PRAGMA wal_checkpoint` to the lifespan shutdown path: rejected — no approved rule mandates it (Plan Pending decisions); UNK-02 records an explicit call as a possible future amendment, not this Plan's change.
- Observe checkpointing through logs or pragma telemetry instead of the filesystem: rejected — the operator-visible contract is the sidecar's state after shutdown.

## Implementation
### Target file
`tests/eventbus/test_eventbus_shutdown.py`

### Procedure
1. Add one async test following the `:52-103` pattern: with the file's existing tmp-config/db fixture (a written database), enter `async with eb_app.lifespan(eb_app.app)`, publish or write at least one Event through the existing pattern used by the file's lifecycle tests so the database and its `-wal` sidecar are populated, then exit the context so the shutdown sequence completes.
2. After the context exits, assert `Path(str(db_path) + "-wal")` is missing or has `stat().st_size == 0`, and assert `PRAGMA integrity_check` on a fresh re-opened connection reports `ok` (close that connection in a `finally`).

### Method
One additive async test; reuse the file's existing fixtures for config/db isolation (the same env-isolation style as the neighboring tests); no new runtime code and no new fixture factory unless the file's existing fixtures do not already expose the resolved `db_path` — then resolve it from the tmp config the test itself writes.

### Details
- The test must write through the running app (publish path), not through a side connection: the assertion is about the app's own connection lifecycle closing last.
- Do not assert anything about `-shm`; its presence or absence is not part of the contract.
- The integrity re-open must happen after shutdown completes (shutdown-flag refusal semantics in this module prove post-shutdown `run_with_db_lock` raises; a raw `sqlite3.connect` re-open is outside that gate and is the point of the assertion).

## Compatibility considerations
- Existing shutdown tests (`:52-233`) are unchanged; this test adds one scenario to the module's contract list.
- Test-only change: no exported symbols; manifests and generated reference unaffected.
- `scripts/eventbus/app.py` and `scripts/eventbus/schema.py` stay byte-identical (read-only Reference Files, REQ-003 "without changing runtime code").

## Security considerations
- Pins durability: a clean shutdown leaves no unconsumed WAL frames, meaning a restarted service never replays unaccounted state from a stale sidecar; integrity after re-open is asserted directly.

## Rollback considerations
- Revert the commit removes the test only; nothing else in the Plan depends on it.

## Validation plan
| Command | Expected outcome |
|---|---|
| `uv run pytest tests/eventbus/test_eventbus_shutdown.py -q` | New sidecar test passes; existing shutdown tests unchanged |
| `uv run pytest tests/eventbus -q` | Green |
| `uv run ruff format --check tests/eventbus/test_eventbus_shutdown.py` and `uv run ruff check` (same file) | Exit 0 |
| `uv run python tools/run_validation_gates.py` (after `git add -N` for new files) | Applicable gates Pass |

## Completion criteria
- `AC-3`: after a clean lifespan shutdown of a written database, the `-wal` sidecar is absent or zero-length and `PRAGMA integrity_check` reports `ok` on re-open.

## Out of Scope
- Any shutdown-path runtime change, including an explicit checkpoint call (Plan Pending decisions / UNK-02).
- The archive checkpoint tests (seq 01, seq 02 documents) and the replay offset test (seq 04 document).
- `scripts/eventbus/app.py`, `scripts/eventbus/schema.py` (read-only).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the shutdown sidecar test (Procedure 1-2) | Completed | 20261211-114415 | 20261211-114415 | test_shutdown_leaves_no_unconsumed_wal added; write goes through the app's own shared connection via run_with_db_lock (file's direct-lifespan pattern, no TestClient), with PRAGMA wal_autocheckpoint=0 on that connection so a mid-run sidecar > 0 is asserted before shutdown |
| 2 | Run the Validation plan batteries | Completed | 20261211-114415 | 20261211-114415 | target test 3 consecutive standalone runs passed; test_eventbus_shutdown.py 11 passed (10 existing unchanged); tests/eventbus -n logical 738 passed; ruff format/check + mypy exit 0; run_validation_gates Pass; app.py/schema.py byte-identical |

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
- **Requirement ID**: `REQ-003` (shutdown leaves the WAL checkpointed)
- **Source issue**: `issues/20261209-110031_evbc004_retention-archive-wal-health.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-081924_evbc004_retention-archive-wal-health.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-093324
- **Related target files**: `tests/eventbus/test_eventbus_shutdown.py`
