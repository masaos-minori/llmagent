## Goal
- Make memory injection exclude current-session events before the result cap, so the injected snippet count reaches `max_episodic` when other-session memories exist, and leave exactly one implementation of the exclusion.

## Priority
Medium

## Scope
- **In-Scope**: `on_user_prompt` passes `session_id` to `HybridRetriever.search`; the post-cap `_exclude_current_session` is deleted (owner decision: the retriever's SQL exclusion is the single implementation); the `search` docstring states that the exclusion applies before `limit`; the injection and retriever tests; the two docs sentences that state who excludes.
- **Out-of-Scope**: `max_episodic` tuning; the budget-trim failure posture; retriever ranking; the snippet security chain (`filter_pii`, `truncate_snippet`, `label_as_past_observation`, `trim_to_budget`); the `session_id=None` behavior; the vector candidate bound.
- **Dependencies**: Aligns to the retrieval-filter boundary recorded as UNK-06 in the landed `amem003` Plan. No open Plan or Issue blocks this work.

## Background
`MemoryInjectionService.on_user_prompt` in `scripts/agent/memory/injection.py` calls `self._retriever.search(query, limit=self._policy.max_episodic, ...)` without `session_id`, then filters the truncated list with `_exclude_current_session`. `HybridRetriever.search` in `scripts/agent/memory/retriever.py` already accepts `session_id` and passes it to the FTS query (`_build_exclusion`) and to `VectorRetriever.knn_search`. `_exclude_current_session` has no test or doc reference. Three statements about the owner disagree: the `amem003` Plan UNK-06 names the retrieval filter, `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` line 164 assigns the skip to memory injection, and `docs/23_agent/agent_11_02_memory-gate-data-model-search.md` line 55 and `docs/23_agent/agent_11_03_memory-module-reference.md` line 73 describe retrieval as excluding.

## Problem
- Current-session rows occupy cap slots before the post-filter, so every turn with recent same-session memory injects fewer snippets than `max_episodic`.
- Two mechanisms implement one behavior and the docs name two owners.

## Reason for Change
The ordering defect is measurable, the correct mechanism already ships and runs only in tests, and the repository states the owner inconsistently.

## Implementation Intent
Injection decides to exclude the current session by passing its `session_id`; the retriever executes the exclusion in SQL before `limit` and is the only implementation. Delete the redundant post-filter and align the docs sentences with that single statement.

## Requirements
- `REQ-001`: `on_user_prompt` passes its `session_id` argument to `HybridRetriever.search`.
- `REQ-002`: `_exclude_current_session` is removed and no post-cap filter remains; the snippet chain after selection is unchanged.
- `REQ-003`: With `max_episodic` current-session hits ranked first, injection still returns up to `max_episodic` snippets from other sessions.
- `REQ-004`: The exclusion applies before `limit` in the retriever: a search with `session_id` and a small `limit` returns other-session rows even when current-session rows match better; this is stated in the `search` docstring, and `session_id=None` adds no clause.
- `REQ-005`: The docs name one statement of ownership: injection requests the exclusion, the retriever applies it in SQL before the cap.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/memory/retriever.py` | Modify the `HybridRetriever.search` docstring to state that `session_id` exclusion applies before `limit`. | The cap semantics for other callers are not stated. | REQ-004; AC-4 | `scripts/agent/memory/retriever.py` `HybridRetriever.search` line 277 (`session_id` forwarded to `self._fts.search` at line 292 and `self._vec.knn_search` at line 308) (checked in Step 2) | `tests/agent/memory/test_memory_retriever.py` | Verified |
| `scripts/agent/memory/injection.py` | Modify `on_user_prompt` to pass `session_id`, delete `_exclude_current_session`, and drop the then-unused names. | The search call at line 191 omits `session_id` and the helper at line 29 filters after truncation. | REQ-001, REQ-002; AC-1, AC-2 | `scripts/agent/memory/injection.py` lines 29-39 `_exclude_current_session`, lines 191-200 `hits = self._retriever.search(...)` then `_exclude_current_session(hits, session_id)` (checked in Step 2) | `tests/agent/memory/test_injection.py` | Verified |
| `tests/agent/memory/test_injection.py` | Modify the retriever double to honor `session_id`, and replace the post-filter exclusion test with a forwarding test and a cap-starvation case. | `_retriever` ignores `**kwargs` and `test_the_current_session_is_still_excluded_before_the_stage_runs` relies on the post-filter. | REQ-001, REQ-003; AC-1, AC-3 | `tests/agent/memory/test_injection.py` `_retriever` line 71 (`side_effect = lambda query, embedding=None, **kwargs: hits`) and the test at line 208 (checked in Step 2) | itself | Verified |
| `tests/agent/memory/test_memory_retriever.py` | Modify `TestCurrentSessionExclusion` to add the cap case: current-session rows that rank first do not consume the `limit`. | No test shows exclusion before `limit`. | REQ-004; AC-4 | `tests/agent/memory/test_memory_retriever.py` `TestCurrentSessionExclusion` line 470 and `_insert` line 107 (checked in Step 2) | itself | Verified |
| `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` | Modify the sentence that says deduplication belongs to memory injection, which skips the current session. | Line 164 names injection as the one that skips; the mechanism is the retriever's SQL exclusion requested by injection. | REQ-005; AC-5 | `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` line 164 (checked in Step 2) | N/A: documentation row | Verified |
| `docs/23_agent/agent_11_03_memory-module-reference.md` | Modify the retrieval-for-injection bullet to say the exclusion applies before the result limit. | Line 73 does not state that it precedes the cap. | REQ-004, REQ-005; AC-5 | `docs/23_agent/agent_11_03_memory-module-reference.md` line 73 (checked in Step 2) | N/A: documentation row | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/memory/models.py` | `EpisodicHit` and `MemorySnippet` shapes used by the helper and the tests. | REQ-002 |
| `docs/23_agent/agent_11_02_memory-gate-data-model-search.md` | Line 55 already states that the current session's events are excluded by retrieval; it stays accurate. | REQ-005 |

## Acceptance Criteria
- AC-1 (REQ-001): The injection test shows `search` called with `session_id` equal to the argument.
- AC-2 (REQ-002): `_exclude_current_session` does not exist in `scripts/`, and `rg _exclude_current_session scripts tests docs` finds nothing.
- AC-3 (REQ-003): With a retriever double that excludes by `session_id` before its limit and three current-session hits ranked first, `on_user_prompt` returns three snippets from other sessions at `max_episodic = 3`.
- AC-4 (REQ-004): A real FTS search with `session_id` and `limit` smaller than the number of matching rows returns `limit` other-session rows although current-session rows match first; the docstring states the order.
- AC-5 (REQ-005): The two docs sentences name the same owner statement and the cap order.
- AC-6 (REQ-002): Existing injection and retriever tests stay green.

## Tests
- `REQ-001`, `REQ-003`: in `tests/agent/memory/test_injection.py`, make the double apply `session_id` before `limit`, assert the forwarded `session_id`, and add the three-of-three starvation case; keep the budget-stage test with the double doing the exclusion.
- `REQ-004`: in `tests/agent/memory/test_memory_retriever.py`, add the cap case next to the existing exclusion tests.
- Targeted pytest on the two modules; no full-suite run.

## Documentation Impact
Update `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` (line 164) and `docs/23_agent/agent_11_03_memory-module-reference.md` (line 73) for REQ-005 and REQ-004, found through the memory layer row of `docs/00_index.md`. `docs/23_agent/agent_11_02_memory-gate-data-model-search.md` line 55 already states the retrieval exclusion and stays unchanged (checked in Step 2).

## Assumptions
- Owner decision for this Plan: delete the post-cap filter and keep the retriever's SQL exclusion as the single implementation; injection owns the decision to request it.
- All retrieval paths reached from `HybridRetriever.search` receive `session_id` (FTS-only, the vector-disabled fallback, the missing-vector fallback, and hybrid), so no path loses the exclusion when the post-filter is deleted.
- Compatible overlap (Step 8b): the memrev002 Plan edits the dedup bullet (line 62) of the memory module reference and this Plan edits the retrieval-exclusion bullet (line 73); the edits touch different bullets and do not contradict each other.
- The FTS query applies the exclusion in its WHERE clause before the final `hits[:limit]`, and the vector query applies it in its join filter with a doubling bound until `limit` rows are found (checked in Step 3).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the real hybrid (FTS plus vec0) path also reaches the cap, not only FTS. | No real-database hybrid test with current-session rows exists in the files inspected. | Implementation phase: run the vec-session module if `/opt/llm/sqlite-vec/vec0.so` exists; otherwise report the check as not run. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/memory/retriever.py` | Modify | Low: docstring only | 7 | High (96% single author) | not applicable (rsynced) |
| `scripts/agent/memory/injection.py` | Modify | Medium: one caller, changes the injected set | 6 | High (93% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_injection.py` | Modify | Low: test only | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_memory_retriever.py` | Modify | Low: test only | 6 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` | Modify | Low: documentation | 9 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_11_03_memory-module-reference.md` | Modify | Low: documentation | 8 | High (100% single author) | not applicable (rsynced) |

## Design
- Path B (6 rows). `lint-imports` shows 10 contracts kept. The change removes a use of `Sequence` for the helper only; `Sequence` stays in use at lines 53 and 149 of `injection.py`, so the import stays.
- Dependency graph: `_exclude_current_session` has one caller (`on_user_prompt`) and no test or doc reference (`rg` over `scripts`, `tests`, `docs`). `HybridRetriever.search` has one production caller (`on_user_prompt`), so a changed docstring has no behavioral blast radius. No persisted schema, public API, or shared constant changes, so the consumer scan is not required.
- Alternative rejected: keep the helper as a labeled defense-in-depth net; the owner chose deletion, and every path already receives `session_id`.
- Predictable fallout: `injection.py` and `retriever.py` are far below the 32768 B gate; no covered instruction file, pinned count, tool inventory, or generated block changes.
- Historical churn (30 days): `retriever.py` 7, `test_memory_retriever.py` 6, `injection.py` 6, `test_injection.py` 3.
- diff-cover baseline: not run; the tree is clean against `master`, so there are no changed lines; the 90% threshold of `rules/toolchain.md` section 7 applies at implementation.

## Implementation steps
1. **Phase 1: Core logic**
   - [ ] State the exclusion-before-limit contract in the `search` docstring (`REQ-004`; `scripts/agent/memory/retriever.py`).
   - [ ] Pass `session_id`, delete `_exclude_current_session`, and update the `on_user_prompt` docstring (`REQ-001`, `REQ-002`; `scripts/agent/memory/injection.py`).
2. **Phase 2: Tests**
   - [ ] Update the retriever double, replace the post-filter test, and add the starvation case (`REQ-001`, `REQ-003`; `tests/agent/memory/test_injection.py`).
   - [ ] Add the cap case (`REQ-004`; `tests/agent/memory/test_memory_retriever.py`).
3. **Phase 3: Documentation, deployment, and verification**
   - [ ] Align the owner sentence (`REQ-005`; `docs/23_agent/agent_04_01_state-and-persistence-state-model.md`).
   - [ ] State the cap order in the bullet (`REQ-004`, `REQ-005`; `docs/23_agent/agent_11_03_memory-module-reference.md`).
   - [ ] Run the two test modules and `uv run python tools/run_validation_gates.py` (`REQ-002`; `scripts/agent/memory/injection.py`).
   - [ ] Hand off to `skills/deploy/SKILL.md` after the change is committed and pushed; deploying is the user's decision (`REQ-001`; `scripts/agent/memory/injection.py`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/memory/injection.py` | Unit | `uv run pytest tests/agent/memory/test_injection.py` | Forwarding and starvation cases pass. |
| `scripts/agent/memory/retriever.py` | Integration (in-memory FTS) | `uv run pytest tests/agent/memory/test_memory_retriever.py` | Cap case passes; existing cases pass. |
| The two docs | Documentation gates | `uv run python tools/run_validation_gates.py` | The selected docs checkers pass. |
| Changed `scripts/` lines | Coverage | `uv run python tools/run_validation_gates.py --full --only pytest,diff-cover` | diff-cover at or above 90% on changed lines. |

## Risks
- **Risk**: A retrieval path loses the exclusion once the post-filter is gone. → **Mitigation**: Step 3 confirmed that every branch of `HybridRetriever.search` forwards `session_id`; AC-4 covers the FTS path and UNK-01 records the real-hybrid check.
- **Risk**: The vector path applies filters after its KNN bound and may return fewer rows than `limit`. → **Mitigation**: The existing doubling bound is unchanged and out of scope; the docstring documents it.
- **Risk**: Tests that relied on the post-filter fail. → **Mitigation**: Only `test_the_current_session_is_still_excluded_before_the_stage_runs` relies on it (Step 2) and the test row replaces it.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Core logic: exclusion contract in `search`, `session_id` forwarded, helper deleted | Completed | — | 20261221-154137 |  |
| 2 | Tests: injection double and cases, retriever cap case | Completed | — | 20261221-154137 |  |
| 3 | Documentation, deployment, and verification | Completed | — | 20261221-154137 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261221-101543_01_scripts_agent_memory_retriever.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261221-101543_02_scripts_agent_memory_injection.py.md | 1,3 | Procedure | Completed | — | — |
| implementations/20261221-101543_05_docs_23_agent_agent_04_01_state-and-persistence-state-model.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261221-101543_06_docs_23_agent_agent_11_03_memory-module-reference.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261221-022834_memrev003_injection-exclusion-after-cap.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261221-094313
- **Evidence revision**: 9f687a55ed489b2de5dddf1718ef1e8cead41e42
- **Related target files**: `scripts/agent/memory/retriever.py`, `scripts/agent/memory/injection.py`, `tests/agent/memory/test_injection.py`, `tests/agent/memory/test_memory_retriever.py`, `docs/23_agent/agent_04_01_state-and-persistence-state-model.md`, `docs/23_agent/agent_11_03_memory-module-reference.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-004 | Constraints (cap semantics stated for other callers) | `scripts/agent/memory/retriever.py` | 1 | AC-4 | `tests/agent/memory/test_memory_retriever.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes 1; Implementation Intent | `scripts/agent/memory/injection.py` | 1, 3 | AC-1, AC-2 | `tests/agent/memory/test_injection.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes 2 (redundant mechanism deleted, owner decision) | `scripts/agent/memory/injection.py` | 1, 3 | AC-1, AC-2 | `tests/agent/memory/test_injection.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes 1; Implementation Intent | `tests/agent/memory/test_injection.py` | 2 | AC-1, AC-3 | `tests/agent/memory/test_injection.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes 3; Acceptance Criteria 1 | `tests/agent/memory/test_injection.py` | 2 | AC-1, AC-3 | `tests/agent/memory/test_injection.py` | Confirmed by repository evidence |
| REQ-004 | Constraints (cap semantics stated for other callers) | `tests/agent/memory/test_memory_retriever.py` | 2 | AC-4 | `tests/agent/memory/test_memory_retriever.py` | Confirmed by repository evidence |
| REQ-005 | Required Changes 2; Documentation Impact; Acceptance Criteria 2 | `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` | 3 | AC-5 | N/A | Confirmed by repository evidence |
| REQ-004 | Constraints (cap semantics stated for other callers) | `docs/23_agent/agent_11_03_memory-module-reference.md` | 3 | AC-5 | N/A | Confirmed by repository evidence |
| REQ-005 | Required Changes 2; Documentation Impact; Acceptance Criteria 2 | `docs/23_agent/agent_11_03_memory-module-reference.md` | 3 | AC-5 | N/A | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261221-101543 -->
