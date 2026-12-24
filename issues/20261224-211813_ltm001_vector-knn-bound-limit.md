# Keep the memory vector search within the sqlite-vec neighbour limit

## Priority
High

## Summary
Scoped memory search must not fail once the number of stored vectors grows.

## Background
Found in a review of the session and long-term memory implementation at HEAD `fb87250b3`.

- `Explicit in code`: the KNN bound starts at the candidate limit and doubles until enough rows pass the filters or the bound reaches the row count (`scripts/agent/memory/retriever.py:179`).
- `Operationally observed` (in-memory `vec0` table): `k = 6400` raises `OperationalError: k value in knn query too large, provided 6400 and the limit is 4096`.

## Problem
When few stored events match the branch or repository filter, the bound passes 4096 once there are a few thousand vectors. The error is not classified as degraded mode, so memory injection fails on every turn.

## Reason for Change
The failure appears only after long use and then persists.

## Implementation Intent
Cap the bound at the extension limit, or filter before the KNN scan so scope does not require an unbounded scan.

## Target Files or Areas
- `scripts/agent/memory/retriever.py`
- `scripts/db/schema_sql.py`

## Required Changes
- Never request more than 4096 neighbours.
- Define what is returned when scoped hits lie beyond that bound.

## Constraints
N/A: none beyond the existing architecture boundaries.

## Acceptance Criteria
- With more than 4096 vectors and a new branch, search returns without error.
- The degraded or partial result is logged.

## Testing Expectations
A regression test that fails before the change and passes after it, against a temporary database; ruff, mypy, and the affected test packages pass.

## Documentation Impact
Update the retrieval failure-behaviour description.

## Out of Scope
Ranking changes.

## Dependencies
- Behavior-preserving refactor (work item `r2mem001`) touches the same area. It was uncommitted in another session's working tree when this issue was filed; re-verify this issue against current source after it lands. This issue does not depend on it.

## Unresolved Questions
Needs confirmation: whether the ingestion-time duplicate search shares the same bound.

## AI Implementation Instruction
Reproduce the error in a test with a temporary database before changing the loop.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-211813
- **Related target files**: `scripts/agent/memory/retriever.py`, `scripts/db/schema_sql.py`
