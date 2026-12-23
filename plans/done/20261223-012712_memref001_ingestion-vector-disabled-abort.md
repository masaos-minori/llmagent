## Goal
- Session-end memory ingestion persists every extracted event when the session vector index is disabled and embedding is enabled.

## Priority
High

## Scope
- **In-Scope**: Make `HybridRetriever.knn_search()` return no neighbors when the vector mode is disabled or the vector capability is missing; add schema-level tests.
- **Out-of-Scope**: Exact-hash dedup and thresholds; `VectorRetriever.knn_search()`, which keeps raising on a missing table; the loop of `on_session_stop()`.
- **Dependencies**: N/A: none

## Background
ADR-008 DD-09 and DD-24: the vector-disabled mode creates `session.sqlite` without `episodic_events_vec`, independently of the embedding setting, and a vector failure never invalidates canonical events or FTS search.

## Problem
`save_event()` skips the vector insert in disabled mode, but `_persist_event_with_embedding()` still calls `_link_canonical_duplicates()` when an embedding exists. `HybridRetriever.knn_search()` delegates to `VectorRetriever.knn_search()` without the mode check that `search()` has, so the query raises `sqlite3.OperationalError` and the remaining events are not persisted.

## Reason for Change
Episodic memory is lost in a supported, non-default configuration.

## Implementation Intent
Let the retriever own the vector-mode decision so both read paths behave alike. The ingestion code needs no change.

## Requirements
- `REQ-001`: `HybridRetriever.knn_search()` returns `[]` without querying when `session_vector_enabled` is false.
- `REQ-002`: It returns `[]` when the query raises a missing-capability `OperationalError` (`_missing_vector_capability()`); every other `OperationalError` propagates.
- `REQ-003`: All extracted events are persisted in vector-disabled mode with embedding enabled.
- `REQ-004`: Duplicate linking in vector-enabled mode is unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/memory/retriever.py` | Modify `HybridRetriever.knn_search()` to apply the mode check and the missing-capability handling. | The ingestion read path queries a table that does not exist. | `REQ-001`, `REQ-002`, `REQ-004` / `AC-2`, `AC-3` | `scripts/agent/memory/retriever.py` `return self._vec.knn_search(embedding, limit, branch, repo)` in `HybridRetriever.knn_search`; `search()` checks `session_vector_enabled` (checked in Step 2) | `tests/agent/memory/test_memory_vec_session.py` | Verified |
| `tests/agent/memory/test_memory_vec_session.py` | Add the vector-disabled ingestion case with several events and the two wrapper error cases. | No test runs ingestion against a vector-disabled schema. | `REQ-001`, `REQ-002`, `REQ-003` / `AC-1`, `AC-2` | `tests/agent/memory/test_memory_vec_session.py` `test_vector_disabled_save_ignores_the_embedding` covers only `save_event` (checked in Step 2) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/memory/ingestion.py` | The only production caller of `knn_search()`; no change is needed, although the issue lists the file. | `REQ-003` |
| `scripts/agent/memory/write_ops.py` | `save_event()` already skips the vector insert in disabled mode. | `REQ-003` |
| `tests/agent/memory/test_memory_retriever.py` | Pins that `VectorRetriever.knn_search()` raises on a missing table. | `REQ-002` |
| `tests/agent/memory/test_memory_layer.py` | Duplicate-linking tests with a mock retriever; no change is needed. | `REQ-004` |
| `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` | DD-09 and DD-24. | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-003`): With a `session_vector_enabled=False` schema, a succeeding embedding client, and a history that yields several events, `on_session_stop()` returns `True` and every event is persisted.
- `AC-2` (`REQ-001`, `REQ-002`): In disabled mode `knn_search()` returns `[]`; with the mode enabled, a missing table returns `[]` and another `OperationalError` propagates.
- `AC-3` (`REQ-004`): The existing ingestion and retriever tests pass unchanged.

## Tests
- `REQ-003`: New case in `tests/agent/memory/test_memory_vec_session.py` using the real schema, store, retriever, and `MemoryIngestionService` with a stub embedding client. It MUST fail before the source change.
- `REQ-001`, `REQ-002`: New wrapper cases in the same module.
- `REQ-004`: Existing cases.

## Documentation Impact
N/A: behavior then matches the degradation documented by ADR-008 DD-24.

## Assumptions
- The ingestion path does not update `last_retrieval_mode` or `fts_fallback_count`; they describe retrieval for the LLM turn.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether CI installs sqlite-vec, without which the test module is skipped. | No CI run inspected | Read the CI log after the push | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/memory/retriever.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/agent/memory/test_memory_vec_session.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
- Path A: two files; no signature change.
- Reuse the existing predicate `_missing_vector_capability()`; do not add a broad `except`.

## Implementation steps
1. **Phase 1: Guard the KNN path**
   - [ ] Add the mode check and the missing-capability handling (`REQ-001`, `REQ-002`, `REQ-004`; `scripts/agent/memory/retriever.py`).
2. **Phase 2: Tests**
   - [ ] Add the ingestion case and the wrapper cases, writing the failing ingestion case first (`REQ-001`, `REQ-002`, `REQ-003`; `tests/agent/memory/test_memory_vec_session.py`).
3. **Phase 3: Verification and deployment hand-off**
   - [ ] Run the Validation plan commands (`REQ-004`; `scripts/agent/memory/retriever.py`).
   - [ ] Hand off deployment to `skills/deploy/SKILL.md` after commit and push; deploying is the user's decision (`REQ-003`; `scripts/agent/memory/retriever.py`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Memory tests | Unit / Integration | `uv run pytest tests/agent/memory/test_memory_vec_session.py tests/agent/memory/test_memory_layer.py tests/agent/memory/test_memory_retriever.py` | All pass | 131 passed |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed lines against master; retriever.py 100% |

## Risks
- **Risk**: A real query error is hidden as "no neighbors". → **Mitigation**: Only the two missing-capability messages are caught; `AC-2` checks that another error propagates.
- **Risk**: The new tests are skipped where sqlite-vec is absent. → **Mitigation**: Confirm the local run reports them as passed, not skipped.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Guard the KNN path | Completed | — | 20261223-102955 |  |
| 2 | Tests | Completed | — | 20261223-102955 |  |
| 3 | Verification and deployment hand-off | Completed | — | — |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-102245_01_scripts_agent_memory_retriever.py.md | 1,3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-003115_memref001_ingestion-vector-disabled-abort.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-012712
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `scripts/agent/memory/retriever.py`, `tests/agent/memory/test_memory_vec_session.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/memory/retriever.py` | 1, 3 | AC-2, AC-3 | `tests/agent/memory/test_memory_vec_session.py` | Explicit in issue |
| REQ-002 | Required Changes | `scripts/agent/memory/retriever.py` | 1, 3 | AC-2, AC-3 | `tests/agent/memory/test_memory_vec_session.py` | Explicit in issue |
| REQ-004 | Acceptance Criteria | `scripts/agent/memory/retriever.py` | 1, 3 | AC-2, AC-3 | `tests/agent/memory/test_memory_vec_session.py` | Explicit in issue |
| REQ-001 | Required Changes | `tests/agent/memory/test_memory_vec_session.py` | 2 | AC-1, AC-2 | `tests/agent/memory/test_memory_vec_session.py` | Explicit in issue |
| REQ-002 | Required Changes | `tests/agent/memory/test_memory_vec_session.py` | 2 | AC-1, AC-2 | `tests/agent/memory/test_memory_vec_session.py` | Explicit in issue |
| REQ-003 | Acceptance Criteria | `tests/agent/memory/test_memory_vec_session.py` | 2 | AC-1, AC-2 | `tests/agent/memory/test_memory_vec_session.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-102245 -->
