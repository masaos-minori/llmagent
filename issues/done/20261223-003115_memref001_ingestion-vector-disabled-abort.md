# Skip near-duplicate KNN linking when the session vector index is disabled

## Priority
High

## Summary
With `session_vector_enabled` off and embedding on, session-end memory ingestion stops after the first new event.

## Background
ADR-008 DD-09 and DD-24: the vector-disabled mode creates `session.sqlite` without `episodic_events_vec`, independently of the embedding setting, and vector features are optional.

Verification 2026-12-23: **Confirmed, reproduced.** With a `session_vector_enabled=False` schema, a succeeding embedding client and a history yielding 10 events, `on_session_stop` raised `sqlite3.OperationalError: no such table: episodic_events_vec` and exactly 1 event was persisted. `ingestion._canonical_neighbor_ids` is the only production caller of `HybridRetriever.knn_search`. The shipped `config/agent.toml` sets the mode to true, so only operators who turn it off are affected. `test_memory_retriever.py` pins that `VectorRetriever.knn_search` itself raises on a missing table; keep that contract and handle it in the `HybridRetriever` wrapper.

## Problem
`save_event` skips the vector insert in disabled mode, but `MemoryIngestionService._persist_event_with_embedding` still calls `_link_canonical_duplicates` whenever an embedding exists. That calls `HybridRetriever.knn_search`, which delegates to `VectorRetriever.knn_search` without the mode check or missing-capability handling that `HybridRetriever.search` has; the query on the missing table raises `sqlite3.OperationalError`. It is not caught in the loop of `on_session_stop`, so the remaining events are not persisted; `session_persister` only logs the failure (Explicit in code; reproduced).

## Reason for Change
Data loss of episodic memory in a supported (non-default) configuration.

## Implementation Intent
Make the duplicate-linking path respect the vector mode, with the decision owned by the retriever so both read paths behave alike.

## Target Files or Areas
- `scripts/agent/memory/retriever.py`
- `scripts/agent/memory/ingestion.py`
- `tests/agent/memory/test_memory_vec_session.py`
- `tests/agent/memory/test_memory_layer.py`

## Required Changes
- Return no neighbors from the ingestion KNN path when the mode is disabled or the vector capability is missing.
- Keep other `OperationalError` causes propagating.
- Add a test with a real vector-disabled schema, an embedding client that succeeds, and several events.

## Constraints
Vector failures must not invalidate canonical events or FTS rows (ADR-008 DD-24).

## Acceptance Criteria
- All extracted events are persisted in vector-disabled mode with embedding enabled.
- Vector-enabled duplicate linking is unchanged.

## Testing Expectations
The new schema-level test (first reproducing the failure) plus existing ingestion and retriever tests.

## Documentation Impact
None expected; behavior then matches the documented degradation.

## Out of Scope
Exact-hash dedup and thresholds.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Write the failing test first; do not catch broad exceptions around the whole loop.

## Traceability
- **Workflow phase**: `python-code-review`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-003115
- **Related target files**: `scripts/agent/memory/retriever.py`, `scripts/agent/memory/ingestion.py`, `tests/agent/memory/test_memory_vec_session.py`, `tests/agent/memory/test_memory_layer.py`
