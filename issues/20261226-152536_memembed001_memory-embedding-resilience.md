# Keep one rejected input from disabling embeddings and backfill missing vectors

## Priority
Medium

## Summary
A single rejected request opens the embedding circuit, and rows written during an outage never get vectors.

## Background
`docs/23_agent/agent_11_02_memory-gate-data-model-search.md` describes the circuit as tripping on continuous failures.

## Problem
- Confirmed with a mock HTTP server: `scripts/agent/memory/embedding_client.py` retries and counts 4xx responses, so three attempts of one request reach the threshold of three.
- Inferred from code: `scripts/agent/memory/injection.py` sends the user input without a length limit.
- Inferred from code: `scripts/agent/memory/write_ops.py` inserts a vector only when one exists and rebuild covers FTS only; no model identity is stored, so a model change of the same dimension mixes vector spaces.

## Reason for Change
Found by a review of session and long-term memory handling on 2026-12-26 (commit 8cc85d860). The behavior affects data integrity, security, or correctness of what the agent remembers and sends to the model.

## Implementation Intent
Separate client errors from outages, bound the query length, and make vectors rebuildable.

## Target Files or Areas
- `scripts/agent/memory/embedding_client.py`
- `scripts/agent/memory/injection.py`
- `scripts/agent/memory/write_ops.py`

## Required Changes
- Do not retry or count 4xx.
- Truncate the query to a configured length.
- Record the embedding model id and add a vector backfill.

## Constraints
Embedding stays optional.

## Acceptance Criteria
- One 400 response leaves the circuit closed.
- Backfill adds vectors to rows that lack them.
- A model change is detected.

## Testing Expectations
Unit tests with a mock server.

## Documentation Impact
agent_11_02 and agent_09_01.

## Out of Scope
Choosing another embedding model.

## Dependencies
N/A: none

## Unresolved Questions
- Whether the real server rejects long input: 不明.

## AI Implementation Instruction
Re-verify each claim in Problem against current source before changing anything. Keep the change within the responsibility named here, add a regression test for each fixed behavior, and stop and report when a design decision in Unresolved Questions is not settled.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261226-152536
- **Related target files**: `scripts/agent/memory/embedding_client.py`, `scripts/agent/memory/injection.py`, `scripts/agent/memory/write_ops.py`
