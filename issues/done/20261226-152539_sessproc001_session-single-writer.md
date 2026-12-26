# Prevent two processes from writing one session

## Priority
High

## Summary
The design assumes one agent process, but nothing enforces it.

## Background
ADR-021 lists a single agent process as an assumption.

## Problem
- Confirmed by reading code: `delete_messages_from` in `scripts/agent/session_message_repo.py` deletes every row above the marker for the session, so a rollback in one process removes turns committed by another on the same session.
- Confirmed by reading code: after another process deletes the current session, each message write fails the foreign key (`IntegrityError`), the compensation delete then succeeds, so the session is not marked degraded and every later turn fails the same way.
- Confirmed by reading code: `/session delete` refuses only the caller's own session, and `purge_old_sessions` in `scripts/db/maintenance.py` exempts only the caller's session, so another process's session in use can be removed.
- Confirmed: nothing under `scripts/` takes a process or session lock, although ADR-021 assumes a single agent process.

## Reason for Change
Found by a review of session and long-term memory handling on 2026-12-26 (commit 8cc85d860). The behavior affects data integrity, security, or correctness of what the agent remembers and sends to the model.

## Implementation Intent
Lock the session (or the process) and report a vanished session explicitly.

## Target Files or Areas
- `scripts/agent/session.py`
- `scripts/agent/session_message_repo.py`
- `scripts/agent/commands/cmd_session.py`
- `scripts/agent/services/session_transition.py`
- `scripts/db/maintenance.py`

## Required Changes
- Take a per-session or process lock.
- Refuse delete and purge of a locked session.
- Turn the foreign key failure into a clear message.

## Constraints
A crash must not leave a lock that blocks the next start.

## Acceptance Criteria
- A second process cannot load a session in use.
- A missing session produces guidance to start a new one.

## Testing Expectations
Tests with two repository instances.

## Documentation Impact
State the enforcement in ADR-021 assumptions and agent_04_01.

## Out of Scope
Multi-writer support.

## Dependencies
N/A: none

## Unresolved Questions
- Per-session or process-wide lock. The Plan records the recommended option (per session).

## AI Implementation Instruction
Re-verify each claim in Problem against current source before changing anything. Keep the change within the responsibility named here, add a regression test for each fixed behavior, and stop and report when a design decision in Unresolved Questions is not settled.

## Verification Results
Verified on 2026-12-26 at commit 20d0bf433.
- The claims hold.
- Added: purge is a second path that removes another process's session.
- `scripts/db` may import only `shared`, so a lock used by both layers belongs in `scripts/shared/`.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261226-152539
- **Related target files**: `scripts/agent/session.py`, `scripts/agent/session_message_repo.py`, `scripts/agent/commands/cmd_session.py`
