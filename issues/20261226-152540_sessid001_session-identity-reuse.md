# Do not reuse session identity across recreated or restored databases

## Priority
Medium

## Summary
Recreating or restoring `session.sqlite` reuses integer ids that other state still refers to.

## Background
ADR-020 allows `session.sqlite` to be archived and recreated on its own.

## Problem
- Inferred, not reproduced: ids restart at 1 (`scripts/db/schema_sql.py`) while `workflow.sqlite` keys rows by the session id string (`scripts/agent/workflow/tool_call_state_ops.py`), so interrupted calls of an old session can appear in a new one.
- Inferred, not reproduced: `/session recover` (`scripts/agent/services/db_maintenance_service.py`) replaces the DB without rebinding the running session id, history, or finalized marker.

## Reason for Change
Found by a review of session and long-term memory handling on 2026-12-26 (commit 8cc85d860). The behavior affects data integrity, security, or correctness of what the agent remembers and sends to the model.

## Implementation Intent
Give sessions a stable identifier across stores and force a new session after recovery.

## Target Files or Areas
- `scripts/db/schema_sql.py`
- `scripts/agent/services/db_maintenance_service.py`
- `scripts/agent/session.py`
- `scripts/agent/workflow/tool_call_state_ops.py`

## Required Changes
- Use a UUID as the cross-store key, or detach workflow rows on recreation.
- Transition to a new session after a successful recovery.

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
- Confirm both failures with a reproduction first: 不明.

## AI Implementation Instruction
Re-verify each claim in Problem against current source before changing anything. Keep the change within the responsibility named here, add a regression test for each fixed behavior, and stop and report when a design decision in Unresolved Questions is not settled.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261226-152540
- **Related target files**: `scripts/db/schema_sql.py`, `scripts/agent/services/db_maintenance_service.py`, `scripts/agent/session.py`, `scripts/agent/workflow/tool_call_state_ops.py`
