## Goal
- Rewrite the 5 module-level `fts_search` call sites in `tests/agent/services/test_rag_index_integrity.py` as `RagRepository(db).fts_search(<query>, top_k=<top_k>)` method calls and repoint the module import, in the same commit that deletes the function (REQ-004).

## Scope
**Release unit**: unconsumed retrieval delegates

## Assumptions
- Verified at HEAD 146f02001: the import at `:27` is `from rag.repository import fts_search` (directly after the two `db.*` imports); the 5 calls are at `:244,252,264,279,429` in the `fts_search(<query>, top_k=<n>, db=db)` form, used as before/after probes around FTS deletion and reconciliation in the consistency-service tests. Matches the Plan's recorded evidence exactly.
- The file keeps its `from db.models import RagConsistencyReport` and `from db.rag_consistency import check_rag_consistency` imports: this Plan changes only the `rag.repository` import line (Plan Phase 4).
- This file contributes to the 33-test three-file baseline that Plan Phase 4 runs (`tests/rag/test_fts_fallback.py tests/rag/test_fts_japanese.py tests/agent/services/test_rag_index_integrity.py`) and to the 1818-case `tests/rag tests/agent/services` baseline (Plan Phase 1, AC-7).

## Design decisions
- N/A (mechanical row): the Plan fixes the rewrite form and the same-commit landing (Plan In-Scope).

## Alternatives considered
- Moving these probe calls into `tests/rag` so the agent-services tree stops importing `rag.repository` - rejected: the probes assert the consistency service's effect on the FTS index, so they belong where the service call is made (Plan Consumer scan); the Plan only changes the call form.

## Implementation
### Target file
`tests/agent/services/test_rag_index_integrity.py`

### Procedure
1. In the Plan Phase 4 commit, change the `:27` import to `from rag.repository import RagRepository` (REQ-004).
2. In the same commit, rewrite all 5 call sites to `RagRepository(db).fts_search(<query>, top_k=<top_k>)`, keeping each query string and `top_k` value identical (REQ-004).
3. Keep every consistency-report assertion and fixture in the file untouched (REQ-008).

### Method
- Same call-form replacement as seq 05-06; the probe assertions compare hit counts and content returned by the method, which the rewrite does not change.

### Details
- `RagRepository(db)` construction per call mirrors how `scripts/rag/stages/search.py:12` already builds the repository for the production legs, so no new import layer is introduced (Plan Architecture analysis: `rag -> db` and `agent -> rag` contracts unchanged).

## Compatibility considerations
- `uv run pytest tests/rag tests/agent/services -q` stays 1818 through Phase 4 and becomes 1809 only after the Phase 5 suite deletion (AC-7).
- The file's own imports of `db.*` names are untouched, so the `.importlinter` contracts covering `agent` and `db` are unaffected (Plan Architecture analysis).

## Security considerations
- N/A: test-call form change only.

## Rollback considerations
- One commit restores the import and call form with the deleted function (Plan Release units).

## Validation plan
- `rg -c -P "(?<![\w.])fts_search\(" tests/agent/services/test_rag_index_integrity.py` returns no match (AC-4).
- `uv run pytest tests/rag/test_fts_fallback.py tests/rag/test_fts_japanese.py tests/agent/services/test_rag_index_integrity.py -q` passes 33 tests (AC-4).
- `uv run pytest tests/rag tests/agent/services -q` stays green at 1818 after this commit (AC-7).
- Executed 2026-12-16 (commit bcff7a560): the 5 probe calls rewritten at `:244,252,264,279,429` with the query strings (`"english"`, `"trigger"`, `"reconcile"`) identical; the `db.*` imports untouched; baseline drift: the 1818-case run measures 1847 at this repository HEAD (piprev001-004 added tests) and stayed green through this commit.

## Completion criteria
- The file imports `RagRepository`, contains no bare `fts_search(` call, all consistency probes pass, and both the three-file 33-test run and the 1818-case run stay green (REQ-004; AC-4, AC-7).

## Out of Scope
- The `fts_search` deletion (seq 01), the guard (seq 09), the other rewritten files (seq 05-06), and the `rag_consistency` service itself (untouched, REQ-008).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the import and the 5 call sites in the `fts_search` deletion commit (Plan Phase 4) | Completed | 2026-12-16 | 2026-12-16 | REQ-004 |
| 2 | Run the AC-4 scans, the three-file 33-test run, and the 1818-case run (Plan Phase 4) | Completed | 2026-12-16 | 2026-12-16 | AC-4, AC-7 |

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
- **Requirement ID**: REQ-004
- **Source issue**: issues/20261214-204005_piprev005_unconsumed-repository-api.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-085053_piprev005_unconsumed-repository-api.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-223314
- **Related target files**: `tests/agent/services/test_rag_index_integrity.py`
