# Keep one session title length limit

## Priority
Low

## Summary
Three constants express the same 32-character title limit and one truncation branch cannot fire.

## Background
- The display, storage, and truncation constants in `session.py`, `session_store_repo.py`, and `commands/session_title.py` are all 32.
- The only title update truncates before writing, so the listing's longer-than-32 branch is dead.

## Problem
Duplicate constants and dead truncation.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Keep one constant next to the store and delete the listing truncation and the lazy imports that served it.

## Target Files or Areas
- `scripts/agent/session.py`
- `scripts/agent/session_store_repo.py`
- `scripts/agent/commands/session_title.py`
- `scripts/agent/commands/cmd_session.py`

## Required Changes
- Replace the three constants with one.
- Remove the dead truncation branch and update tests.

## Constraints
- Keep observable behavior other than what Required Changes names.

## Acceptance Criteria
- One title limit constant remains.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact
None.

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
- **Generated at**: 20261223-234645
- **Related target files**: `scripts/agent/session.py`, `scripts/agent/session_store_repo.py`, `scripts/agent/commands/session_title.py`, `scripts/agent/commands/cmd_session.py`
