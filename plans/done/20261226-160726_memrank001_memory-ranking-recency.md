## Goal
- Keep relevance the main ranking signal in both retrieval paths, drop weak full-text matches, and show the state of a recalled failure.

## Priority
Medium

## Scope
- **In-Scope**: The weight of the event factors, a relative floor on full-text hits, and the failure state in the snippet label.
- **Out-of-Scope**: Automatic detection of contradicting memories; a change of the token budget or the recall scope; a configuration key for the weights.
- **Dependencies**: Depends on the provenance label of the poisoning Plan, which already carries date, type, and role.
  - **Depends on**: plans/20261226-160458_mempoison001_memory-poisoning-removal.md | phase all | the state is added to its label, which covers the date and newer-line rules

## Background
`docs/23_agent/agent_11_02_memory-gate-data-model-search.md` defines the ranking and the snippet content.

## Problem
- Confirmed by calculation: in hybrid mode `HybridRetriever.search` in `scripts/agent/memory/retriever.py` multiplies each RRF score by up to 1.70 (`event_factors` in `scripts/agent/memory/scoring.py`, maximum factor sum 0.70). With k=60, adjacent ranks differ by about 1.6 percent and rank 1 and rank 30 by about 48 percent, so a rank-30 row with full boosts overtakes a rank-1 row without them.
- Confirmed by reading code: the FTS-only path adds the same factors (up to 0.70) to the negated BM25 rank, so the effect depends on the size of the BM25 gap. The FTS query joins all terms with `OR` and has no relevance floor.
- Confirmed by reading code: `_build_snippets_from_hits` in `scripts/agent/memory/injection.py` puts only the labelled text and the score in the snippet, so two contradicting decisions are indistinguishable.

## Reason for Change
Found by a review of session and long-term memory handling on 2026-12-26 (commit 8cc85d860). The behavior affects data integrity, security, or correctness of what the agent remembers and sends to the model.

## Implementation Intent
Scale the summed factors to at most a 5 percent multiplicative boost, apply it the same way in both paths, and drop full-text hits far weaker than the best one.

## Requirements
- `REQ-001`: The combined boost of all event factors MUST be at most 5 percent and MUST multiply the relevance score in both the full-text-only and the hybrid path.
- `REQ-002`: The full-text search MUST drop hits whose relevance is below 0.2 of the best hit of the same query.
- `REQ-003`: The label of a recalled `failure` MUST state whether it is unresolved or resolved.
- `REQ-004`: The retrieval document MUST describe the ranking, the floor, and that contradicting memories are told apart only by date.

## Implementation Target Files
**Freeze status**: Frozen
**Task path**: B

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/memory/scoring.py` | Modify `event_factors` and `score` to the bounded multiplicative form. | Boosts outweigh relevance. | REQ-001 | `event_factors`, `score` (checked in Step 2) | `tests/agent/memory/test_memory_retriever.py` | Verified |
| `scripts/agent/memory/retriever.py` | Modify the full-text search to apply the relative floor. | Any one matching token is returned. | REQ-002 | `search` of the full-text retriever (checked in Step 2) | `tests/agent/memory/test_memory_retriever.py` | Verified |
| `scripts/agent/memory/snippet_filter.py` | Modify the label helper to accept a state. | The label has no state. | REQ-003 | `label_as_past_observation` (checked in Step 3) | `tests/agent/memory/test_snippet_filter.py` | Verified |
| `scripts/agent/memory/injection.py` | Modify `_build_snippets_from_hits` to pass the failure state. | The hit carries the state. | REQ-003 | `_build_snippets_from_hits` (checked in Step 3) | `tests/agent/memory/test_injection.py` | Verified |
| `tests/agent/memory/test_memory_retriever.py` | Modify: ranking and floor tests. | New behavior. | REQ-001, REQ-002 | Retriever tests (checked in Step 3) | itself | Verified |
| `tests/agent/memory/test_snippet_filter.py` | Modify: state label tests. | New behavior. | REQ-003 | Label tests (checked in Step 3) | itself | Verified |
| `tests/agent/memory/test_injection.py` | Modify: snippet state tests. | New behavior. | REQ-003 | Snippet tests (checked in Step 3) | itself | Verified |
| `docs/23_agent/agent_11_02_memory-gate-data-model-search.md` | Modify the retrieval and ranking text. | Behavior changes. | REQ-004 | Retrieval sections (checked in Step 3) | N/A: documentation only | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/memory/mapper.py` | `superseded_condition` already hides older duplicates. | REQ-004 |
| `tests/agent/memory/test_regression_memory_branch.py` | Branch and repository ordering must not regress. | REQ-001 |
| `tests/agent/memory/test_memory_layer.py` | Layer behavior must not regress. | REQ-002 |

## Acceptance Criteria
- `AC-1` (REQ-001): A row with clearly higher relevance stays ahead of a weaker row that has every boost, in both paths.
- `AC-2` (REQ-002): A hit far below the best hit is not returned; a lone hit is returned.
- `AC-3` (REQ-003): A recalled failure shows its state.
- `AC-4` (REQ-004): The document describes the behavior and the remaining limit.

## Tests
- REQ-001: maximum boost value; relevance versus full boost in full-text and hybrid paths; equal relevance ordered by factors.
- REQ-002: ratio boundary, single hit, zero best score.
- REQ-003: unresolved and resolved failure; other types show none.
- REQ-004: documentation gates.

## Documentation Impact
The retrieval document (REQ-004).

## Assumptions
- `-bm25` is positive for a match, so a ratio to the best hit is meaningful.
- Compatible overlap with the open mypy-cleanup Plans (tmagent001): they make type-only edits to shared test files; new test code of this Plan is written mypy-clean, and whichever lands second rebases.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Owner decision taken (recommended option): 5 percent maximum boost and a 0.2 floor ratio, as constants. | No production ranking was measured | Tune after observing real recalls | False |
| UNK-02 | Owner decision taken (recommended option): no automatic contradiction handling; the date and the prefer-newer framing cover it. | N/A: decided | N/A: decided | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/memory/scoring.py` | Modify | Medium: recall order | 8 | High (100% single author) | not applicable (not deployed) |
| `scripts/agent/memory/retriever.py` | Modify | Medium: recall set | 19 | High (97% single author) | not applicable (not deployed) |
| `scripts/agent/memory/snippet_filter.py` | Modify | Low | 3 | High (100% single author) | not applicable (not deployed) |
| `scripts/agent/memory/injection.py` | Modify | Low | 12 | High (94% single author) | not applicable (not deployed) |
| `tests/agent/memory/test_memory_retriever.py` | Modify | Low | 19 | High (100% single author) | not applicable (not deployed) |
| `tests/agent/memory/test_snippet_filter.py` | Modify | Low | 2 | High (100% single author) | not applicable (not deployed) |
| `tests/agent/memory/test_injection.py` | Modify | Low | 9 | High (100% single author) | not applicable (not deployed) |
| `docs/23_agent/agent_11_02_memory-gate-data-model-search.md` | Modify | Low | 11 | High (100% single author) | not applicable (not deployed) |

## Design
Each raw factor keeps its relative size and is multiplied by `0.05 / 0.70`, where 0.70 is the sum of the maxima. Both paths compute `relevance * (1 + boost)`, with relevance `-bm25` (full-text) or the fused rank score (hybrid). Adjacent fused ranks differ by about 1.6 percent, so boosts can only reorder close neighbors.

The floor applies to the full-text candidate list only, before fusion. A lone weak hit still passes.

Consumer scan: `score` and `event_factors` are imported by `retriever.py` and tests. Tests that assert absolute scores must be updated. Module size: all below 32768 B.

## Implementation steps
1. **Phase 1: Ranking and label**
   - [ ] Scale the factors (REQ-001; `scripts/agent/memory/scoring.py`)
   - [ ] Add the floor (REQ-002; `scripts/agent/memory/retriever.py`)
   - [ ] Accept a state in the label (REQ-003; `scripts/agent/memory/snippet_filter.py`)
   - [ ] Pass the failure state (REQ-003; `scripts/agent/memory/injection.py`)
2. **Phase 2: Tests and documentation**
   - [ ] Add ranking and floor tests (REQ-001, REQ-002; `tests/agent/memory/test_memory_retriever.py`)
   - [ ] Add label tests (REQ-003; `tests/agent/memory/test_snippet_filter.py`)
   - [ ] Add snippet tests (REQ-003; `tests/agent/memory/test_injection.py`)
   - [ ] Update the retrieval text (REQ-004; `docs/23_agent/agent_11_02_memory-gate-data-model-search.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Memory | Unit | `uv run pytest tests/agent/memory` | All pass | Passed within the 1524-test baseline run at 20d0bf433 |
| Docs | Documentation check | `uv run python tools/run_validation_gates.py` | All pass | Not run at plan time: unchanged |
| Changed lines | Coverage | `rules/toolchain.md` section 7 (`diff-cover`) | At least 90 percent | N/A: no `scripts/` diff at plan time |

## Risks
- **Risk**: Recency now matters too little for equally relevant memories. → **Mitigation**: Factors still order equal relevance.
- **Risk**: The floor removes a useful weak hit. → **Mitigation**: The ratio is low and a lone hit passes.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Ranking and label | Completed | — | 20261226-190607 |  |
| 2 | Tests and documentation | Completed | — | 20261226-190607 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261226-190520_01_scripts_agent_memory_scoring.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-190520_02_scripts_agent_memory_retriever.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-190520_03_scripts_agent_memory_snippet_filter.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-190520_04_scripts_agent_memory_injection.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-190520_05_tests_agent_memory_test_memory_retriever.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-190520_06_tests_agent_memory_test_snippet_filter.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-190520_07_tests_agent_memory_test_injection.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-190520_08_docs_23_agent_agent_11_02_memory-gate-data-model-search.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261226-152537_memrank001_memory-ranking-recency.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261226-160726
- **Evidence revision**: 20d0bf433a493b65346d37cac55d99024dd088b8
- **Related target files**: `scripts/agent/memory/scoring.py`, `scripts/agent/memory/retriever.py`, `scripts/agent/memory/snippet_filter.py`, `scripts/agent/memory/injection.py`, `tests/agent/memory/test_memory_retriever.py`, `tests/agent/memory/test_snippet_filter.py`, `tests/agent/memory/test_injection.py`, `docs/23_agent/agent_11_02_memory-gate-data-model-search.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Problem, first item; Required Changes | `scripts/agent/memory/scoring.py` | 1 | AC-1 | `tests/agent/memory/test_memory_retriever.py` | Confirmed by repository evidence |
| REQ-002 | Problem, second item | `scripts/agent/memory/retriever.py` | 1 | AC-2 | `tests/agent/memory/test_memory_retriever.py` | Derived from confirmed evidence |
| REQ-003 | Required Changes, third item | `scripts/agent/memory/snippet_filter.py` | 1 | AC-3 | `tests/agent/memory/test_snippet_filter.py` | Explicit in issue |
| REQ-003 | Required Changes, third item | `scripts/agent/memory/injection.py` | 1 | AC-3 | `tests/agent/memory/test_injection.py` | Explicit in issue |
| REQ-001 | Problem, first item; Required Changes | `tests/agent/memory/test_memory_retriever.py` | 2 | AC-1 | `tests/agent/memory/test_memory_retriever.py` | Confirmed by repository evidence |
| REQ-002 | Problem, second item | `tests/agent/memory/test_memory_retriever.py` | 2 | AC-2 | `tests/agent/memory/test_memory_retriever.py` | Derived from confirmed evidence |
| REQ-003 | Required Changes, third item | `tests/agent/memory/test_snippet_filter.py` | 2 | AC-3 | `tests/agent/memory/test_snippet_filter.py` | Explicit in issue |
| REQ-003 | Required Changes, third item | `tests/agent/memory/test_injection.py` | 2 | AC-3 | `tests/agent/memory/test_injection.py` | Explicit in issue |
| REQ-004 | Documentation Impact | `docs/23_agent/agent_11_02_memory-gate-data-model-search.md` | 2 | AC-4 | Documentation gates | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261226-190520 -->
