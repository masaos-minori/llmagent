## Goal
- Guard the `sessions`-row floor read in `SessionMessageRepository.capture_session_image` against a missing row with the same pattern the sibling reads already use, so a malformed-DB state (message rows without a sessions row) yields floor 0 instead of an untyped `TypeError` at the compensation site.

## Priority
Low

## Scope
- **In-Scope**: adding the `fetchone()`-None guard to `capture_session_image`'s floor read; a `TestCaptureAndRestoreImage` case for a session with message rows but no sessions row.
- **Out-of-Scope**: auditing whether out-of-band deletion of a `sessions` row is a supported operational path (`scripts/db/` tooling); the compensation flow itself (`scripts/agent/turn_persistence.py`); the behavior of `restore_session_image` when the sessions row is missing (unchanged by this Plan).
- **Dependencies**: `scripts/agent/turn_persistence.py` compensation error taxonomy — the contract the guarded read must keep reachable; no code change there.
- **Depends on**: N/A: none

## Background
`scripts/agent/session_message_repo.py` `capture_session_image` (lines 303-327) reads the undo floor as `db.execute("SELECT undo_floor_message_id FROM sessions WHERE session_id = ?", ...).fetchone()[0]` (lines 323-326) with no `None` check — verified at HEAD. Two sibling reads of the identical column in the same file guard the same `fetchone()` result: `fetch_messages` (`session_rows[0][0] if session_rows else 0`, `scripts/agent/session_message_repo.py:511`) and `undo_deleted_rows` (`floor_row[0] if floor_row else 0`, lines 397-401). The only production caller is `scripts/agent/turn_persistence.py:265` (`_rewrite_with_pre_image_capture`, run via `asyncio.to_thread` inside `except sqlite3.Error` at `:238`): a `TypeError` from the unguarded read is not a `sqlite3.Error`, so it escapes the boundary without becoming `ConversationPersistenceError` (the REQ-005 masked taxonomy the compensation flow is built around). The existing `TestCaptureAndRestoreImage` class (`tests/agent/test_session_message_repo.py:776`) covers capture with a sessions row present; no case removes the sessions row. The `grouped_repo` fixture (lines 697-718) uses a raw `sqlite3.connect(":memory:")` connection (foreign-keys pragma off, so deleting the parent row does not cascade-delete the message rows), which can construct the malformed state directly.

## Problem
A malformed-database edge case (sessions row deleted out-of-band while message rows remain) turns a typed, compensated persistence failure into an untyped `TypeError` at the compensation site, defeating the boundary's error contract for exactly the state compensation exists to repair.

## Reason for Change
The sibling methods already encode the intended posture (a missing row reads as floor 0); aligning the third read closes a typed-error hole for a known malformed-DB shape at minimal cost.

## Implementation Intent
Apply the same guard as the sibling reads in `capture_session_image`: treat a missing `sessions` row as floor 0. No new exception type is added (per the issue's AI instruction; the alternative typed-abort posture is recorded as UNK-01).

## Requirements
- `REQ-001`: `capture_session_image`'s floor read stores the `fetchone()` result and applies `floor_row[0] if floor_row else 0`, mirroring `undo_deleted_rows` (lines 397-401); the guard covers only the missing-row `None` case — genuine `sqlite3.Error` from the statement still propagates unchanged (issue Constraint 2).
- `REQ-002`: Behavior when the `sessions` row exists is unchanged: same `SessionImage` tuple shape, same `int()` conversion, same rows query and ordering, same `session_id is None` early return.
- `REQ-003`: A new `TestCaptureAndRestoreImage` case deletes the sessions row while message rows remain (raw-fixture DELETE, foreign keys off) and asserts `capture_session_image` returns `(rows, 0)` with the same row content as with the row present, and raises no `TypeError`.
- `REQ-004`: No new exception type or error taxonomy change in `capture_session_image` or its callers (issue AI instruction); the UNK-01 owner decision is recorded rather than pre-empted.
- `REQ-005`: Existing `tests/agent/test_session_message_repo.py` capture/restore and undo-floor cases stay green.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/session_message_repo.py` | Modify | In `capture_session_image`, replace the unguarded `fetchone()[0]` with the sibling guard pattern (`floor_row = ...fetchone()` then `floor_row[0] if floor_row else 0`); extend the docstring to state the missing-row posture (floor 0). No change to the rows query, the early return, or the `sqlite3.Error` propagation contract. | REQ-001, REQ-002, REQ-004 | `scripts/agent/session_message_repo.py:323-326` (unguarded read); `:397-401` (`undo_deleted_rows` guard pattern to mirror). | `tests/agent/test_session_message_repo.py` new case | Verified |
| `tests/agent/test_session_message_repo.py` | Modify | Add a `TestCaptureAndRestoreImage` case using the `grouped_repo` fixture: save message rows, `DELETE FROM sessions WHERE session_id = 1` on the raw conn (foreign keys off, no cascade), assert `capture_session_image(1)` returns the captured rows with floor `0` and no exception. | REQ-003, REQ-005 | `tests/agent/test_session_message_repo.py:776-780` (`TestCaptureAndRestoreImage`), `:697-718` (`grouped_repo` raw-conn fixture), `:798` (`test_capture_returns_persisted_undo_floor` — the sessions-row-present lock; line numbers corrected in this cycle). | new case in this file | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/turn_persistence.py` | Lines 236-238 (`asyncio.to_thread` rewrite under `except sqlite3.Error`) and 250-268 — the compensation contract the guarded read must keep reachable; unchanged by this Plan. | REQ-001 |
| `scripts/db/helper.py` | Lines 44-58: `foreign_keys=ON` applies to write-mode helper connections but not to the `grouped_repo` test's raw connection — why the malformed state is constructible in the test. | REQ-003 |

## Acceptance Criteria
- `AC-1` (REQ-001, REQ-004): `capture_session_image` with message rows but no `sessions` row returns `(rows, 0)` instead of raising `TypeError` (new test).
- `AC-2` (REQ-002): The sessions-row-present behavior is unchanged (existing `test_capture_returns_persisted_undo_floor` and the class's other cases pass unmodified).
- `AC-3` (REQ-001): A statement failure still propagates as `sqlite3.Error` (the guard reads `None`, not a caught error; existing fail-injection cases for this file stay green).
- `AC-4` (all): `uv run ruff check` and the CI mypy form report no finding on the changed files.

## Tests
- New `TestCaptureAndRestoreImage` case (missing sessions row -> `(rows, 0)`, REQ-003, AC-1).
- Regression: the existing `TestCaptureAndRestoreImage`, `TestTurnStartMarker`, and `undo_deleted_rows` cases pass unmodified (REQ-005, AC-2).
- Targeted pytest on `tests/agent/test_session_message_repo.py`; no full-suite run, per the issue's Testing Expectations.

## Documentation Impact
N/A: no `docs/*.md` change required (per the issue's Documentation Impact: none expected; the method docstring update is inside a target file).

## Assumptions
- The malformed shape (message rows without a parent sessions row) is only reachable out-of-band; the FK pragma stays ON in production (`scripts/db/helper.py:56`; line corrected in this cycle), and whether that deletion path is supported is explicitly out of scope per the issue.
- `restore_session_image` semantics for a missing sessions row are untouched by this Plan; the guard only prevents `capture_session_image` itself from crashing.
- The `grouped_repo` fixture's raw connection keeps foreign-keys off (Python default), so a parent-row DELETE there does not cascade (fixture verified at HEAD, `tests/agent/test_session_message_repo.py:697-718`).
- Overlap judgments (Step 8b, post-freeze report):
  - `scripts/agent/session_message_repo.py` — also targeted by the sessrev004 Plan (adds `fetch_messages_after`, a messages-only query). Judged compatible: this Plan modifies only `capture_session_image`'s floor read; different methods, no shared statement, no design contradiction. Implementing either order is safe; line-number citations in either Plan shift by at most the other's additive method or two-line guard.
  - `tests/agent/test_session_message_repo.py` — the sessrev004 Plan adds a `fetch_messages_after` test class. Judged compatible: this Plan adds a case inside `TestCaptureAndRestoreImage`; disjoint test bodies, no shared fixture change beyond both using the existing `grouped_repo`.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether a missing `sessions` row should degrade compensation to floor 0 or abort it with a typed `ConversationPersistenceError` (issue Unresolved Questions; `Needs confirmation`). Recommended proposal: floor 0 — the two sibling reads in the same file already chose this posture, and the issue's AI instruction forbids adding new exception types without the recorded decision. | Owner decision. | Implement the recommended floor-0 posture; if the owner prefers the typed abort, that decision changes only this one branch and the new test's assertion. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/session_message_repo.py` | Modify | Low: one guarded branch in one method plus its docstring; caller contract unchanged | 3 | High (90% single author) | not applicable (rsynced) |
| `tests/agent/test_session_message_repo.py` | Modify | Low: test only | 5 | High (100% single author) | not applicable (rsynced) |

## Design
- Guard shape: mirror `undo_deleted_rows` exactly — bind `fetchone()` to a name, then `floor_row[0] if floor_row else 0`. This is the third read of the same column in the same file (`fetch_messages` uses `session_rows[0][0] if session_rows else 0` at `scripts/agent/session_message_repo.py:511`), so the file converges on one posture. The guard reads the `None` result of a successful query; a failed statement still raises `sqlite3.Error` and propagates (issue Constraint 2).
- Posture decision (per the AI instruction, recorded not bypassed): floor 0 (recommended, UNK-01). With floor 0, `restore_session_image` later receives `(rows, 0)`; its `UPDATE sessions SET undo_floor_message_id = ? WHERE session_id = ?` matches zero rows on a missing sessions row — a no-op that leaves the out-of-band state as found, which is the compensation flow's own domain (issue Out-of-Scope).
- Consumer scan (`scan_change_consumers.py --seed capture_session_image`): the only production caller is `scripts/agent/turn_persistence.py:265` (return contract unchanged by REQ-002); the remaining candidates are the repo's own test module. `turn_persistence.py` and its tests are not edited; the existing `except sqlite3.Error` sites (`:238,316,341`) stay byte-identical.
- Predictable fallout check: no new module, inventory/tool change, or covered instruction file text; `session_message_repo.py` is 23687 B with 9081 B headroom and gains two lines. `deploy.sh` impact: none (existing files rsync as before).
- Size class: Path A (2 target rows, direct verification of the target files and their tests).

## Implementation steps
1. **Phase 1: Preparation / Refactoring (if needed)**
   - [ ] Step 1: Add the missing-sessions-row case to `TestCaptureAndRestoreImage` (`grouped_repo`, save rows, delete the sessions row, assert `(rows, 0)`); confirm it fails against the current code with `TypeError` (red) (REQ-003, AC-1; `tests/agent/test_session_message_repo.py`)
2. **Phase 2: Core Logic Implementation**
   - [ ] Step 2: Apply the sibling guard pattern to `capture_session_image`'s floor read and extend its docstring with the missing-row posture; no change to the rows query, early return, or error propagation (REQ-001, REQ-002, REQ-004; `scripts/agent/session_message_repo.py`)
3. **Phase 3: Deployment & Verification**
   - [ ] Step 3: Run targeted pytest on `tests/agent/test_session_message_repo.py`, then `uv run python tools/run_validation_gates.py` for ruff/mypy on the changed files; no deploy.sh change (REQ-005, AC-2, AC-3, AC-4; both target files)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/session_message_repo.py` | Unit (new missing-row case + existing capture/restore class) | `uv run pytest tests/agent/test_session_message_repo.py` | New case passes with `(rows, 0)`; all existing cases unchanged. |
| All changed files | Static gates | `uv run python tools/run_validation_gates.py` | ruff and mypy report no finding; pytest passes. |

## Risks
- **Risk**: Floor 0 on a malformed DB lets compensation proceed instead of aborting, masking the out-of-band deletion. → **Mitigation**: the sibling reads already chose this posture; the malformed state itself is out of scope per the issue; UNK-01 records the owner's alternative (typed abort) before any taxonomy change.
- **Risk**: The guard could swallow a genuine SQL error. → **Mitigation**: only `None` (successful query, no row) is handled; the statement stays inside the same `SQLiteHelper.open()` context whose `sqlite3.Error` propagation the existing fail-injection tests lock (AC-3).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the missing-sessions-row case to `TestCaptureAndRestoreImage` and confirm it fails red with `TypeError` (document 02) (REQ-003, AC-1) | Completed | — | 20261221-181918 | Document 02 executed; case confirmed red with TypeError against the unguarded read, green after Step 2. |
| 2 | Apply the sibling guard pattern to `capture_session_image`'s floor read plus the docstring posture (document 01) (REQ-001, REQ-002, REQ-004) | Completed | — | 20261221-181918 | Document 01 executed at the UNK-01 recommendation (floor 0 via the sibling guard pattern); executed with the red test landing first. |
| 3 | Run targeted pytest on `tests/agent/test_session_message_repo.py` and the validation gates on both files (documents 01, 02) (REQ-005, AC-2, AC-3, AC-4) | Completed | — | 20261221-181918 | Targeted pytest 85 passed; gates Pass; batch-end full suite 20302 passed / 1 skipped, diff coverage 100%. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261221-154012_01_scripts_agent_session_message_repo.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261221-154012_02_tests_agent_test_session_message_repo.py.md | 1,3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261221-012935_sessrev005_capture-image-missing-row.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261221-105855
- **Evidence revision**: a3f83d5809f3e769857d172fa4dab53b89fec9c9
- **Related target files**: `scripts/agent/session_message_repo.py`, `tests/agent/test_session_message_repo.py` — the full list of `File Path` values from `Implementation Target Files` above, once `Frozen`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes 1; Implementation Intent | `scripts/agent/session_message_repo.py` | 2 | AC-1, AC-3 | new missing-row case; existing fail-injection cases | Confirmed by repository evidence |
| REQ-002 | Constraints 1 | `scripts/agent/session_message_repo.py` | 2 | AC-2 | existing `test_capture_returns_persisted_undo_floor` | Confirmed by repository evidence |
| REQ-003 | Required Changes 2; Acceptance Criteria 2 | `tests/agent/test_session_message_repo.py` | 1 | AC-1 | new case in this file | Confirmed by repository evidence |
| REQ-004 | AI Implementation Instruction; Constraints 2 | `scripts/agent/session_message_repo.py` | 2 | AC-1 | UNK-01 recorded; no new exception type in diff | Explicit in issue |
| REQ-005 | Acceptance Criteria 2; Testing Expectations | `tests/agent/test_session_message_repo.py` | 3 | AC-2, AC-4 | targeted pytest run | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261221-154012 -->
