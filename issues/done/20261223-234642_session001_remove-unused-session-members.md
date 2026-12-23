# Remove unused session and message-repository members

## Priority
Medium

## Summary
Several session members are reached only by tests.

## Background
- `AgentSession.replace_messages` has no production caller; persistence uses `replace_session_messages`.
- `strict_mode`, `roles_source`, and the `skipped_*`/`stat_skipped_*` counters have no production reader; the only construction is in `context.py` with `db_config` only.
- `AgentSession.clear_degraded` has no caller and its docstring says so.

## Problem
Test-only surface makes the session API look larger than it is.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Delete the members and their tests, keeping the warning logs and `get_valid_roles`, which persistence uses.

## Target Files or Areas
- `scripts/agent/session.py`
- `scripts/agent/session_message_repo.py`
- `scripts/agent/turn_persistence.py`

## Required Changes
- Remove the unused method, parameters, counters, and placeholder method, at both the session and the repository level (`strict_mode`, `roles_source`, `stat_skipped_*`).
- Fix docstrings that mention them.
- Update tests and the state-model and reference documents.

## Constraints
- The repository-level `replace_messages` stays.
- Skipped writes must still log a warning.

## Acceptance Criteria
- No production or test reference to a removed name remains.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact
Update `docs/23_agent/agent_04_01_*`, `agent_12_*`, and `agent_09_01_*` where they name removed members.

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
- **Generated at**: 20261223-234642
- **Related target files**: `scripts/agent/session.py`, `scripts/agent/session_message_repo.py`, `scripts/agent/turn_persistence.py`
