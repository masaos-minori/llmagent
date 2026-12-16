## Goal

- Add one seam-guard test to `TestSearchStage` in `tests/rag/test_rag_stages.py` that patches `rag.llm_client.get_embedding` and asserts `SearchStage.run` resolves and calls it (`await_count >= 1`), pinning the call-time resolution the seq 01 comment names (REQ-005).

## Scope

**Release unit**: pinned seam and typed hand-off

## Assumptions

- Verified at HEAD 146f02001: `uv run pytest tests/rag/test_rag_stages.py -q --collect-only` reports 76 collected; `TestSearchStage` starts at `:71`; `test_run_success` is at `:96` and patches `("rag.llm_client.get_embedding", new_callable=AsyncMock)` plus `patch("rag.stages.search.RagRepository")` - the shape the new test follows; `rg -c` counts are 21 (`"rag.llm_client.get_embedding"`), 17 (`"rag.stages.search.RagRepository"`), 3 (`"rag.stages.search.logger"`).
- The guard patches the source namespace, not `rag.stages.search.get_embedding`: under Option A that name does not exist at module level, and the recorded Option C probe (11 loud failures after a module-level move) is the demonstration the mechanism is real (Plan Design decision 4, Risks).
- `Gated`: `plans/done/20261215-094805_piprev007_single-source-rrf-k.md` phase 3 - that Plan adds `test_fusion_stage_requires_rrf_k` (new) to this file, moving the collected baseline from 76 to 77, and its phase 5 pass rewrites nine `FusionStage(` sites here, shifting the `TestSearchStage` line numbers this document cites; re-locate by content (the `TestSearchStage` class and `test_run_success` patch shape, both preserved) after it lands.

## Design decisions

- Assert only `await_count >= 1` - no counter, hit, or diagnostic expectation - so the guard stays independent of the leg-diagnostics semantics the closed `piprev005` Plan pins (Plan Tests).
- Place the test in `TestSearchStage` next to the embedding tests it guards, following `test_run_success`'s patch shape verbatim (Plan Tests).

## Alternatives considered

- Rewriting the 21 existing patch sites to the stage namespace: rejected for this Plan - that is the deferred Option C migration, whose cost is 21 strings in one commit with 11 loud failures if split (`UNK-02`).
- Patching `rag.stages.search.get_embedding`: rejected - it would pass without testing the call-time resolution, because the name does not exist under Option A (Plan Design decision 4).

## Implementation

### Target file
`tests/rag/test_rag_stages.py`

### Procedure

1. Re-locate by content (after the closed `piprev007` Plan lands): the `TestSearchStage` class and `test_run_success`'s patch shape (Plan Phase 1).
2. Append `test_search_resolves_get_embedding_from_rag_llm_client_at_call_time` (new) to `TestSearchStage`: `patch("rag.llm_client.get_embedding", new_callable=AsyncMock)` plus `patch("rag.stages.search.RagRepository")`, drive `SearchStage(cfg, http, embed_url).run(ctx, db)` past the embedding call, and assert `mock_get_embedding.await_count >= 1` (Plan Phase 3, REQ-005).
3. Run `uv run pytest tests/rag/test_rag_stages.py -q --collect-only` then `uv run pytest tests/rag/test_rag_stages.py -q`, and confirm the three patch-target `rg -c` counts are 21 / 17 / 3 unchanged (Plan Phase 3).

### Method

- One additive test function; `git diff -- tests/rag/test_rag_stages.py` must show exactly one added function and no changed patch string (AC-3).

### Details

- The test name is the literal `test_search_resolves_get_embedding_from_rag_llm_client_at_call_time` (new) (Plan Validation plan: New seam guard).
- Keep every existing patch string byte-identical: the 21 source-namespace and 17 + 3 stage-namespace sites stay as they are (REQ-005).
- The test needs no type-level change: `tests/rag` is outside mypy's scope (`pyproject.toml:127`) (Plan Assumptions).

## Compatibility considerations

- The eight `TestSearchStage` and three `TestSearchDiagnostics` tests whose failures formed the Option C probe keep passing unchanged, because the from-import placement is preserved by seq 01 (Plan Tests).
- The three `patch("rag.stages.search._search_all_queries")` sites in `tests/rag/test_rag_pipeline_stage.py` are untouched by this row (Plan Out-of-Scope).

## Security considerations

- No new input handling; the test patches in-process namespaces only.

## Rollback considerations

- Reverting the commit deletes exactly one test function and restores the collected count to the `piprev007` baseline (77); nothing else changes.

## Validation plan

- `uv run pytest tests/rag/test_rag_stages.py -q --collect-only` reports 78 (76 at HEAD, 77 after the closed `piprev007` guard test, 78 after this Plan); the new test passes (AC-3).
- `rg -c "\"rag.llm_client.get_embedding\"" tests/rag/test_rag_stages.py` stays 21, `rg -c "\"rag.stages.search.RagRepository\"" tests/rag/test_rag_stages.py` stays 17, `rg -c "\"rag.stages.search.logger\"" tests/rag/test_rag_stages.py` stays 3, and `git diff -- tests/rag/test_rag_stages.py` adds only the new function (AC-3).
- Loudness check: temporarily moving the `get_embedding` from-import to module level makes the new test fail - the recorded Option C probe - and no committed state carries that move (Plan Validation plan).

## Completion criteria

- `TestSearchStage` contains `test_search_resolves_get_embedding_from_rag_llm_client_at_call_time` (new), it passes by patching `rag.llm_client.get_embedding` and asserting `await_count >= 1`, the collected count is the sequenced baseline plus exactly one, and the three patch-string counts are unchanged (REQ-005; AC-3).

## Out of Scope

- The `scripts/rag/stages/search.py` comment and import changes (seq 01); any change to the 21 existing patch sites; the Part 2 vocabulary change (seq 03, seq 04).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-locate `TestSearchStage` and `test_run_success`'s patch shape by content (Plan Phase 1) | Completed | 2026-12-16 | 2026-12-16 | executed in piprev011 commits 6b7d13d6c fe5cdc25f 36dd5e692 7ec5c2eb6 |
| 2 | Append `test_search_resolves_get_embedding_from_rag_llm_client_at_call_time` (new) to `TestSearchStage` (Plan Phase 3) | Completed | 2026-12-16 | 2026-12-16 | executed in piprev011 commits 6b7d13d6c fe5cdc25f 36dd5e692 7ec5c2eb6 |
| 3 | Run the collected and pass runs and confirm the 21 / 17 / 3 patch counts (Plan Phase 3) | Completed | 2026-12-16 | 2026-12-16 | executed in piprev011 commits 6b7d13d6c fe5cdc25f 36dd5e692 7ec5c2eb6 |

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
- **Requirement ID**: REQ-005
- **Source issue**: issues/done/20261214-204011_piprev011_false-lazy-import-claims.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-120829_piprev011_false-lazy-import-claims.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-022710
- **Related target files**: `tests/rag/test_rag_stages.py`

## Execution Result (2026-12-16)
- Verification at HEAD 6b7d13d6c: `TestSearchStage` sat at `:71` and `test_run_success` at `:90` (the gated piprev007 phase 3 guard test had landed, collected 77 exactly as the plan predicted); `test_run_success`'s patch shape - `patch("rag.llm_client.get_embedding", new_callable=AsyncMock)` plus `patch("rag.stages.search.RagRepository")`, `SimpleNamespace(top_k_search=10)`, `SearchStage(cfg, mock_llm)`, one query in `mock_context.queries` - was byte-identical to the record, and the new test was placed directly after it.
- Executed in Commit 2 (fe5cdc25f): `test_search_resolves_get_embedding_from_rag_llm_client_at_call_time` was appended to `TestSearchStage` patching the source namespace `rag.llm_client.get_embedding` and asserting `mock_get_embedding.await_count >= 1` after `SearchStage.run` reaches the embedding call (AC-3). Collected 77 to 78, 78 passed.
- Wording correction recorded: AC-3 and this document's step 3 state the `rg -c` counts "stay 21 / 17 / 3", but the new test itself patches the first two namespaces, so the file-level counts become 22 / 18 / 3. The verifiable content of the criterion - `git diff` adds only the new function and no existing patch string changes - holds: the commit diff is 30 added lines with zero deletions, and the 21 pre-existing `"rag.llm_client.get_embedding"` sites, 17 `"rag.stages.search.RagRepository"` sites, and 3 `"rag.stages.search.logger"` sites are byte-identical. The same forward-looking count drift must be re-captured in `piprev012` phase 1.
