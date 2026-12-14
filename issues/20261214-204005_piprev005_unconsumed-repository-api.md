# Three module-level retrieval functions in rag/repository.py have no production caller while one test file and one docs page treat them as the retrieval API

## Priority
Medium

## Summary
`scripts/rag/repository.py` exposes each retrieval operation twice: as a `RagRepository` method and as a module-level function that constructs a `RagRepository` and delegates. `vector_search` (`:253-255`) has no consumer anywhere in `scripts/` or `tests/`. `fts_search` (`:258-260`) has three test-file consumers and no production consumer. `fetch_full_document` (`:263-299`) has one test-file consumer (`tests/rag/test_fetch_order.py`) and no production consumer, yet `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md:42` documents it as part of the retrieval contract with its not-found behavior spelled out. The production pipeline reaches the same operations through `RagRepository` instances inside `SearchStage` (`scripts/rag/stages/search.py:12`, `:52-70`). This issue records the consumer evidence, the import-path drift the shims cause, and the options: delete, wire, or declare.

## Background
Evidence label for every bullet: `Explicit in code`, verified by repository scan on 2026-12-14.

The shims (`scripts/rag/repository.py`):
- `vector_search(embedding, top_k, db)` (`:253-255`): body is `return RagRepository(db).vector_search(embedding, top_k)`, docstring "KNN vector search. Delegates to RagRepository."
- `fts_search(query, top_k, db)` (`:258-260`): body is `return RagRepository(db).fts_search(query, top_k)`, docstring "FTS5 BM25 search. Delegates to RagRepository."
- `fetch_full_document(chunk_id, db, window=None)` (`:263-299`): the only one of the three that does not delegate - it holds its own SQL (`:274-299`), and `RagRepository` has no equivalent method.

Consumer counts:
- `vector_search` module function: `rg -n "vector_search" scripts tests` returns matches only for the method and mock attribute `repo.vector_search` / `mock_repo_instance.vector_search` (`scripts/rag/stages/search.py`, `tests/rag/test_rag_stages.py`, `tests/rag/test_rag_repository.py:547,559`), plus the definition at `scripts/rag/repository.py:253`. No file imports the module-level function.
- `fts_search` module function: imported only by `tests/agent/services/test_rag_index_integrity.py:27`, `tests/rag/test_fts_fallback.py:21`, `tests/rag/test_fts_japanese.py:19`. No `scripts/` importer.
- `fetch_full_document`: imported only by `tests/rag/test_fetch_order.py:12` (11 call sites, all in that file). No `scripts/` importer.
- Production retrieval path: `scripts/rag/stages/search.py:12` imports `RagRepository`, and the vector and FTS legs call `repo.vector_search(...)` and `repo.fts_search(...)` on an instance (`scripts/rag/stages/search.py:52-70`).

The documented two-stage fetch does not use them:
- The two-stage fetch value is `TwoStageFetchResult(hits=ctx.reranked, min_score_applied=..., max_chunks_per_doc=...)`, built in `RagPipelineStageLifecycle.run()` (`scripts/rag/stage_lifecycle.py:144-148`) and read by the MCP service to build `selected_hits` (`scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py:164-170`, `:183`, `:213`).
- `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md:49` states `fetch_result` is populated by `RagPipeline.run()` only and `selected_hits` is pipeline-internal and not exposed on any HTTP endpoint.
- Therefore no live path expands a hit into its surrounding document chunks, which is the only thing `fetch_full_document` does.

Documentation claim:
- `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md:42`: "KNN search runs via `sqlite-vec` (`vector_search`) and BM25 search via FTS5 (`fts_search`); `fts_search` raises `sqlite3.OperationalError` on FTS syntax errors, which the caller handles. `fetch_full_document(chunk_id, db, window=None)` returns surrounding chunks of the same document in reading order ... an unknown `chunk_id` yields `[]`, a valid not-found result rather than an error." The page names the functions without saying whether it means the methods or the module-level shims, and it is the only page that describes `fetch_full_document`'s contract.

Incidental re-export drift:
- `scripts/rag/repository.py:11-14` imports `RagHit` from `shared.types` with `# noqa: F401 - imported for use in this module`, and two stage modules import `RagHit` from `rag.repository` rather than from its definition site: `scripts/rag/stages/rerank.py:12` (`from rag.repository import RagHit, deduplicate_chunks`) and `scripts/rag/stages/augment.py:6`.
- `scripts/rag/stage.py:11-25` does the same with an explicit `__all__` entry `"RagHit"`, so the rag package currently has two re-export paths for one shared type, and `scripts/rag/repository.py` has no `__all__` at all.
- Verified suppression state: removing the `# noqa: F401` comments from copies of `scripts/rag/repository.py` and `scripts/rag/stage.py` and running `uv run ruff check --isolated --select F401` on those copies reports no violation, so those markers suppress a rule that does not currently fire in either file.

Module sizes (`stat -c "%s %n"`): `scripts/rag/repository.py` is 13007 B, the largest module directly under `scripts/rag/`; `scripts/rag/stages/search.py` is 6882 B.

## Problem
- Two APIs for one operation: `RagRepository.vector_search` has zero consumers as a module function and many as a method, so the module's public surface cannot be read as a single contract.
- `fetch_full_document` carries real SQL, a documented not-found contract, and a dedicated ordering regression suite (`tests/rag/test_fetch_order.py`, 11 assertions), but no production path can reach it: a bug in it would be invisible to every caller.
- The docs sentence at `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md:42` is the only description of that contract and is ambiguous about which callable it describes, so a reader can implement against a function nothing calls.
- Import-path drift is already visible: two stage modules import `RagHit` from the repository module instead of `shared.types`, which makes the data-access module a vocabulary dependency of the stages (`scripts/rag/stages/augment.py:6`, `scripts/rag/stages/rerank.py:12`).
- The stale `# noqa: F401` markers at `scripts/rag/repository.py:13` and `scripts/rag/stage.py:12` claim a lint necessity that ruff disproves, so future readers keep the imports for the wrong reason.

## Reason for Change
- Dead code removal: `vector_search` has zero consumers at any layer, which is the clearest deletion candidate in the query pipeline.
- Test-vs-production honesty: `tests/rag/test_fetch_order.py` and `tests/rag/test_fts_japanese.py` assert contracts that no production caller can exercise; either the contracts become real or the tests should stop presenting them as pipeline behavior.
- Layer clarity: the stages should import shared vocabulary from `shared.types`, not from the data-access module.

## Implementation Intent
Decide per function; the review recommends this split.

1. `vector_search` (`:253-255`) - delete. No consumer exists in any layer, and the method it delegates to is the live API.
2. `fetch_full_document` (`:263-299`) - owner decision:
   - Option A (delete, recommended): delete the function and `tests/rag/test_fetch_order.py`, and remove the `fetch_full_document` sentence from `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md:42`. This is the honest option while no caller exists.
   - Option B (wire): make the two-stage fetch actually use it - the MCP service's `selected_hits` builder (`scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py:164-170`) or a new pipeline step would expand selected hits into their surrounding document chunks with `window` bound by configuration. Wiring requires a new config key and a documented `window` default, which this review cannot supply (see Unresolved Questions).
3. `fts_search` (`:258-260`) - keep only if the test seam is the intent: three test files import it as the FTS entry point (`tests/agent/services/test_rag_index_integrity.py:27`, `tests/rag/test_fts_fallback.py:21`, `tests/rag/test_fts_japanese.py:19`), and `tests/rag/test_fts_fallback.py:233` and `tests/rag/test_fts_japanese.py:183,195` patch `rag.repository._build_fts_tokens_ja`, which only works through the module-level path. Keeping it means deleting its documentation ambiguity, not the code: restate the docs sentence as "the module-level `fts_search` is the FTS entry point used by tests; production retrieval uses `RagRepository.fts_search` through `SearchStage`".
4. Import hygiene in the same batch: repoint `scripts/rag/stages/augment.py:6` and `scripts/rag/stages/rerank.py:12` to `from shared.types import RagHit`, drop the `# noqa: F401` markers at `scripts/rag/repository.py:13` and `scripts/rag/stage.py:12` after confirming `ruff check` still passes, and remove the `"RagHit"` entry from `scripts/rag/stage.py:19-25`'s `__all__` if no importer depends on it (`tests/` imports of `RagHit` must be re-pointed in the same commit).

## Target Files or Areas
- `scripts/rag/repository.py` (`:11-14`, `:253-255`, `:258-260`, `:263-299`)
- `scripts/rag/stage.py` (`:11-25`)
- `scripts/rag/stages/augment.py` (`:6`), `scripts/rag/stages/rerank.py` (`:12`)
- `scripts/rag/stages/search.py` (`:12`, `:52-70`) for the live-path reference
- `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py` (`:164-170`) only under Option B
- `tests/rag/test_fetch_order.py` (whole file, Option A), `tests/rag/test_fts_fallback.py` (`:21`, `:233`), `tests/rag/test_fts_japanese.py` (`:19`, `:183`, `:195`), `tests/agent/services/test_rag_index_integrity.py` (`:27`), `tests/rag/test_rag_repository.py` (`:16-21`), `tests/rag/test_rag_stages.py` (mock-attribute consumers, unchanged)
- `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md` (`:42`, `:54`), `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md` (`:49`)

## Required Changes
- Under Option A, `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md:42` must lose the `fetch_full_document` contract sentence in the same commit that deletes the function; a docs page describing a removed function is the exact drift this issue reports.
- If a whole test file is deleted, add a reintroduction guard in the style of `tests/agent/test_rag_get_cfg.py:161-165` - for example a test asserting `not hasattr(rag.repository, "fetch_full_document")` - so the removal is recorded rather than silently reverted.
- Any retained shim must keep raising the same exception types: `RagRepository.fts_search` propagates `sqlite3.OperationalError` on FTS syntax errors (`docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md:42`), and the leg handler in `scripts/rag/stages/search.py:58-70` depends on that type to record `fts_errors`.
- Repointing `RagHit` imports must not change which object is imported: `RagHit` is defined in `scripts/shared/types.py` and both current rag re-export paths re-export that same name; `from __future__ import annotations` is already present in `scripts/rag/stages/rerank.py` and `scripts/rag/stages/augment.py`, so the change is import-only.
- `_MAX_FTS_TOKENS = 20` (`scripts/rag/repository.py:22-23`) is settled by an earlier review record and must not be retuned here.

## Constraints
- Do not merge or split `scripts/rag/repository.py` in this issue: it is 13007 B, above the 2 KB consolidation line, and module consolidation is `piprev013`.
- Do not change the SQL statements at `scripts/rag/repository.py:118-140` or the BM25 normalization the `RagRepository` docstring describes (`:113-116`).
- Do not touch the `chunks_fts` write allowlist invariant: `tests/rag/test_fts_sync.py:345-351` sanctions only `scripts/db/schema_sql.py`, `scripts/agent/services/rag_maintenance_service.py`, and `scripts/rag/maintenance.py`, and any new SQL added while wiring Option B must stay read-only against `chunks_fts` or that test fails.
- Keep the `rag must not import from agent or mcp_servers` contract intact (`PYTHONPATH=scripts uv run lint-imports`); repointing to `shared.types` is inside the contract.
- Do not remove `RagScorer.rrf_merge`'s `rrf_k: int = 60` default here; the RRF default consolidation is `piprev007`.

## Acceptance Criteria
- `rg -n "def vector_search" scripts/rag/repository.py` still returns exactly one match (the method) and the module-level definition is gone, or the retained shim is named in `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md:42` with its consumer identified.
- After the chosen option, `rg -n "fetch_full_document" scripts tests` returns no match (Option A) or at least one `scripts/` match outside `scripts/rag/repository.py` (Option B).
- No file under `scripts/rag/stages/` imports `RagHit` from `rag.repository`.
- `uv run pytest tests/rag tests/agent/services -q`, `uv run ruff check .`, `uv run mypy scripts`, and `PYTHONPATH=scripts uv run lint-imports` stay green; `uv run ruff check .` passes with the two `# noqa: F401` markers removed.

## Testing Expectations
- Record the current pass list for `tests/rag/test_fetch_order.py`, `tests/rag/test_fts_fallback.py`, `tests/rag/test_fts_japanese.py`, and `tests/agent/services/test_rag_index_integrity.py` before any deletion, then re-run after; under Option A the only permitted test deletion is `tests/rag/test_fetch_order.py`, replaced by a `hasattr` guard.
- Under Option B, add a test that a selected hit expands into its surrounding chunks in reading order through the production path, not through the module function, so the ordering guarantee `tests/rag/test_fetch_order.py` encodes survives at the layer that uses it.
- After repointing `RagHit` imports, run the mutation-sensitive pair together: `uv run pytest tests/rag/test_rag_pipeline_stage.py tests/rag/test_rag_stages.py -q` (the two suites that exercise rerank and augment).
- Impact set: `uv run pytest tests/rag/test_repository.py tests/rag/test_rag_repository.py tests/rag/test_fetch_order.py tests/rag/test_fts_fallback.py tests/rag/test_fts_japanese.py tests/rag/test_fts_sync.py -q`.

## Documentation Impact
- `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md:42`: rewrite to name the live entry points (`RagRepository.vector_search` and `RagRepository.fts_search` used by `SearchStage`) and either drop `fetch_full_document` or state the production consumer that now calls it.
- `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md:54`: the `cosine_sim` cross-reference stays only if `piprev006` keeps the helper; coordinate the two page edits so the page does not describe a helper that another issue deleted.
- `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md:49`: only if Option B adds a new consumer of `fetch_result`.
- Applies under the `docs/00_index.md` task-scope mapping for the `docs/21_rag/rag_03_*` pages.

## Out of Scope
- The dead vocabulary declarations in the DTO, enum, and exception modules (`piprev004`).
- `cosine_sim` and the `LOG_KEY_*` constants in `scripts/rag/utils.py` (`piprev006`).
- `_dedup_hits` and `deduplicate_chunks`, which are both live (`scripts/rag/stages/fusion.py:8`, `:37`; `scripts/rag/stages/rerank.py:12`, `:34`, `:41`).
- The `RagScorer.rrf_merge` default value (`piprev007`).
- Module consolidation of the small `scripts/rag/` modules (`piprev013`).

## Dependencies
- `piprev006` should land before the `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md` edit here, because that page (`:54`) carries the `cosine_sim` claim `piprev006` also changes; otherwise the two issues edit the same paragraph from opposite conclusions.
- `piprev013` may merge `scripts/rag/stage.py` and `scripts/rag/types.py`; the `__all__` change here must be re-verified against the merged module.
- Option B would add a config key, which belongs with `piprev009` (rag config defaults); do not add a key in this issue's commit.

## Unresolved Questions
- Whether `fetch_full_document` is a planned feature of the two-stage fetch that was never wired, or a leftover of a removed expansion step: `不明`. `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md:42` documents the behavior but names no caller, and `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md:49` says `selected_hits` is pipeline-internal.
- What `window` default the production path should use under Option B, and whether the key should be per-request or per-config: `不明`.
- Whether the deferred patching in `tests/rag/test_fts_fallback.py:233` and `tests/rag/test_fts_japanese.py:183,195` requires the module-level `fts_search` to exist, or whether patching `RagRepository.fts_search` would work equally well: `不明` without running the rewrite; the tests patch `rag.repository._build_fts_tokens_ja`, not `fts_search` itself, so the dependency may be indirect.
- Whether the `# noqa: F401` markers were added for an older ruff configuration that did flag those imports: `不明`; the current configuration does not.

## AI Implementation Instruction
Start by re-verifying the consumer counts with `rg -n "\bvector_search\b" scripts tests`, `rg -n "\bfts_search\b" scripts tests`, and `rg -n "\bfetch_full_document\b" scripts tests`, and record the outputs in the commit message. Then do the import-hygiene part first (repoint `RagHit`, drop the two `# noqa: F401` markers) as its own commit, because it is behavior-preserving and independently verifiable with `uv run ruff check .` and `uv run mypy scripts`. Delete `vector_search` in a second commit. Stop and ask the owner which option they want for `fetch_full_document` before touching `tests/rag/test_fetch_order.py`; do not delete a regression suite on inference.

## Traceability
- Finding: unconsumed module-level retrieval API and duplicate vocabulary re-export paths in the rag data-access layer.
- Evidence: `scripts/rag/repository.py:11-14,253-255,258-260,263-299`; `scripts/rag/stage.py:11-25`; `scripts/rag/stages/augment.py:6`; `scripts/rag/stages/rerank.py:12`; `scripts/rag/stages/search.py:12,52-70`; `scripts/rag/stage_lifecycle.py:144-148`; `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py:164-170,183,213`; `tests/rag/test_fetch_order.py:12,74-140`; `tests/rag/test_fts_fallback.py:21,233`; `tests/rag/test_fts_japanese.py:19,183,195`; `tests/agent/services/test_rag_index_integrity.py:27`; `tests/rag/test_rag_repository.py:16-21,547,559`; `tests/rag/test_fts_sync.py:345-351`; `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md:42,54`; `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md:49`.
- Related done work: `ragrev00x` RAG review batch, `refactor_005`, `refactor_006` (RAG concern module merges).
- Related open issues: `piprev004`, `piprev006`, `piprev007`, `piprev013`.
