# Make episodic memory retention and resolution states reachable

## Priority
High

## Summary
Most event types can never be deleted by retention, and a resolution can be processed before the failure it resolves.

## Background
Retention is configured per event type and protects unresolved rows (`docs/23_agent/agent_11_01_memory-overview-and-modes.md`, Episodic Memory).

## Problem
- Confirmed: `_make_event` in `scripts/agent/memory/extract.py` stores every type except `resolution` as `unresolved`; only failures have a path to `resolved` (`resolve_failures` in `scripts/agent/memory/write_ops.py`); no code sets `verified`. Retention in `scripts/db/episodic_retention.py` expires only resolved or verified rows, so `work_result`, `investigation_result`, `decision_history`, and `review_finding` rows never expire (reproduced on a temporary DB for the first three and for unresolved failures).
- Confirmed: `scripts/agent/memory/extract.py` orders candidates by importance and `scripts/agent/memory/ingestion.py` persists in that order, resolving only failures already stored. A failure and its resolution in one history left the failure unresolved with no relation (reproduced).
- Inferred from code: the single-open-failure condition can close an unrelated failure on any later fix statement, and a long failure split into chunks is never resolved.

## Reason for Change
Found by a review of session and long-term memory handling on 2026-12-26 (commit 8cc85d860). The behavior affects data integrity, security, or correctness of what the agent remembers and sends to the model.

## Implementation Intent
Define which types carry a resolution state, so that state protection applies only where the state can change. Persist selected events in chronological order.

## Target Files or Areas
- `scripts/agent/memory/extract.py`
- `scripts/agent/memory/ingestion.py`
- `scripts/agent/memory/write_ops.py`
- `scripts/db/episodic_retention.py`

## Required Changes
- Exempt stateless event types from unresolved protection, or define their state transitions.
- Persist the importance-selected events in source order.
- Tie failure resolution to evidence narrower than session-wide uniqueness.

## Constraints
Retention stays fail-closed for unknown types. Existing rows must be handled without manual SQL, or the need for it must be stated.

## Acceptance Criteria
- A retention run deletes an expired row of each configured type when no other protection applies.
- A failure followed by its resolution in one history ends `resolved` with a `resolution_of` relation.

## Testing Expectations
Unit and integration tests on a temporary `session.sqlite`.

## Documentation Impact
Update the retention and state rules in agent_11_01; record the decision against ADR-008.

## Out of Scope
Retention scheduling.

## Dependencies
N/A: none

## Unresolved Questions
- Which event types should have a resolution state is a design decision: 不明.

## AI Implementation Instruction
Re-verify each claim in Problem against current source before changing anything. Keep the change within the responsibility named here, add a regression test for each fixed behavior, and stop and report when a design decision in Unresolved Questions is not settled.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261226-152532
- **Related target files**: `scripts/agent/memory/extract.py`, `scripts/agent/memory/ingestion.py`, `scripts/agent/memory/write_ops.py`, `scripts/db/episodic_retention.py`
