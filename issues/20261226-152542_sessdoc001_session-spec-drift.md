# Align the session specification with the implementation

## Priority
Medium

## Summary
Two statements in the state model document do not match the code.

## Background
N/A: covered by Summary

## Problem
- Reported by review, re-check before editing: the title fallback is documented as `session_title_fallback` with the exception class, but `scripts/agent/commands/session_title.py` sends a `privileged_action` event with a fixed `provider_error` code.
- Reported by review: the document says every message write of a turn goes through the persistence boundary, but `save_memory_position` in `scripts/agent/session_message_repo.py` writes a row directly and it is not compensated.

## Reason for Change
Found by a review of session and long-term memory handling on 2026-12-26 (commit 8cc85d860). The behavior affects data integrity, security, or correctness of what the agent remembers and sends to the model.

## Implementation Intent
Correct the document, or the audit event where the documented form is the intended one.

## Target Files or Areas
- `docs/23_agent/agent_04_01_state-and-persistence-state-model.md`
- `scripts/agent/commands/session_title.py`

## Required Changes
- Fix the audit description.
- Document the memory position write as an exception.

## Constraints
Documentation is written in English.

## Acceptance Criteria
- Both statements match the code.

## Testing Expectations
Documentation consistency checks.

## Documentation Impact
agent_04_01.

## Out of Scope
Behavior changes beyond the audit event.

## Dependencies
N/A: none

## Unresolved Questions
- Which side of the audit mismatch is intended: 不明.

## AI Implementation Instruction
Re-verify each claim in Problem against current source before changing anything. Keep the change within the responsibility named here, add a regression test for each fixed behavior, and stop and report when a design decision in Unresolved Questions is not settled.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261226-152542
- **Related target files**: `docs/23_agent/agent_04_01_state-and-persistence-state-model.md`, `scripts/agent/commands/session_title.py`
