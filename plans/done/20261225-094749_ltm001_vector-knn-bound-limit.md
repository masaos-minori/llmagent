## Goal
- Scoped memory vector search returns the in-scope nearest events at any vector count, without ever asking sqlite-vec for more than 4096 neighbours.

## Priority
High

## Scope
- **In-Scope**: the KNN statement of `VectorRetriever.knn_search`; regression tests; the retrieval description.
- **Out-of-Scope**: ranking and scoring, the FTS path, schema changes, and the sqlite-vec build.
- **Dependencies**: The r2mem001 refactor named by the Issue is in HEAD, so no ordering applies.

## Background
Filed from a review at `fb87250b3`; the code is unchanged at the current HEAD. Corrections found by reproduction on a temporary database with the installed extension (v0.1.10-alpha.4):

- The limit is exactly 4096 (`k value in knn query too large`).
- The failure starts earlier than the Issue states. The bound starts at 50 and doubles, so the step after 3200 is 6400: any store with more than 3200 vectors fails when fewer than `limit` rows are in scope. With 3303 vectors and 3 in-scope rows the search raised.
- The Issue's open question is answered: the ingestion duplicate search shares the loop (`HybridRetriever.knn_search`). Its error is not caught by `_link_canonical_duplicates`, so it also aborts the rest of that extraction run.

## Problem
In a new repository or branch, once the store holds a few thousand vectors, every turn's memory injection fails and extraction stops after the first saved event.

## Reason for Change
The failure appears only after long use and then persists.

## Implementation Intent
Filter before the KNN scan: pass the scope as an `event_id IN (...)` constraint of the `vec0` query, and clamp `k` to 4096.

## Requirements
- `REQ-001`: `knn_search` MUST NOT request more than 4096 neighbours, whatever `limit` or the vector count is.
- `REQ-002`: `knn_search` MUST return the nearest in-scope events (repository, branch, current-session exclusion) regardless of how many nearer out-of-scope vectors exist.
- `REQ-003`: when `limit` exceeds 4096 the result is truncated to 4096 and a warning MUST be logged.
- `REQ-004`: the retrieval documentation MUST describe the pre-filtered search and the cap.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/memory/retriever.py` | Modify `VectorRetriever.knn_search`: one statement with the scope as an `event_id IN` pre-filter inside the `vec0` query, `k` clamped by a module constant, and the doubling loop and row count removed. | The doubling loop passes values above 4096. | `REQ-001`, `REQ-002`, `REQ-003` / `AC-1`, `AC-2`, `AC-3` | `scripts/agent/memory/retriever.py` `bound *= 2` and `bound >= row_count` in `knn_search`; reproduced with 3303 vectors (checked in Step 2) | `tests/agent/memory/test_memory_vec_session.py`, `tests/agent/memory/test_memory_retriever.py` | Verified |
| `tests/agent/memory/test_memory_vec_session.py` | Modify: add the above-3200-vectors case and the in-scope and exclusion cases; restate the docstring of the widening test. | No test stores enough vectors, and one docstring describes the removed loop. | `REQ-001`, `REQ-002` / `AC-1`, `AC-2` | `tests/agent/memory/test_memory_vec_session.py` `test_knn_widens_the_bound_to_fill_in_scope_hits` (checked in Step 3) | itself | Verified |
| `tests/agent/memory/test_memory_retriever.py` | Modify: add extension-free cases that record the bound and the clamp warning. | The extension tests are skipped where `vec0.so` is absent, so CI would not pin the cap. | `REQ-001`, `REQ-003` / `AC-1`, `AC-3` | `tests/agent/memory/test_memory_vec_session.py` `skipif` on `_VEC_SO`; `tests/agent/memory/test_memory_retriever.py` `_FakeSQLiteHelper` (checked in Step 3) | itself | Verified |
| `docs/23_agent/agent_11_02_memory-gate-data-model-search.md` | Modify the KNN section: scope is filtered before the neighbour search, and `k` is capped. | It does not describe how scope and the neighbour limit interact. | `REQ-004` / `AC-4` | `docs/23_agent/agent_11_02_memory-gate-data-model-search.md:75` `### KNN` (checked in Step 3) | `N/A: documentation gates` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/memory/ingestion.py` | Second caller through `HybridRetriever.knn_search`; unchanged. | `REQ-002` |
| `scripts/db/schema_sql.py` | `episodic_events_vec` declaration; unchanged. | `REQ-002` |
| `deploy/build_sqlite_vec.sh` | Builds the extension; the pre-filter needs a version that supports `IN` on the primary key. | `REQ-002` |
| `scripts/agent/conversation_state_manager.py` | Contains the injection failure that hides this error from the turn. | `REQ-002` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): with more than 3200 vectors and fewer in-scope rows than `limit`, both `HybridRetriever.search` and `HybridRetriever.knn_search` return without error.
- `AC-2` (`REQ-002`): the returned ids equal the nearest in-scope events by exact distance, including when all nearer vectors are out of scope; current-session events are excluded.
- `AC-3` (`REQ-003`): `limit=5000` runs with `k = 4096` and logs a warning.
- `AC-4` (`REQ-004`): the page describes the behaviour and the documentation gates pass.

## Tests
- `tests/agent/memory/test_memory_vec_session.py` (`REQ-001`, `REQ-002`): 3300 out-of-scope and 3 in-scope vectors; no in-scope row; excluded session; rows without a session kept.
- `tests/agent/memory/test_memory_retriever.py` (`REQ-001`, `REQ-003`): the bound passed to the statement for `limit` of 5, 50 and 5000.

## Documentation Impact
Update the KNN section of the memory search page (`REQ-004`).

## Assumptions
- Decision D-1 (what is returned beyond the bound): scope is applied before the neighbour search, so scoped hits are never beyond it and results are not partial. Rejected: capping the loop at 4096 (silently returns too few rows, which is the Issue's degraded case); an exact-distance fallback query (measured 7.2 s for 9000 in-scope rows against 0.13 s for the pre-filter); partition or metadata columns on `vec0` (schema change that refuses every existing database).
- Decision D-2 (logging): the Issue's criterion that a partial result is logged applies only to the clamp of `limit`, because no other partial result remains.
- The deployed extension is built from the same script as the installed one. The regression test fails visibly on a build without the pre-filter.- Adversarial verification (2026-12-25): no counter-evidence; the target code is unchanged apart from the sess005 index.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| — | None | — | — | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/memory/retriever.py` | Modify | Medium: injection and ingestion duplicate search | N/A | N/A | not applicable (rsynced) |
| `tests/agent/memory/test_memory_vec_session.py` | Modify | Low: test only | N/A | N/A | not applicable (rsynced) |
| `tests/agent/memory/test_memory_retriever.py` | Modify | Low: test only | N/A | N/A | not applicable (rsynced) |
| `docs/23_agent/agent_11_02_memory-gate-data-model-search.md` | Modify | Low: documentation | N/A | N/A | not applicable (rsynced) |

## Design
Path B: four files.

The scope clauses move into a subquery of the `vec0` statement:

`embedding MATCH ? AND k = ? AND event_id IN (SELECT m.event_id FROM episodic_events m WHERE <repository> <branch> <session exclusion>)`

The outer join and ordering stay. `_build_query_params` keeps its contract for the FTS path; the KNN caller reorders the parameters.

Verification (temporary database, 9000 vectors of 1024 dimensions, prototype on a scratch copy):
- Ids equal an exact `vec_distance_L2` ranking for 9000, 10, 3 and 0 in-scope rows.
- Time per call: 0.13 s with 8990 in-scope rows, under 0.02 s otherwise.
- The memory test package passed (360 tests).

Persisted-schema checklist: no DDL change. Consumer scan: `knn_search` is called by `HybridRetriever` only, which `ingestion.py` and `injection.py` use; signatures are unchanged.

## Implementation steps
1. **Phase 1: Retriever**
   - [ ] Rewrite the query in `scripts/agent/memory/retriever.py` (`REQ-001`, `REQ-002`, `REQ-003`).
2. **Phase 2: Tests**
   - [ ] Update `tests/agent/memory/test_memory_vec_session.py` and `tests/agent/memory/test_memory_retriever.py` (`REQ-001`..`REQ-003`). Run the new extension case before the source change to confirm it fails.
3. **Phase 3: Documentation**
   - [ ] Update `docs/23_agent/agent_11_02_memory-gate-data-model-search.md` (`REQ-004`).
4. **Phase 4: Verification and hand-off**
   - [ ] Run the validation plan.
   - [ ] Hand off deployment to `skills/deploy/SKILL.md` after commit and push; deploying is the user's decision.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `tests/agent/memory/test_memory_vec_session.py` | Integration (temporary database, real extension) | `uv run pytest tests/agent/memory/test_memory_vec_session.py` | pass; the large-store case fails before the change | Failure reproduced by script |
| `tests/agent/memory/test_memory_retriever.py` | Unit | `uv run pytest tests/agent/memory` | pass | 360 passed |
| `scripts/agent/memory/` | Static | `uv run ruff check scripts tests && uv run mypy scripts && uv run lint-imports` | clean | Not run: no source change at plan time |
| docs | Gates | `uv run python tools/run_validation_gates.py` | pass | Not run: no doc change at plan time |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | changed lines at least 90% | No `scripts/` diff at plan time |

## Risks
- **Risk**: an older `vec0` build ignores or rejects the `IN` constraint. → **Mitigation**: the extension test pins scoped results; `deploy/build_sqlite_vec.sh` builds current sources.
- **Risk**: a very large in-scope set makes the `IN` list expensive. → **Mitigation**: measured 0.13 s at 8990 rows; retention bounds growth.
- **Risk**: the extension tests are skipped in CI. → **Mitigation**: the extension-free cases pin the cap, and the implementer runs the extension tests on a host that has `vec0.so`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Retriever | In Progress | — | — |  |
| 2 | Tests | In Progress | — | — |  |
| 3 | Documentation | In Progress | — | — |  |
| 4 | Verification and hand-off | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-123242_01_scripts_agent_memory_retriever.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261225-123242_04_docs_23_agent_agent_11_02_memory-gate-data-model-search.md.md | 3 | Procedure | Pending | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-211813_ltm001_vector-knn-bound-limit.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-094749
- **Evidence revision**: 76528f25faaa4ff17f49453053cbcb788ef21336
- **Related target files**: `scripts/agent/memory/retriever.py`, `tests/agent/memory/test_memory_vec_session.py`, `tests/agent/memory/test_memory_retriever.py`, `docs/23_agent/agent_11_02_memory-gate-data-model-search.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/memory/retriever.py` | 1 | AC-1, AC-2, AC-3 | `tests/agent/memory/test_memory_vec_session.py`, `tests/agent/memory/test_memory_retriever.py` | Explicit in issue |
| REQ-002 | Required Changes | `scripts/agent/memory/retriever.py` | 1 | AC-1, AC-2, AC-3 | `tests/agent/memory/test_memory_vec_session.py`, `tests/agent/memory/test_memory_retriever.py` | Derived from confirmed evidence |
| REQ-003 | Acceptance Criteria | `scripts/agent/memory/retriever.py` | 1 | AC-1, AC-2, AC-3 | `tests/agent/memory/test_memory_vec_session.py`, `tests/agent/memory/test_memory_retriever.py` | Explicit in issue |
| REQ-001 | Required Changes | `tests/agent/memory/test_memory_vec_session.py` | 2 | AC-1, AC-2 | `tests/agent/memory/test_memory_vec_session.py` | Explicit in issue |
| REQ-002 | Required Changes | `tests/agent/memory/test_memory_vec_session.py` | 2 | AC-1, AC-2 | `tests/agent/memory/test_memory_vec_session.py` | Derived from confirmed evidence |
| REQ-001 | Required Changes | `tests/agent/memory/test_memory_retriever.py` | 2 | AC-1, AC-3 | `tests/agent/memory/test_memory_retriever.py` | Explicit in issue |
| REQ-003 | Acceptance Criteria | `tests/agent/memory/test_memory_retriever.py` | 2 | AC-1, AC-3 | `tests/agent/memory/test_memory_retriever.py` | Explicit in issue |
| REQ-004 | Documentation Impact | `docs/23_agent/agent_11_02_memory-gate-data-model-search.md` | 3 | AC-4 | `tools/run_validation_gates.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-123242 -->
