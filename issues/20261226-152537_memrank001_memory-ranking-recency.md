# Keep relevance dominant in memory ranking and show age in snippets

## Priority
Medium

## Summary
Score boosts outweigh relevance, and the model cannot tell an old statement from a newer one that replaces it.

## Background
`docs/23_agent/agent_11_02_memory-gate-data-model-search.md` defines the ranking and the snippet content.

## Problem
- Inferred by calculation: `scripts/agent/memory/retriever.py` multiplies an RRF score by up to 1.70 (`scripts/agent/memory/scoring.py`); with k=60 adjacent ranks differ by about 1.6 percent. The FTS side has no relevance floor.
- Confirmed by reading code: `scripts/agent/memory/injection.py` puts only text and score in the snippet, so two contradicting decisions are indistinguishable.

## Reason for Change
Found by a review of session and long-term memory handling on 2026-12-26 (commit 8cc85d860). The behavior affects data integrity, security, or correctness of what the agent remembers and sends to the model.

## Implementation Intent
Reduce boosts to tie-breaking strength and add date, type, and state to the snippet.

## Target Files or Areas
- `scripts/agent/memory/retriever.py`
- `scripts/agent/memory/scoring.py`
- `scripts/agent/memory/injection.py`

## Required Changes
- Bound the boost relative to rank differences.
- Add an FTS relevance floor.
- Add date, type, and state to snippets.
- Define how a later decision supersedes an earlier one.

## Constraints
Stay within the memory token budget.

## Acceptance Criteria
- A clearly more relevant row is not overtaken by boosts alone.
- Each injected snippet carries its date.

## Testing Expectations
Unit tests on ranking.

## Documentation Impact
agent_11_02.

## Out of Scope
Tuning against production data.

## Dependencies
N/A: none

## Unresolved Questions
- Supersede rule: 不明.

## AI Implementation Instruction
Re-verify each claim in Problem against current source before changing anything. Keep the change within the responsibility named here, add a regression test for each fixed behavior, and stop and report when a design decision in Unresolved Questions is not settled.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261226-152537
- **Related target files**: `scripts/agent/memory/retriever.py`, `scripts/agent/memory/scoring.py`, `scripts/agent/memory/injection.py`
