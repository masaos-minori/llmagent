# Detect and repair broken message pairing in stored sessions

## Priority
Medium

## Summary
A session with broken `tool_calls` JSON loads with orphan tool rows, and the consistency check does not notice.

## Background
Load-time repair covers only unanswered calls.

## Problem
- Reproduced: `_parse_row` in `scripts/agent/session_message_repo.py` drops an unreadable `tool_calls`, and the restored history keeps the tool row without its call. That the model server rejects it is inferred.
- Confirmed by reading code: `scripts/db/session_consistency.py` checks counts, orphan messages, readability, and schema, but not message content.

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

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261226-152541
- **Related target files**: `scripts/agent/services/session_restore.py`, `scripts/agent/session_message_repo.py`, `scripts/db/session_consistency.py`
