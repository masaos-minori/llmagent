## Goal
- Give `HybridRetriever.search` one FTS-only exit and compose KNN parameters without index rearrangement.

## Priority
Low

## Scope
- **In-Scope**: The fallback helper, the `_build_query_params` contract, the stale comment.
- **Out-of-Scope**: Ranking, RRF, scope rules, `last_retrieval_mode`.
- **Dependencies**: N/A: none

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
`_fts_only(hits)` records the mode and counter and returns the hits; log calls stay at their sites. `_build_query_params(repo, session_id, extra_repos)` returns scope parameters and the two clauses.

## Requirements
- `REQ-001`: All four fallback paths record the FTS-only result through one private method.
- `REQ-002`: `_build_query_params` returns only repository and session parameters; each caller composes its own tuple with the same bind order.
- `REQ-003`: The comment above `_build_exclusion` no longer mentions a branch filter.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/memory/retriever.py` | Modify `HybridRetriever.search`, `_build_query_params`, and both callers. | Four copied fallback blocks and index-based reordering. | `REQ-001`, `REQ-002`, `REQ-003` | `scripts/agent/memory/retriever.py` `search`, `knn_search` `query_params` (checked in Step 2) | `tests/agent/memory/test_memory_retriever.py` | Verified |
| `tests/agent/memory/test_memory_retriever.py` | Modify the two `_build_query_params` tests. | They assert the old parameter list. | `REQ-002` | `TestQueryBuilder.test_param_order_matches_clause_order` (checked in Step 2) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tests/agent/memory/test_memory_layer.py` | Fallback counter and mode coverage | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `fts_fallback_count += 1` appears once.
- `AC-2` (`REQ-002`): `knn_search` has no `params[` indexing and `tests/agent/memory` passes with only helper tests changed.
- `AC-3` (`REQ-003`): `rg -n 'branch filter' scripts/agent/memory/retriever.py` finds nothing.

## Tests
Update the helper tests to the scope-only list (`REQ-002`); existing search tests cover the fallback paths (`REQ-001`).

## Documentation Impact
N/A: private structure only.

## Assumptions
- Both SQL statements keep their placeholder order.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/memory/retriever.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/agent/memory/test_memory_retriever.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
Path A. `_fts_only(hits)` records the mode and counter and returns the hits; log calls stay at their sites. `_build_query_params(repo, session_id, extra_repos)` returns scope parameters and the two clauses. No module boundary, schema, or configuration changes.

## Implementation steps
1. **Phase 1: Unify the FTS-only exit and the query parameters**
   - [ ] Add `_fts_only`, use it in the four fallback paths, narrow `_build_query_params`, and fix the comment (`REQ-001`, `REQ-002`, `REQ-003`; `scripts/agent/memory/retriever.py`)
   - [ ] Update the helper tests (`REQ-002`; `tests/agent/memory/test_memory_retriever.py`)
   - [ ] Run `uv run pytest tests/agent/memory` (`REQ-001`; `tests/agent/memory/test_memory_retriever.py`)
   - [ ] Hand off deployment to `skills/deploy/SKILL.md`; the user decides after commit and push (`REQ-001`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `scripts/agent/memory/retriever.py` | Unit | `uv run pytest tests/agent/memory` | All pass | Pass; `diff-cover` baseline: vacuous (branch is `master`, no diff at plan time) |

## Risks
- **Risk**: A composed tuple changes the bind order. → **Mitigation**: FTS: query, scope, limit. KNN: blob, k, scope. Existing retrieval tests run both statements.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Unify the FTS-only exit and the query parameters | Completed | — | 20261225-180545 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-175919_01_scripts_agent_memory_retriever.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-175919_02_tests_agent_memory_test_memory_retriever.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-164714_memfts001_give-hybridretriever-search-one.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-175717
- **Evidence revision**: aba1018d777e735984d4246f5cefd4701e4001a9
- **Related target files**: `scripts/agent/memory/retriever.py`, `tests/agent/memory/test_memory_retriever.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes 1 | `scripts/agent/memory/retriever.py` | 1 | AC-1 | `tests/agent/memory/test_memory_retriever.py` | Explicit in issue |
| REQ-002 | Required Changes 2 | `scripts/agent/memory/retriever.py` | 1 | AC-2 | `tests/agent/memory/test_memory_retriever.py` | Explicit in issue |
| REQ-003 | Required Changes 3 | `scripts/agent/memory/retriever.py` | 1 | AC-3 | `tests/agent/memory/test_memory_retriever.py` | Explicit in issue |
| REQ-002 | Required Changes 2 | `tests/agent/memory/test_memory_retriever.py` | 1 | AC-2 | `tests/agent/memory/test_memory_retriever.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-175919 -->
