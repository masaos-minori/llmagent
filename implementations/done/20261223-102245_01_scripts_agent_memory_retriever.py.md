## Goal
- Make `HybridRetriever.knn_search()` return no neighbors in the vector-disabled mode or when the vector capability is missing, so that session-end ingestion persists every event.

## Scope
**Release unit**: N/A: not part of a release unit
- One file: `scripts/agent/memory/retriever.py`.

## Assumptions
- `knn_search()` only delegates to `VectorRetriever.knn_search()`, while `search()` checks `session_vector_enabled` and catches the missing-capability error.
- `MemoryIngestionService._canonical_neighbor_ids()` is the only production caller.
- `db/session_consistency.py` and `db/episodic_retention.py` already guard their vector-table access.
- Overlap: the Plan memref005 also edits this module and runs after this one; compatible.

## Design decisions
- The retriever owns the vector-mode decision; reuse `_missing_vector_capability()`; no broad `except`.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`scripts/agent/memory/retriever.py`
### Procedure
- Add the mode check and the missing-capability handling to `HybridRetriever.knn_search()`.
### Method
- Early return before the query; `try`/`except sqlite3.OperationalError` that re-raises every other message.
### Details
- Return `[]` when `getattr(self._db_config, "session_vector_enabled", True)` is false, matching `search()`.
- Catch `sqlite3.OperationalError`, `raise` unless `_missing_vector_capability(e)`, else return `[]`.
- Do not change `last_retrieval_mode` or `fts_fallback_count`; update the docstring.

### Companion test files
- `tests/agent/memory/test_memory_vec_session.py`
  - Procedure: Add an ingestion case on a `session_vector_enabled=False` schema with the real store, retriever, `MemoryIngestionService` and a stub embedding client, with a history that yields several events (write it first and confirm that it fails), plus the two wrapper error cases.
  - Validation: `uv run pytest tests/agent/memory/test_memory_vec_session.py` passes, none skipped.
- `tests/agent/memory/test_memory_retriever.py`
  - Procedure: In `TestMissingVectorTable::test_knn_search_raises_when_the_table_is_missing`, call `VectorRetriever` directly. Added during implementation (amendment class: fallout): the case built `HybridRetriever` through the module alias `MemoryRetriever`, so it pinned the behavior that REQ-002 changes; the Plan described it as pinning `VectorRetriever`.
  - Validation: `uv run pytest tests/agent/memory/test_memory_retriever.py` passes.

## Compatibility considerations
N/A: no public interface change

## Security considerations
No new input. A query error other than the two missing-capability messages still propagates.

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run pytest tests/agent/memory/test_memory_vec_session.py tests/agent/memory/test_memory_layer.py tests/agent/memory/test_memory_retriever.py` passes with no skip in the first module.
- `uv run ruff check scripts/ tests/`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports` report nothing.

## Completion criteria
- AC-1: vector-disabled ingestion of several events returns `True` and persists all.
- AC-2: disabled returns `[]`; enabled with a missing table returns `[]`; another `OperationalError` propagates.
- AC-3: existing tests pass unchanged, except the one retargeted to `VectorRetriever` (see Companion test files).

## Out of Scope
- Exact-hash dedup and thresholds; `VectorRetriever.knn_search()`; the loop of `on_session_stop()`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — |  |
| 2 | Add or update tests per Validation plan | Completed | — | — |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — |  |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`
- **Source issue**: issues/20261223-003115_memref001_ingestion-vector-disabled-abort.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-012712_memref001_ingestion-vector-disabled-abort.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-102245
- **Related target files**: `scripts/agent/memory/retriever.py`, `tests/agent/memory/test_memory_vec_session.py`, `tests/agent/memory/test_memory_retriever.py`
