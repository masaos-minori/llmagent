# Detect and repair broken message pairing in stored sessions

## Priority
Medium

## Summary
A session with broken `tool_calls` JSON loads with orphan tool rows, and the consistency check does not notice.

## Background
Load-time repair covers only unanswered calls.

## Problem
- Confirmed (reproduced on a temporary database): `_parse_row` in `scripts/agent/session_message_repo.py` drops an unreadable `tool_calls`, and `restore_session` keeps the tool row without its call. That the model server rejects such a history is inferred.
- Confirmed (reproduced): `tool_calls` that is valid JSON of the wrong shape (an object, a string, or an entry without `id`) makes `/session load` raise `TypeError` or `KeyError` in `repair_orphan_tool_calls` (`scripts/agent/services/session_restore.py`).
- Confirmed (reproduced): `check_session_consistency` in `scripts/db/session_consistency.py` reports the damaged database as consistent. It checks counts, orphan messages, readability, and schema, but not message content.

## Reason for Change
Found by a review of session and long-term memory handling on 2026-12-26 (commit 8cc85d860). The behavior affects data integrity, security, or correctness of what the agent remembers and sends to the model.

## Implementation Intent
Drop unmatched tool rows at load with a reported count, and check pairing in the consistency check.

## Target Files or Areas
- `scripts/agent/services/session_restore.py`
- `scripts/agent/session_message_repo.py`
- `scripts/db/session_consistency.py`

## Required Changes
- Exclude tool rows without a matching call.
- Treat `tool_calls` of the wrong shape like unreadable JSON.
- Report the number excluded.
- Add JSON and pairing checks.

## Constraints
Stored rows are not rewritten at load (ADR-021).

## Acceptance Criteria
- A damaged session loads into a valid message sequence.
- The consistency check reports it.

## Testing Expectations
Unit tests.

## Documentation Impact
agent_04_01.

## Out of Scope
Repairing stored data.

## Dependencies
N/A: none

## Unresolved Questions
- N/A: none

## AI Implementation Instruction
Re-verify each claim in Problem against current source before changing anything. Keep the change within the responsibility named here, add a regression test for each fixed behavior, and stop and report when a design decision in Unresolved Questions is not settled.

## Verification Results
Verified on 2026-12-26 at commit 20d0bf433.
- The claims hold.
- Added: wrong-shape `tool_calls` crashes the load.
- Added: `covered_rows` in `scripts/agent/reduction_state.py` counts stored rows, so excluding a stored row needs an adjustment of the reduction state.
- Added: the consistency predicate also gates recovery verification (`scripts/db/recovery_verification.py`), so a new content finding in the predicate would reject a restore of a backup with one damaged message.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261226-152541
- **Related target files**: `scripts/agent/services/session_restore.py`, `scripts/agent/session_message_repo.py`, `scripts/db/session_consistency.py`
