## Goal

Add the missing-`sessions`-row case to `TestCaptureAndRestoreImage`: message rows with the parent row deleted yields `(rows, 0)` with no `TypeError` (REQ-003, REQ-005, AC-1).

## Scope
**Release unit**: N/A: not part of a release unit

Frozen row 2 of `plans/20261221-105855_sessrev005_capture-image-missing-row.md`. One file is modified: this test file, one new case. Not a companion — the traceability check reports no companion row for this plan, so the row gets its own document; the row 1 document (`scripts/agent/session_message_repo.py`, seq 01) owns the guard this case locks.

## Assumptions

- Re-verified 2026-12-21 at HEAD `a3f83d580` (full re-verification, freshness exit 2): `TestCaptureAndRestoreImage` at `tests/agent/test_session_message_repo.py:776` (line corrected in this cycle), `grouped_repo` raw-conn fixture at `:697-718` (raw `sqlite3.connect(":memory:")`, foreign-keys pragma off, so a parent-row DELETE does not cascade), `test_capture_returns_persisted_undo_floor` at `:798` (the sessions-row-present lock); confirmed.
- Production FK posture (`scripts/db/helper.py:56`, line corrected in this cycle) is irrelevant to the fixture: the malformed state is constructible only through the fixture's raw connection (Plan Assumptions).
- Re-verified 2026-12-21 at HEAD `5affaa769` (freshness exit 1, changed files re-checked): `TestCaptureAndRestoreImage` `:776`, `grouped_repo` fixture `:697-718`, `test_capture_returns_persisted_undo_floor` `:798`, `helper.py:56` all confirmed at HEAD — the sessrev004 landing appended `TestFetchMessagesAfter` at the file end, no shift on lines before it. The new case landed after the row-present lock (`:815`), inside the existing class as specified.

## Design decisions

- Construct the malformed state directly on the fixture's raw connection (`DELETE FROM sessions WHERE session_id = 1` after inserting message rows), per the Plan row — no fixture change, no FK-on variant (issue Testing Expectations).
- Assert both directions of REQ-003: same row content as the row-present lock, floor `0`, and no exception (AC-1).

## Alternatives considered

- N/A: test-only row.

## Implementation
### Target file
`tests/agent/test_session_message_repo.py`

### Procedure

New `TestCaptureAndRestoreImage` case using `grouped_repo`: insert message rows for session 1, `DELETE FROM sessions WHERE session_id = 1` on the raw conn, assert `capture_session_image(1)` returns the captured rows with floor `0` and no exception (REQ-003, AC-1).

### Method

Confirm the case fails red with `TypeError` against the current code (plan Step 1), then goes green when the row 1 guard lands (plan Step 2).

### Details

- The case is added inside the existing class; existing capture/restore and undo-floor cases stay green unchanged (REQ-005, AC-2).

## Compatibility considerations

- sessrev004 adds a fetch_messages_after test class to this file (document `20261221-152409_06`): disjoint test bodies, shared `grouped_repo` fixture unchanged — either landing order is safe (Plan Assumptions overlap judgment).

## Security considerations

- N/A: test-only row.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

| Check | Command | Expected |
|---|---|---|
| New case (red before the guard, green after) | `uv run pytest tests/agent/test_session_message_repo.py` | `(rows, 0)`, no `TypeError`; existing class cases unchanged (AC-1, AC-2, AC-3) |
| Gates | `uv run python tools/run_validation_gates.py` | No finding (AC-4) |

## Completion criteria

- The new case passes against the guarded read with identical asserted row content, and the existing locks stay green (REQ-003, REQ-005, AC-1, AC-2).

## Out of Scope

- The guard itself (row 1, document 01); `TestTurnStartMarker` and `undo_deleted_rows` regression locks (run, not edited); full-suite run (issue Testing Expectations: targeted pytest only).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the missing-sessions-row case per Procedure and confirm it fails red with `TypeError` (REQ-003, AC-1) | Completed | 20261221-181500 | 20261221-181918 | Changed: tests/agent/test_session_message_repo.py (new case after the row-present lock); red-first verified against the unguarded read (TypeError), green after the row 1 guard landed |
| 3 | Run targeted pytest and the validation gates (REQ-005, AC-2, AC-3, AC-4) | Completed | 20261221-181500 | 20261221-181918 | Gates Pass; 85 passed; batch-end full suite 20302 passed / 1 skipped, diff coverage 100% |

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
- **Requirement ID**: `REQ-003`, `REQ-005`
- **Source issue**: `issues/20261221-012935_sessrev005_capture-image-missing-row.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261221-105855_sessrev005_capture-image-missing-row.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-154012
- **Related target files**: `tests/agent/test_session_message_repo.py`
