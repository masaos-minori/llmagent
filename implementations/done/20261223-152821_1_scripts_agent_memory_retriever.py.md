## Goal
The two filter clauses are module constants and `HybridRetriever` stores no `_recency_days` (REQ-001, REQ-002).

## Scope
**Release unit**: cleanup
- In scope: `scripts/agent/memory/retriever.py`.
- Out of scope: SQL text, parameter order, `last_retrieval_mode`.

## Assumptions
- memref001 (vector-disabled ingestion) and memref002 (trimming stage) are already implemented, so the retriever, injection module, and test module are in their post-change state.
- In production the event is persisted after the lookup, so it can never be its own stored candidate; the exclusion argument protected only the index-less test path.
- `FtsRetriever._recency_days` is read by scoring and stays.

## Design decisions
- Delete the ignored inputs; require the dedup index; read the policy threshold directly.

## Alternatives considered
N/A: the Plan Design chose constants over a zero-argument function.

## Implementation
### Target file
`scripts/agent/memory/retriever.py`

### Procedure
Replace `_build_filters` with two module constants used by `_build_query_params`, and delete the `_recency_days` assignment of `HybridRetriever.__init__`.

### Method
Edit the file.

### Details
- Add `_REPO_FILTER = "AND m.repository = ?"` and `_BRANCH_FILTER = "AND m.branch = ?"` with the comment that each compares the value exactly, so an empty value matches only rows that carry an empty value.
- `_build_query_params` keeps its signature and return shape; it returns the constants in place of the builder result.
- Delete `self._recency_days = recency_days` in `HybridRetriever` only; the `recency_days` parameter is still passed to `FtsRetriever`; `FtsRetriever._recency_days` stays.

### Companion test files
- `tests/agent/memory/test_memory_retriever.py`
  - Procedure: Replace the `_build_filters("", "")` case by an assertion that the two constants equal `"AND m.repository = ?"` and `"AND m.branch = ?"` (import them instead of `_build_filters`), and replace the `r._recency_days` assertions of `TestRetrieverInit` by `r._fts._recency_days`.
  - Validation: `uv run pytest tests/agent/memory/test_memory_retriever.py -q -p no:randomly`: pass.

## Compatibility considerations
Behavior is unchanged for every production call.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/memory tests/agent/test_agent_factory.py -q -p no:randomly`: pass.
- `uv run mypy scripts/agent/memory/retriever.py`: no issue.
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-1`, `AC-2`: no `_build_filters` remains and SQL text and parameter order are unchanged.

## Out of Scope
- SQL text, parameter order, `last_retrieval_mode`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-153810 | 20261223-153810 | Implemented; tests pass |
| 2 | Run the targeted tests and the checkers per Validation plan | Completed | 20261223-153810 | 20261223-153810 | Implemented; tests pass |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-153810 | 20261223-153810 | Implemented; tests pass |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-001, REQ-002
- **Source issue**: issues/20261223-003119_memref005_memory-unused-parameters.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-015045_memref005_memory-unused-parameters.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-152821
- **Related target files**: `scripts/agent/memory/retriever.py`, `tests/agent/memory/test_memory_retriever.py`
