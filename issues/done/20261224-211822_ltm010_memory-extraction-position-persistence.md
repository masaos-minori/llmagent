# Persist the memory extraction position so history is not re-extracted

## Priority
Medium

## Summary
A resumed or compressed session must not process the same messages into memory again.

## Background
Found in a review of the session and long-term memory implementation at HEAD `fb87250b3`.

- `Explicit in code`: the finalized marker is held in an in-process dictionary (`scripts/agent/session.py:95`, `scripts/agent/session.py:102`).
- `Strongly implied by code`: compression re-inserts rows with new ids above the marker.
- `Operationally observed` (throwaway script): feeding the same history again increments `recurrence`.

## Problem
Loading a session in a new process and exiting re-extracts its whole history, raising `recurrence`, which affects ranking and retention.

## Reason for Change
Recurrence is meant to count repeated statements, not reloads.

## Implementation Intent
Store the position with the session and keep it consistent when messages are rewritten.

## Target Files or Areas
- `scripts/agent/session.py`
- `scripts/agent/session_persister.py`
- `scripts/agent/session_message_repo.py`
- `scripts/db/schema_sql.py`

## Required Changes
- Persist the finalized position per session.
- Update it in the same transaction as a history rewrite.

## Constraints
Existing databases need a defined default for the new value.

## Acceptance Criteria
- Loading and exiting an unchanged session adds no events and does not change `recurrence`.
- The same holds after compression.

## Testing Expectations
A regression test that fails before the change and passes after it, against a temporary database; ruff, mypy, and the affected test packages pass.

## Documentation Impact
Update the session data-layer documentation.

## Out of Scope
Deduplication rules.

## Dependencies
- Behavior-preserving refactor (work item `r2session001`) touches the same area. It was uncommitted in another session's working tree when this issue was filed; re-verify this issue against current source after it lands. This issue does not depend on it.
- Related issue: issues/20261224-211815_ltm003_compression-preserves-original-messages.md (compression storage); design them together.

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Do not rely on message ids surviving a rewrite.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-211822
- **Related target files**: `scripts/agent/session.py`, `scripts/agent/session_persister.py`, `scripts/agent/session_message_repo.py`, `scripts/db/schema_sql.py`
