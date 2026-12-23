# Report loading an empty session with its own message

## Priority
Medium

## Summary
Loading a session without messages falls through to the generic command error handler.

## Background
- `restore_session` raises `SessionNoMessagesError`, but `rg -n SessionNoMessagesError scripts` shows no handler; the load command catches only not-found and refused.

## Problem
The user sees a generic failure for an expected condition.

## Reason for Change
It is a defect found during the session review.

## Implementation Intent
Handle the exception beside the other expected load errors.

## Target Files or Areas
- `scripts/agent/commands/cmd_session.py`

## Required Changes
- Catch the error and print a specific message.
- Add a test for loading an empty session.

## Constraints
- Keep observable behavior other than what Required Changes names.

## Acceptance Criteria
- Loading an empty session prints a specific message and keeps the current session.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact
Update the session load command description if it lists its error messages.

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
- **Generated at**: 20261223-234646
- **Related target files**: `scripts/agent/commands/cmd_session.py`
