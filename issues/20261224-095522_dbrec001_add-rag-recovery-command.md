# Add an operator path for rag.sqlite recovery

## Priority
Medium

## Summary
rag.sqlite recovery exists only as a Python function; no command or CLI reaches it.

## Background
- `db_07_api_and_operations-recovery-and-reference.md` documents the Python call as the only procedure.

## Problem
An operator cannot recover a corrupt rag.sqlite without writing Python.

## Reason for Change
The documentation audit of 2026-12-24 found this gap; it needs an owner decision or a new feature, so it was not fixed with the other findings.

## Implementation Intent
Add a `rag` target to `/session recover`, or a small CLI, that calls the existing recovery function.

## Target Files or Areas
- `scripts/db/recovery.py`
- `scripts/agent/commands/cmd_session.py`
- `docs/41_db/db_07_api_and_operations-recovery-and-reference.md`

## Required Changes
- Expose the existing rag recovery through one operator command.

## Constraints
- Keep observable behavior other than what Required Changes names.

## Acceptance Criteria
- An operator can run rag recovery without writing Python.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact
Update db_07.

## Out of Scope
- Behavior changes not named in Required Changes.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Re-verify every unused claim with a repository-wide search, including mock patch strings, before removing anything. Make the smallest change.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-095522
- **Related target files**: `scripts/db/recovery.py`, `scripts/agent/commands/cmd_session.py`, `docs/41_db/db_07_api_and_operations-recovery-and-reference.md`
