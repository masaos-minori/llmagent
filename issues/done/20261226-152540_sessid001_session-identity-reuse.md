# Do not reuse session identity across recreated or restored databases

## Priority
Medium

## Summary
Recreating or restoring `session.sqlite` reuses integer ids that other state still refers to.

## Background
ADR-020 allows `session.sqlite` to be archived and recreated on its own.

## Problem
- Confirmed (reproduced on temporary databases): `sessions.session_id` restarts at 1 in a recreated `session.sqlite` (`scripts/db/schema_sql.py`), while `workflow.sqlite` keys tasks by the session id string. An old `tool_call_state` row was classified `interrupted` for the new session 1 and produced a replay directive (`scripts/agent/workflow/tool_call_state_ops.py`).
- Confirmed by reading code: `/session recover` (`recover_session` in `scripts/agent/services/db_maintenance_service.py`) replaces the database file and leaves the running session id, history, and in-memory finalized marker (`scripts/agent/session.py`) untouched. A restored backup also reissues the ids of sessions created after the backup.

## Reason for Change
Found by a review of session and long-term memory handling on 2026-12-26 (commit 8cc85d860). The behavior affects data integrity, security, or correctness of what the agent remembers and sends to the model.

## Implementation Intent
Detach older workflow tasks from a session id at the moment that id is issued, and switch to a new session after a successful recovery. A new cross-store key column would force an Archive/Recreate of `session.sqlite` and is not needed for this.

## Target Files or Areas
- `scripts/agent/session.py`
- `scripts/agent/workflow/task_ops.py`
- `scripts/agent/services/session_transition.py`
- `scripts/agent/commands/cmd_session.py`

## Required Changes
- Detach workflow rows that already carry a newly issued session id.
- Transition to a new session after a successful recovery, without finalizing the old in-memory state into the restored database.

## Constraints
Schema change follows `rules/persisted-schema-change.md`.

## Acceptance Criteria
- A recreated DB shows no workflow state of older sessions.
- After recovery the running session points at an existing row.

## Testing Expectations
Integration tests with temporary databases.

## Documentation Impact
ADR-020 and agent_07_07.

## Out of Scope
Automatic schema migration.

## Dependencies
N/A: none

## Unresolved Questions
- N/A: the reproduction is done.

## AI Implementation Instruction
Re-verify each claim in Problem against current source before changing anything. Keep the change within the responsibility named here, add a regression test for each fixed behavior, and stop and report when a design decision in Unresolved Questions is not settled.

## Verification Results
Verified on 2026-12-26 at commit 20d0bf433.
- Both former "Inferred" claims hold; the first is reproduced, the second confirmed by reading code.
- Refuted in part: the first suggested change (a UUID cross-store key in `scripts/db/schema_sql.py`) is not required. It would change the schema fingerprint and lose Episodic Memory on upgrade.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261226-152540
- **Related target files**: `scripts/db/schema_sql.py`, `scripts/agent/services/db_maintenance_service.py`, `scripts/agent/session.py`, `scripts/agent/workflow/tool_call_state_ops.py`
