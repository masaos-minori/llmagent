# Do not inject memories that are not relevant to the query

## Priority
Medium

## Summary
Retrieval must be able to return nothing when no stored memory is related.

## Background
Found in a review of the session and long-term memory implementation at HEAD `fb87250b3`.

- `Explicit in code`: vector hits are returned ordered by distance with no upper bound on distance (`scripts/agent/memory/retriever.py:179`).
- `Operationally observed` (throwaway script): an unrelated memory with an opposite vector was returned.
- `Needs confirmation`: whether the rank-fusion merge discards the scoring factors (resolution state, recency) for vector hits.

## Problem
The injection slots are filled on every turn regardless of relevance.

## Reason for Change
Unrelated past observations add noise and can mislead the model.

## Implementation Intent
Add a relevance floor for both retrieval sources and apply re-scoring after the merge.

## Target Files or Areas
- `scripts/agent/memory/retriever.py`
- `scripts/agent/memory/scoring.py`
- `config/agent.toml`

## Required Changes
- Add a distance threshold and a minimum lexical match rule.
- Verify and, if needed, fix scoring after the merge.

## Constraints
N/A: none beyond the existing architecture boundaries.

## Acceptance Criteria
- A query unrelated to all memories injects nothing.
- Related memories are still returned.

## Testing Expectations
Regression tests with fixed vectors in a temporary database, plus a distance measurement with the real embedding server to choose the threshold.

## Documentation Impact
Document the threshold key and its effect.

## Out of Scope
Embedding model changes.

## Dependencies
- Behavior-preserving refactor (work item `r2mem001`) touches the same area. It was uncommitted in another session's working tree when this issue was filed; re-verify this issue against current source after it lands. This issue does not depend on it.

## Unresolved Questions
Needs confirmation: the threshold value, which depends on the embedding model's distance distribution.

## AI Implementation Instruction
Do not hard-code a threshold that was not measured.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-211819
- **Related target files**: `scripts/agent/memory/retriever.py`, `scripts/agent/memory/scoring.py`, `config/agent.toml`
