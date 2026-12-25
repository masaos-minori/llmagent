# Purge sessions by last activity and do not let empty sessions consume the retention limit

## Priority
High

## Summary
Retention must not delete a recently used session while keeping empty ones.

## Background
Found in a review of the session and long-term memory implementation at HEAD `fb87250b3`.

- `Explicit in code`: age-based deletion compares `created_at` only (`scripts/db/maintenance.py:415`), and the count limit orders by `created_at` (`scripts/db/maintenance.py:444`).
- `Explicit in code`: every REPL start creates a session before any message (`scripts/agent/repl_input_loop.py:110`).

## Problem
An old session that is still being loaded and used expires, and each launch adds an empty session that occupies one of the `sqlite_retention_max_sessions` slots.

## Reason for Change
This deletes conversation history the user still relies on.

## Implementation Intent
Define session age by last message time and either create sessions lazily or remove empty sessions first.

## Target Files or Areas
- `scripts/db/maintenance.py`
- `scripts/agent/repl_input_loop.py`
- `scripts/agent/session.py`

## Required Changes
- Base both rules on last activity.
- Stop empty sessions from consuming the limit.

## Constraints
The currently active session must stay exempt.

## Acceptance Criteria
- A session created long ago with a recent message survives age-based purge.
- Empty sessions are not counted before non-empty ones are deleted.

## Testing Expectations
A regression test that fails before the change and passes after it, against a temporary database; ruff, mypy, and the affected test packages pass.

## Documentation Impact
Update the retention description, since its stated rule changes.

## Out of Scope
Retention default values and memory retention.

## Dependencies
- `issues/20261224-111439_agentdb001_maintenance-service-never-run.md` adds tests around maintenance; no ordering required.

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Confirm the documented retention rule first; if it states creation time on purpose, stop and report.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-211811
- **Related target files**: `scripts/db/maintenance.py`, `scripts/agent/repl_input_loop.py`, `scripts/agent/session.py`
