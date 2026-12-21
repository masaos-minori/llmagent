# Guard the sessions-row floor read in capture_session_image against a missing row

## Priority
Low

## Summary
`SessionMessageRepository.capture_session_image` reads the undo floor with an unguarded `fetchone()[0]` on the `sessions` table, while the sibling reads of the same column guard the same `fetchone()` result. If the `sessions` row is missing while `messages` rows survive, compensation raises an untyped `TypeError` that bypasses the persistence-error taxonomy and the compensation flow.

## Background
`scripts/agent/session_message_repo.py` `capture_session_image` runs `db.execute("SELECT undo_floor_message_id FROM sessions WHERE session_id = ?", ...).fetchone()[0]` with no `None` check. The same file's `undo_deleted_rows` guards the identical read (`floor_row[0] if floor_row else 0`). `capture_session_image` is called from the compensation paths of `scripts/agent/turn_persistence.py`, whose failure handling is `except sqlite3.Error` — a missing-row `TypeError` is not caught there, so it escapes as an untyped crash instead of `ConversationPersistenceError` with the masked REQ-005 error string.

## Problem
A malformed-database edge case (sessions row deleted out-of-band while message rows remain) converts a typed, compensated persistence failure into an untyped `TypeError` at the compensation site, defeating the boundary's error contract for exactly the state compensation exists to repair.

## Reason for Change
The sibling methods already encode the intended posture (missing row reads as floor 0); aligning the third read closes a typed-error hole for a known malformed-DB shape at minimal cost.

## Implementation Intent
Apply the same guard as the sibling reads in `capture_session_image`: treat a missing `sessions` row as floor 0 (or return an explicit typed persistence error if the owner decides a missing row must abort compensation — record the decision either way).

## Target Files or Areas
- `scripts/agent/session_message_repo.py` (`capture_session_image`)
- `tests/agent/test_session_message_repo.py`

## Required Changes
- `fetchone()` guard matching the sibling pattern.
- A test capturing the image for a session with message rows but no sessions row.

## Constraints
- Behavior when the sessions row exists unchanged.
- The guard must not hide genuine SQL errors (only the missing-row `None`).

## Acceptance Criteria
- `capture_session_image` with no `sessions` row returns (rows, 0) (or the documented typed error) instead of raising `TypeError`.
- A test asserts the guarded outcome.

## Testing Expectations
Targeted pytest on `tests/agent/test_session_message_repo.py`. No full-suite run.

## Documentation Impact
None expected.

## Out of Scope
Auditing whether out-of-band deletion of a `sessions` row is a supported operational path (`scripts/db/` tooling); the compensation flow itself.

## Dependencies
- `scripts/agent/turn_persistence.py` compensation error taxonomy — the contract the guarded read must keep reachable.

## Unresolved Questions
- Whether a missing `sessions` row should degrade compensation to floor 0 or abort it with `ConversationPersistenceError` (`Needs confirmation`; the sibling-read precedent points to floor 0).

## AI Implementation Instruction
Mirror the existing guarded pattern from `undo_deleted_rows` in this file; do not add new exception types without the recorded decision above.

## Traceability
- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261221-012935
- **Related target files**: `scripts/agent/session_message_repo.py`, `tests/agent/test_session_message_repo.py`
