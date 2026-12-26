# Limit memory poisoning and provide a way to remove memories

## Priority
High

## Summary
Text from untrusted sources can reach memory through assistant or pasted user text, is re-injected in later sessions with the system role, and cannot be removed by the operator.

## Background
`docs/91_security/security_01_architecture-and-trust-boundaries.md` records the residual risk, and agent_11_01 states there is no delete operation.

## Problem
- Confirmed: assistant messages are an extraction source (`EVENT_ROLES` in `scripts/agent/memory/extract.py`). Tool output is not a source, and fenced or quoted text is removed, so untrusted text reaches memory only when the assistant restates it or a user pastes it unquoted.
- Confirmed: `_injected` in `scripts/agent/context_assembly.py` injects the memory block with the system role. `MEMORY_BLOCK_FRAMING` in `scripts/agent/memory/snippet_filter.py` calls the lines "recalled notes about the user" and says to treat them as data; it states neither their author, type, nor date.
- Confirmed: no command or function deletes one memory. Removal happens only through retention or by replacing `session.sqlite`.
- Confirmed: `episodic_events` stores no author role, so the source role of an existing row is unknown.
- Confirmed by reading code: `superseded_condition` in `scripts/agent/memory/mapper.py` depends on `duplicate_of` rows that cascade on delete, so deleting only the newest event of a duplicate chain makes the older one retrievable again.
- Inferred, not tested: the model may follow an injected instruction.

## Reason for Change
Found by a review of session and long-term memory handling on 2026-12-26 (commit 8cc85d860). The behavior affects data integrity, security, or correctness of what the agent remembers and sends to the model.

## Implementation Intent
Treat recalled memory as data with provenance, and give the operator a list and purge path.

## Target Files or Areas
- `scripts/agent/context_assembly.py`
- `scripts/agent/memory/snippet_filter.py`
- `scripts/agent/memory/extract.py`
- `scripts/agent/memory/store.py`

## Required Changes
- Inject memory in a non-system role or an equivalent data frame.
- Record and show provenance.
- Add an operator list and delete operation that also removes derived index rows.

## Constraints
Changes the no-CRUD decision of ADR-008, which needs approval.

## Acceptance Criteria
- An operator can find and delete one memory, including its FTS and vector rows.
- Injected memory states its source type and date.

## Testing Expectations
Unit and integration tests; documentation consistency checks.

## Documentation Impact
ADR-008, agent_11_01, and the security document.

## Out of Scope
A content moderation classifier.

## Dependencies
N/A: none

## Unresolved Questions
- Whether ADR-008 may gain a delete operation: the Plan records the recommended option and marks it as needing formal ADR approval.
- Whether the served model handles a non-system memory block well: not verified. The Plan keeps the system role and adds a data frame.

## AI Implementation Instruction
Re-verify each claim in Problem against current source before changing anything. Keep the change within the responsibility named here, add a regression test for each fixed behavior, and stop and report when a design decision in Unresolved Questions is not settled.

## Verification Results
Verified on 2026-12-26 at commit 20d0bf433.
- The claims hold. The route of untrusted text is narrowed as above.
- Added: a delete operation must remove the whole duplicate chain.
- Added: a delete does not remove the text from `messages` rows or from backups.
- `tests/db/test_session_vector_mode.py::test_episodic_memory_has_no_user_facing_slash_command` and ADR-008 INV-21 forbid a user command today.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261226-152535
- **Related target files**: `scripts/agent/context_assembly.py`, `scripts/agent/memory/snippet_filter.py`, `scripts/agent/memory/extract.py`, `scripts/agent/memory/store.py`
