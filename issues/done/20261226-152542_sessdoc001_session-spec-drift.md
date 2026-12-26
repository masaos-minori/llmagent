# Align the session specification with the implementation

## Priority
Medium

## Summary
Two statements in the state model document do not match the code.

## Background
N/A: covered by Summary

## Problem
- Confirmed (reproduced by calling the emitter): the title-fallback section of `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` documents an audit entry `session_title_fallback ... error=<exception class>`. `scripts/agent/commands/session_title.py` appends a `privileged_action` event with the fixed `error_code` `provider_error`, the `generation`, and the `session_id`. The exception class goes only to the log line. The record is appended only when the fallback title was persisted.
- Confirmed by reading code: the same document says the turn boundary owns every `messages` write of a turn, but `save_memory_position` in `scripts/agent/session_message_repo.py` writes a row outside it. `persist_rows_before_coverage` calls it during a turn (`scripts/agent/context_payload.py`), and `delete_messages_from` deliberately leaves the row.

## Reason for Change
Found by a review of session and long-term memory handling on 2026-12-26 (commit 8cc85d860). The behavior affects data integrity, security, or correctness of what the agent remembers and sends to the model.

## Implementation Intent
Correct the document. The code is intentional: an exception class name is not a member of the closed audit error vocabulary (`docs/41_db/db_10_audit_store.md`, Normalization map), and the position row describes earlier turns only.

## Target Files or Areas
- `docs/23_agent/agent_04_01_state-and-persistence-state-model.md`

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
- N/A: the code side is the intended one.

## AI Implementation Instruction
Re-verify each claim in Problem against current source before changing anything. Keep the change within the responsibility named here, add a regression test for each fixed behavior, and stop and report when a design decision in Unresolved Questions is not settled.

## Verification Results
Verified on 2026-12-26 at commit 20d0bf433.
- Both claims hold.
- Refuted in part: no code change is needed in `scripts/agent/commands/session_title.py`.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261226-152542
- **Related target files**: `docs/23_agent/agent_04_01_state-and-persistence-state-model.md`, `scripts/agent/commands/session_title.py`
