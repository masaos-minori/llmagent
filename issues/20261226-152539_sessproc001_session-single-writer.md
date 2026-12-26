# Prevent two processes from writing one session

## Priority
High

## Summary
The design assumes one agent process, but nothing enforces it.

## Background
ADR-021 lists a single agent process as an assumption.

## Problem
- Reproduced: `delete_messages_from` in `scripts/agent/session_message_repo.py` deletes every later row, so a rollback in one process removes turns committed by another on the same session.
- Reproduced: after another process deletes the current session, each turn fails with `IntegrityError` while the session is not marked degraded.

## Reason for Change
Found by a review of session and long-term memory handling on 2026-12-26 (commit 8cc85d860). The behavior affects data integrity, security, or correctness of what the agent remembers and sends to the model.

## Implementation Intent
Lock the session (or the process) and report a vanished session explicitly.

## Target Files or Areas
- `scripts/agent/session.py`
- `scripts/agent/session_message_repo.py`
- `scripts/agent/commands/cmd_session.py`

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
- Per-session or process-wide lock: 不明.

## AI Implementation Instruction
Re-verify each claim in Problem against current source before changing anything. Keep the change within the responsibility named here, add a regression test for each fixed behavior, and stop and report when a design decision in Unresolved Questions is not settled.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261226-152539
- **Related target files**: `scripts/agent/session.py`, `scripts/agent/session_message_repo.py`, `scripts/agent/commands/cmd_session.py`
