# Give HybridRetriever.search one FTS-only exit

## Priority
Low

## Summary
Replace the four copied FTS-only fallback blocks in `HybridRetriever.search` with one helper, and build the KNN query parameters without rearranging a tuple.

## Background
Found by the `memo-issue.md` refactoring review pass over `scripts/agent/memory/`.

## Problem
In `scripts/agent/memory/retriever.py`:
- `HybridRetriever.search` repeats `log; last_retrieval_mode = "fts_only"; fts_fallback_count += 1; return fts_hits` four times.
- `VectorRetriever.knn_search` asks `_build_query_params` for parameters ending in the limit, then rebuilds them as `(params[0], bound, *params[1:-1])`.
- The comment above `_build_exclusion` mentions a branch filter that does not exist (`_build_query_params` states the branch never filters).

## Reason for Change
A new fallback reason can easily miss the counter that `/stats` reports, and the index-based reordering depends on the helper's internal order.

## Implementation Intent
One private method records an FTS-only result. The parameter helper returns only the scope parameters, and each caller adds its own leading and trailing values.

## Target Files or Areas
- `scripts/agent/memory/retriever.py`
- `tests/agent/memory/test_memory_retriever.py`

## Required Changes
- Add a private helper that sets `last_retrieval_mode` and increments `fts_fallback_count`, used by all four fallback paths.
- Make `_build_query_params` return the repository and session parameters with the two SQL clauses; `FtsRetriever` and `VectorRetriever` compose their own tuples.
- Correct the stale filter comment.
- Update the `_build_query_params` tests.

## Constraints
- No behavior change: log levels and texts, mode values, counter increments, SQL text, and bind order stay as they are.
- The missing-vector-capability check still re-raises every other `sqlite3.OperationalError`.

## Acceptance Criteria
- `fts_fallback_count += 1` appears once in the file.
- `knn_search` has no `params[` indexing.
- `tests/agent/memory` passes; only the helper tests change.

## Testing Expectations
`uv run pytest tests/agent/memory`, ruff, mypy.

## Documentation Impact
Not required: private structure only.

## Out of Scope
- Ranking, RRF, and scope rules.
- Removing `last_retrieval_mode`.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Keep the log calls at their current sites if moving them would change their text.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-164714
- **Related target files**: `scripts/agent/memory/retriever.py`, `tests/agent/memory/test_memory_retriever.py`
