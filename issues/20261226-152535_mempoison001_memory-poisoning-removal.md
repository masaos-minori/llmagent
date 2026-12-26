# Limit memory poisoning and provide a way to remove memories

## Priority
High

## Summary
Text read from untrusted sources can be stored and re-injected in later sessions with the system role, and cannot be removed.

## Background
`docs/91_security/security_01_architecture-and-trust-boundaries.md` records the residual risk, and agent_11_01 states there is no delete operation.

## Problem
- Confirmed: assistant messages are an extraction source (`scripts/agent/memory/extract.py`).
- Confirmed by reading code: `scripts/agent/context_assembly.py` injects memory with the system role, framed as recalled notes about the user (`scripts/agent/memory/snippet_filter.py`).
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
- Whether ADR-008 may gain a delete operation: 不明.
- Whether the served model handles a non-system memory block well: 不明.

## AI Implementation Instruction
Re-verify each claim in Problem against current source before changing anything. Keep the change within the responsibility named here, add a regression test for each fixed behavior, and stop and report when a design decision in Unresolved Questions is not settled.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261226-152535
- **Related target files**: `scripts/agent/context_assembly.py`, `scripts/agent/memory/snippet_filter.py`, `scripts/agent/memory/extract.py`, `scripts/agent/memory/store.py`
