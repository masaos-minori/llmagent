# Build one message repository per session

## Priority
Low

## Summary
The session rebuilds its cached message repository whenever the session id differs.

## Background
- The `_message_repo` property rebinds by `session_id`, `start()` constructs another one, and class-level defaults support it.
- Only `save` and `save_phase_grouped` use the bound id; most methods take `session_id` as an argument.

## Problem
Property, setter, and class defaults exist only to serve the rebinding.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Construct one repository in `__init__` and pass `session_id` to the two methods that need it.

## Target Files or Areas
- `scripts/agent/session.py`
- `scripts/agent/session_message_repo.py`

## Required Changes
- Remove the property, setter, and class defaults.
- Pass the session id as an argument.
- Update the tests that construct the repository with a session id or call `save` or `save_phase_grouped` on it.

## Constraints
- Every write must use the current session id.

## Acceptance Criteria
- One repository instance per session; session switching tests pass.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact
Update the lazy-rebinding sentences in `docs/23_agent/agent_04_01_*` and `docs/23_agent/agent_09_01_*`.

## Out of Scope
- Behavior changes not named in Required Changes.

## Dependencies
Depends on the unused-session-members issue (session001), which edits the same files.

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
- **Generated at**: 20261223-234643
- **Related target files**: `scripts/agent/session.py`, `scripts/agent/session_message_repo.py`
