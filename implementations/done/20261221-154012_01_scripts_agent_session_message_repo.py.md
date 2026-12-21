## Goal

Guard `capture_session_image`'s `sessions`-row floor read against a missing row with the pattern the sibling reads already use, so a malformed-DB state yields floor 0 instead of an untyped `TypeError` (REQ-001, REQ-002, REQ-004).

## Scope
**Release unit**: N/A: not part of a release unit

Frozen row 1 of `plans/20261221-105855_sessrev005_capture-image-missing-row.md`. One file is modified: this module, one guarded branch plus its docstring. The test row (row 2, `tests/agent/test_session_message_repo.py`) has its own procedure document (seq 02; the traceability check reports no companion row for this plan).

## Assumptions

- Re-verified 2026-12-21 at HEAD `a3f83d580` (full re-verification, freshness exit 2): unguarded read `scripts/agent/session_message_repo.py:323-326` inside `capture_session_image` (`:303-327`); sibling guards `undo_deleted_rows` `:397-401` and `fetch_messages` `:511` (`session_rows[0][0] if session_rows else 0`, form corrected in this cycle); only production caller `scripts/agent/turn_persistence.py:265`; existing `except sqlite3.Error` sites `:238,316,341` stay byte-identical; confirmed.
- Citation-checker notes, classified by manual read in this cycle: `scripts/agent/session_message_repo.py:323-326` reported `far` under symbol `undo_deleted_rows` (offset +58) — lines 323-326 are the unguarded read inside `capture_session_image` as claimed; `:511` reported `near` under symbol `Error` — line 511 is the `fetch_messages` guard as claimed.
- Overlap judgment (Plan Assumptions, restated in the sessrev004 cycle): sessrev004 adds fetch_messages_after to this file (read-side sibling near `scripts/agent/session_message_repo.py:492-545`) — disjoint from `capture_session_image` `:303-327`; either landing order is safe, line-number citations shift by at most the other's additive method or this two-line guard.
- UNK-01 (Needs confirmation, non-blocking, recommended proposal: floor 0 — the two sibling reads already chose this posture): recorded here; pending the owner. If the owner prefers the typed abort, only this branch and the test assertion change.
- Re-verified 2026-12-21 at HEAD `5affaa769` (freshness exit 1, changed files re-checked): `capture_session_image` `:303-327`, unguarded read `:323-326`, sibling guards `:397-401` and `:511`, caller `scripts/agent/turn_persistence.py:265`, propagation sites `:238,316,341` all confirmed unchanged — the sessrev004 landing added `fetch_messages_after`/`_parse_row` after line 524 only, no shift on this document's lines. Executed at the UNK-01 recommendation (floor 0).

## Design decisions

- Guard shape mirrors `undo_deleted_rows` exactly: bind `fetchone()` to a name, then `floor_row[0] if floor_row else 0` — the file converges on one posture for the third read of the same column (Plan Design).
- The guard handles only the `None` result of a successful query; a failed statement still raises `sqlite3.Error` and propagates unchanged (issue Constraint 2, AC-3). No new exception type (REQ-004).

## Alternatives considered

- Typed abort (`ConversationPersistenceError`) on a missing row: not taken — recorded as UNK-01 per the issue's AI instruction, which forbids new exception types without the recorded decision.

## Implementation
### Target file
`scripts/agent/session_message_repo.py`

### Procedure

In `capture_session_image` (`:303-327`): replace the unguarded `fetchone()[0]` (`:323-326`) with the sibling pattern — `floor_row = db.execute(...).fetchone()`, then `undo_floor = floor_row[0] if floor_row else 0` (REQ-001). Extend the method docstring with the missing-row posture (floor 0 when the `sessions` row is absent). No change to the rows query, the `session_id is None` early return, the `int()` conversion, or the `sqlite3.Error` propagation contract (REQ-002, REQ-004).

### Method

Two-line guard plus one docstring sentence; gains two lines (file size check: 23687 B with 9081 B headroom).

### Details

- With floor 0, `restore_session_image` later receives `(rows, 0)`; its `UPDATE sessions` matches zero rows on a missing row — a no-op leaving the out-of-band state as found (compensation flow's own domain, issue Out-of-Scope).

## Compatibility considerations

- Caller contract unchanged (REQ-002): `scripts/agent/turn_persistence.py:265` and its tests are not edited.
- The new test case lands through row 2's document (seq 02); existing capture/restore and undo-floor cases stay green (REQ-005).

## Security considerations

- N/A: no trust boundary or config change.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

| Check | Command | Expected |
|---|---|---|
| Module tests (new case via document 02 + existing class) | `uv run pytest tests/agent/test_session_message_repo.py` | New case passes with `(rows, 0)`; all existing cases unchanged (AC-1, AC-2, AC-3) |
| Gates | `uv run python tools/run_validation_gates.py` | ruff and mypy report no finding on the changed files (AC-4) |

## Completion criteria

- A missing `sessions` row yields floor 0 through the sibling guard, row-present behavior is byte-identical in contract, and no new exception type appears in the diff (REQ-001, REQ-002, REQ-004, AC-1, AC-2, AC-3, AC-4).

## Out of Scope

- Auditing whether out-of-band `sessions`-row deletion is a supported operational path; the compensation flow itself (`scripts/agent/turn_persistence.py`); `restore_session_image` behavior on a missing row.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 2 | Apply the sibling guard pattern to `capture_session_image`'s floor read and extend its docstring per Procedure (REQ-001, REQ-002, REQ-004) | Completed | 20261221-181500 | 20261221-181918 | Changed: scripts/agent/session_message_repo.py (guard plus docstring sentence); landed after document 02's case was confirmed red with TypeError |
| 3 | Run targeted pytest on `tests/agent/test_session_message_repo.py` and the validation gates (REQ-005, AC-2, AC-3, AC-4) | Completed | 20261221-181500 | 20261221-181918 | Gates Pass; targeted file 85 passed; batch-end full suite 20302 passed / 1 skipped, diff coverage 100% |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-004`
- **Source issue**: `issues/20261221-012935_sessrev005_capture-image-missing-row.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261221-105855_sessrev005_capture-image-missing-row.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-154012
- **Related target files**: `scripts/agent/session_message_repo.py`
