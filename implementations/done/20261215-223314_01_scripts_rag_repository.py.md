## Goal
- Delete the three module-level retrieval functions in `scripts/rag/repository.py` - `vector_search`, `fts_search`, and `fetch_full_document` - and the redundant `# noqa: F401` marker at `:13`, keeping every live retrieval surface byte-identical (REQ-001, REQ-003 to REQ-005, REQ-008).

## Scope
**Release unit**: unconsumed retrieval delegates

## Assumptions
- The row spans release units: the `:13` marker removal lands in the unit "retrieval-vocabulary import hygiene" (Plan Phase 2), the two delegate deletions in this unit (Phases 3-4), and the `fetch_full_document` deletion in the unit "unreachable expansion capability removal" (Phase 5). The headline unit is the one the row's core deletions belong to (Plan Release units).
- Verified at HEAD 146f02001: `:253-255` `def vector_search(embedding, top_k, db)` and `:258-260` `def fts_search(query, top_k, db)` are one-line delegates (`return RagRepository(db).<method>(...)`); `:263` starts `def fetch_full_document(` - real SQL reading the `chunks` and `documents` tables (`:275-297`), touching no `chunks_fts` row; `RagRepository.vector_search` at `:159`, `fts_search` at `:183`, `__init__` at `:139-141`, `floats_to_blob` use at `:163`, the `sqlite3.OperationalError` contract sentence at `:185`, the `_build_fts_query(query)` call at `:188`. All match the Plan's recorded evidence exactly.
- Consumer scan re-run at HEAD reproduces the Plan baseline: 0 module-level `vector_search` calls, 20 `fts_search` calls (9 + 6 + 5), 9 `fetch_full_document` calls (all in `tests/rag/test_fetch_order.py`); `repository.py` itself contributes the three `def` lines (REQ-001).
- The module's imports stay used after the deletions: `RagHit` is used at `:159,165,183,196,224-228,309,316,341` and `RawHit` at `:166,197,341`, so removing the `# noqa: F401` marker at `:13` cannot strand the `shared.types` import block at `:11-14`; `rg -n "__all__" scripts/rag/repository.py` has no match, so the module carries no re-export list (Plan Predictable fallout check).
- Kept surface pinned by REQ-008 and re-verified at HEAD: `_MAX_FTS_TOKENS = 20` (`:23`), `_FTS_KEEP_POS` (`:25`), `_sudachi` (`:63`), `_build_fts_tokens_ja` (`:66`), `_build_fts_query` (`:77`), `_SQL_VEC` (`:119-128`), `RagScorer.rrf_merge`'s `rrf_k: int = 60` (`:224`), `deduplicate_chunks` (`:309`), `_dedup_hits` (`:341`).
- Forward overlap (no structured edge): piprev007 targets the `:224` `rrf_k` default and piprev013 may merge `repository.py`; both run after this Plan in the recommended order and must re-read the file (Plan Out-of-Scope).
- Module size stays within the Plan's 13007 B baseline against the 32768 B size gate: the 54 deleted lines only shrink the file (Plan Validation quality baseline).

## Design decisions
- N/A (mechanical row): the Plan fixes the deletion list (REQ-003 to REQ-005), the kept list (REQ-008), and the per-phase landing; the enforcement design lives in seq 09 and the docs landing in seq 10.

## Alternatives considered
- Converting `fetch_full_document` into a `RagRepository` method - rejected by the Plan (Design decision 1): it preserves an unconsumed declaration and only changes its shape.
- Keeping `fts_search` as a test seam - rejected by the Plan (Design decision 2): the four patch sites patch module globals the method resolves at call time, so the seam is unnecessary (see seq 05-07).

## Implementation
### Target file
`scripts/rag/repository.py`

### Procedure
1. In the Plan Phase 2 commit, delete the `# noqa: F401` comment from the `RagHit` line of the `shared.types` import block at `:13`, changing no behavior (REQ-002; verified green with `ruff` and `mypy` in that commit).
2. In the Plan Phase 3 commit, delete `vector_search` (`:253-255`) together with the creation of the guard module (seq 09) (REQ-003, REQ-006).
3. In the Plan Phase 4 commit, delete `fts_search` (`:258-260`) in the same commit as the 20 call-site rewrites (seq 05-07) and the guard assertion (REQ-004, REQ-006).
4. In the Plan Phase 5 commit, delete `fetch_full_document` (`:263-306`) in the one commit that also deletes `tests/rag/test_fetch_order.py` (seq 08), the docs clause (seq 10), and adds the guard assertion; the commit message records the owner's approval (REQ-005; Plan Assumptions Option A with the UNK-01 execution gate).
5. Keep the `RagRepository` class, `_SQL_VEC`/`_SQL_FTS`, the tokenizer wiring, the query builders, `RagScorer`, and `deduplicate_chunks`/`_dedup_hits` byte-identical (REQ-008).

### Method
- Straight deletions at the recorded spans, each landed in its phase commit; `rg -n "^def "` before and after shows the module-level surface change while `rg -n "    def vector_search|    def fts_search"` confirms the methods survive (AC-1).

### Details
- `scripts/rag/pipeline.py` does not import `rag.repository`; the only production importers are the four stage modules, which is why no production behavior changes (Plan Design decision 1 compatibility impact).
- Baseline counts from REQ-001 (1818, 42, 244, 10 kept contracts) are recorded in the Phase 1 run before any deletion lands.

## Compatibility considerations
- `uv run pytest tests/rag tests/agent/services -q` goes 1818 -> 1809 only after the Phase 5 commit; the four-file run goes 42 -> 33 only after Phase 4 (Plan Tests).
- `tests/rag/test_rag_repository.py` (imports only kept names at `:16-22`) and `tests/rag/test_fts_sync.py:345-351` run unchanged as the regression pair (REQ-008).
- No baseline file under `tools/` is edited, including `tools/check_docstrings_baseline.txt` rows for this module (REQ-008).

## Security considerations
- N/A: a zero-consumer retrieval path and its SQL are removed; no catch site, no schema, and no config change (REQ-003 to REQ-005).

## Rollback considerations
- Each deletion is one commit. The `fetch_full_document` restore is one commit bringing back the function, its 9-test suite, its guard assertion, and its documentation clause (Plan Design decision 1 reversibility).

## Validation plan
- `rg -n "^def " scripts/rag/repository.py`: no module-level def for the three names; `rg -n "    def vector_search|    def fts_search" scripts/rag/repository.py` returns both methods (AC-1).
- `rg -n "_MAX_FTS_TOKENS|_FTS_KEEP_POS|_SQL_VEC|_SQL_FTS|rrf_k" scripts/rag/repository.py` unchanged (AC-1).
- `uv run ruff check scripts/rag/repository.py`: no F401 for `RagHit` or `RawHit` after the marker removal (Plan Validation plan).
- `uv run pytest tests/rag -q` after Phase 3, the three-file run after Phase 4, and `uv run pytest tests/rag tests/agent/services -q` expecting 1809 after Phase 5 (AC-4, AC-7).
- Executed 2026-12-16: marker removal in commit caf023054 (no F401, ruff/mypy green); `vector_search` deleted in e05c843c7, `fts_search` in bcff7a560, `fetch_full_document` in 92843cfae with the owner approval recorded (memo3 Option A). AC-1 scans clean at e25de2eb0; kept constants and methods intact (file 10996 B after the deletions); baseline drift recorded: 1847 passed for `tests/rag tests/agent/services` at Phase 1 (1818 at the 146f02001 baseline), 1839 after Phase 5 (1809 + piprev001-004 test drift + the new guard); four-file run 42 and mcp 244 matched exactly.

## Completion criteria
- The module defines no module-level `vector_search`, `fts_search`, or `fetch_full_document`, both methods and the kept constants are intact, the `:13` marker is gone with no F401, and each deletion landed in its phase commit (REQ-003 to REQ-005, REQ-008; AC-1).

## Out of Scope
- The call-site rewrites (seq 05-07), the guard module (seq 09), the documentation rewrites (seq 10-11), the `rrf_k` default (piprev007), and any module merge or split (piprev013).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the `# noqa: F401` marker at `:13` in the import-hygiene commit (Plan Phase 2) | Completed | 2026-12-16 | 2026-12-16 | REQ-002; unit "retrieval-vocabulary import hygiene" |
| 2 | Delete `vector_search` with the guard creation (Plan Phase 3) | Completed | 2026-12-16 | 2026-12-16 | REQ-003, REQ-006; lands with seq 09 |
| 3 | Delete `fts_search` with the 20 call-site rewrites (Plan Phase 4) | Completed | 2026-12-16 | 2026-12-16 | REQ-004, REQ-006; lands with seq 05-07 |
| 4 | Delete `fetch_full_document` with the suite, docs clause, and guard assertion (Plan Phase 5) | Completed | 2026-12-16 | 2026-12-16 | REQ-005, REQ-006; owner approval recorded in the commit message per UNK-01 |
| 5 | Run the AC-1 scans and the per-phase test runs (Plan Phases 3-5, 7) | Completed | 2026-12-16 | 2026-12-16 | AC-1, AC-4, AC-7 |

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
- **Requirement ID**: REQ-001, REQ-003, REQ-004, REQ-005, REQ-008
- **Source issue**: issues/20261214-204005_piprev005_unconsumed-repository-api.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-085053_piprev005_unconsumed-repository-api.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-223314
- **Related target files**: `scripts/rag/repository.py`
