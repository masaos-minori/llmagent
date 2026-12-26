# Make episodic memory retention and resolution states reachable

## Priority
High

## Summary
Most event types can never be deleted by retention, and a resolution can be processed before the failure it resolves.

## Background
Retention is configured per event type and protects unresolved rows (`docs/23_agent/agent_11_01_memory-overview-and-modes.md`, Episodic Memory).

## Problem
- Confirmed: `_make_event` in `scripts/agent/memory/extract.py` stores every type except `resolution` as `unresolved`; only failures have a path to `resolved` (`resolve_failures` in `scripts/agent/memory/write_ops.py`); no code sets `verified`. Retention in `scripts/db/episodic_retention.py` expires only resolved or verified rows, so `review_finding`, `investigation_result`, `work_result`, and `decision_history` rows never expire.
- Confirmed (reproduced): `extract_memories` orders candidates by importance and `scripts/agent/memory/ingestion.py` persists in that order, resolving only failures already stored. When the resolution has the higher importance, the failure stays `unresolved` with no relation. The defect depends on the importance order, not on every history.
- Confirmed (reproduced): a resolution message that names the problem ("fixed the timeout") also yields a `failure` event with the same content. If it is persisted after the `resolution`, it stays `unresolved` for good.
- Confirmed (existing test `test_the_fix_resolves_the_only_open_failure` in `tests/agent/memory/test_memory_lifecycle.py`): the single-open-failure rule resolves a failure that shares no term with the fix statement, so any later fix statement can close an unrelated failure.
- Confirmed (reproduced): a failure longer than the 500-character content limit is stored as several distinct `failure` rows, and the single-open-failure rule never resolves them.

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
- Which event types carry a resolution state is a design decision. The Plan records the recommended option (`failure` only) and the ADR-008 approval it needs.

## AI Implementation Instruction
Re-verify each claim in Problem against current source before changing anything. Keep the change within the responsibility named here, add a regression test for each fixed behavior, and stop and report when a design decision in Unresolved Questions is not settled.

## Verification Results
Verified on 2026-12-26 at commit 20d0bf433.
- All claims hold. The former "Inferred" claims are now confirmed by reproduction on a temporary `session.sqlite`.
- Added: the self-generated `failure` row of a resolution message.
- Added: an `importance` of 0.8 or more (the configured threshold) also protects a row from retention for good. This is configured behavior and stays out of scope.
- The chunking cause of the split-failure claim is removed by the memextract001 change (one evidencing statement per message).

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261226-152532
- **Related target files**: `scripts/agent/memory/extract.py`, `scripts/agent/memory/ingestion.py`, `scripts/agent/memory/write_ops.py`, `scripts/db/episodic_retention.py`
