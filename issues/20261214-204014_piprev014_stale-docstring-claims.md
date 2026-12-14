# Pipeline docstrings and comments still describe a removed cache, a deleted caller class, and pre-split module wiring

## Priority
Low

## Summary
The module extraction that moved `run()` into `RagPipelineStageLifecycle` (commit `09a4c547c`) and the SemanticCache removal (commit `282b08f38`) left six docstring or comment claims in `scripts/rag/` describing behavior that no longer exists or wiring that no longer holds: a lifecycle `on_clear()` call that the lifecycle does not have (`scripts/rag/stage_lifecycle.py:116`), a four-stage pipeline chain in `pipeline.py` while the lifecycle executes five stages (`scripts/rag/pipeline.py:4,6-10,156`), a "no cache hit" return condition in `augment()` with no cache in the file (`scripts/rag/pipeline.py:191-192`), a comment naming `REPLAgent._run_turn`, a class that no longer exists in the repository (`scripts/rag/stage_lifecycle.py:143`), an "Imported by rag/pipeline.py" claim on a module that `pipeline.py` does not import (`scripts/rag/pipeline_refiner.py:6`), and a module-layout block that omits `rag/augment.py`, the refiner module `pipeline.py` actually imports (`scripts/rag/pipeline.py:12-20` vs `:32`). The `docs/21_rag/` pages are currently correct on all six points, so the stale code comments now contradict the documentation.

## Background
Evidence label for every bullet: `Explicit in code`, verified by repository scan on 2026-12-14.

Extraction and removal history:
- Commit `09a4c547c` ("feat(rag): extract config resolution, diagnostics, DB connection, and stage lifecycle into separate modules") copied the `run()` docstring from `pipeline.py` into `stage_lifecycle.py` without adapting the callback claim: `git log -S "on_clear() called on exit" -- scripts/rag/stage_lifecycle.py` returns that commit.
- Commit `282b08f38` ("req-005: remove SemanticCache from RAG pipeline and MCP server") deleted the query-result cache; `rg -in "cache" scripts/rag/pipeline.py` now matches only the docstring line `:191` ("no cache hit"). The only caches left in `rag/` are the URL caches at `scripts/rag/llm_client.py:61-62`, which are not on the `augment()` return path.

Claim-by-claim verification:
1. `scripts/rag/stage_lifecycle.py:116` says `on_clear() called on exit`. `RagPipelineStageLifecycle` has no `on_clear` parameter, attribute, or call: `rg -n "on_clear" scripts/rag/stage_lifecycle.py` matches the docstring only. The callback lives on `RagPipeline` (`scripts/rag/pipeline.py:93,99`) and is invoked in `RagPipeline.run()`'s `finally` (`:179`).
2. `scripts/rag/pipeline.py:156` says `Execute MQE→search→RRF→rerank`. The delegation target builds five stages, ending in `AugmentStage()`: `scripts/rag/stage_lifecycle.py:119-127` (`AugmentStage` at `:126`, imported at `:21`). `pipeline.py`'s own module docstring repeats the four-stage chain (`:4` "MQE → vector/FTS search → RRF → Cross-Encoder rerank", `:6-10` "Pipeline order" `[1]`-`[4]`). The docs already list five: `docs/21_rag/rag_03_01_query_pipeline-overview.md:41` `[5] AugmentStage — Formats as [RAG_CONTEXT_START]...[RAG_CONTEXT_END]`.
3. `scripts/rag/pipeline.py:191-192` lists "no cache hit" among the conditions under which `augment()` returns `""`. No cache exists in `scripts/rag/pipeline.py` or `scripts/rag/stage_lifecycle.py`; the docs state the opposite of the docstring in three places: `docs/21_rag/rag_01_system_overview.md:124-126` ("The RAG pipeline has no semantic cache"), `docs/21_rag/rag_03_02_query_pipeline-rag-pipeline-class.md:36` ("no cache invalidation mechanism because it has no cache"), and `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md` section 6 ("No query-result cache exists").
4. `scripts/rag/stage_lifecycle.py:143` comments "Store for two-stage fetch callers (e.g. REPLAgent._run_turn)". No `REPLAgent` class exists in the repository: `rg -n "class REPLAgent" scripts tests` returns no match; the name survives only in git history (`git log -S "REPLAgent._run_turn"`). Current production readers of `last_fetch_result` are `RagPipeline.run()`'s copy (`scripts/rag/pipeline.py:167`) and `get_diagnostics()`, which exports it as the `fetch_result` key (`:279`); the only test reader is `tests/rag/test_stage_lifecycle.py:177-217`.
5. `scripts/rag/pipeline_refiner.py:6` says "Imported by rag/pipeline.py during orchestrator construction." `pipeline.py` imports `rag.augment` (`scripts/rag/pipeline.py:32`), not `rag.pipeline_refiner`. The direct importers of `rag.pipeline_refiner` are `scripts/rag/augment.py:24` and two test modules (`tests/rag/test_pipeline_refiner_fallback.py:12`, `tests/rag/test_pipeline_refiner_fallback_counters.py:18`).
6. The "Module layout" block in `pipeline.py` (`:12-20`) lists `rag/pipeline_refiner.py` but omits `rag/augment.py`, the module whose `AugmentRefiner` it constructs (`:32`, `:128-137`). `scripts/rag/augment.py:8-10` states the correct pairing (`pipeline_refiner.py` owns `RefineResult` and `refine_context`; `augment.py` owns `AugmentRefiner`), and the docs agree (`docs/21_rag/rag_03_05_query_pipeline-augment-stages.md:60,74`).

Two borderline attributions, verified as inaccurate but possibly intentional caller-view wording:
- `scripts/rag/stage.py:29` documents `StageResult` as "Recorded by RagPipeline.run()". The records are appended by `RagPipelineStageLifecycle.run()` (`scripts/rag/stage_lifecycle.py:74,149`); `RagPipeline.run()` copies them (`scripts/rag/pipeline.py:166`) and merges the refiner's records (`:254-256`).
- `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md:35` similarly attributes `stage_results` to "`RagPipeline.run()`" while the surrounding lines document `PipelineContext` fields, which the lifecycle loop writes.

Docstring-gate coupling: `tools/check_docstrings_baseline.txt` grandfathers `rag/augment.py` (`:202`, empty description), `rag/pipeline.py` (`:227`, empty description), and `rag/stage.py` (`:228`, missing separator), and has no row for `rag/stage_lifecycle.py` or `rag/pipeline_refiner.py`. `tools/check_docstrings.py` exits 1 when baseline entries go stale (`:232-235`), so a fix that resolves a grandfathered violation must update the baseline in the same commit.

## Problem
- Docstrings and comments are the first reading surface inside the code, and all six claims assert behavior a maintainer would reimplement or trust incorrectly: a nonexistent cache-hit path, a nonexistent lifecycle callback, a nonexistent caller class, and wrong import wiring.
- The docs and the code now disagree in both directions: `docs/21_rag/rag_03_01:41` lists five pipeline stages while `pipeline.py`'s own docstrings list four; the docs state no cache exists while `augment()`'s docstring lists a cache-hit condition.
- The two borderline attributions (`stage.py:29`, `rag_03_03:35`) describe the pre-extraction owner of `stage_results`; after the split they misattribute the writer, which matters for anyone extending the stage-record contract.

## Reason for Change
- Stale claims in docstrings are actively misleading: they describe removed subsystems (cache, REPLAgent, lifecycle callback) as live contract, which is how removed behavior gets reintroduced.
- Aligning the docstrings with the correct docs (`docs/21_rag/`) turns the docs into the single trustworthy surface for pipeline structure, per the repository's documentation policy.

## Implementation Intent
One comment/docstring-only pass; no executable line changes.

Verified fixes (do all):
- `scripts/rag/stage_lifecycle.py:116`: delete the trailing "; on_clear() called on exit". Keep the rest of the line, including the `→augment` stage chain, which is accurate for the lifecycle.
- `scripts/rag/pipeline.py:156`: extend the chain to `MQE→search→RRF→rerank→augment` to match `stage_lifecycle.py:119-127` and `docs/21_rag/rag_03_01_query_pipeline-overview.md:41`.
- `scripts/rag/pipeline.py:4,6-10`: add the augment stage to the module docstring's order list (`[5] Augment - context block formatting via AugmentStage / AugmentRefiner`), consistent with `rag_03_01:41`.
- `scripts/rag/pipeline.py:191-192`: delete the "no cache hit" condition from the empty-return list.
- `scripts/rag/pipeline.py:12-20`: add a `rag/augment.py - AugmentRefiner (context refinement orchestrator)` row to the Module layout block.
- `scripts/rag/stage_lifecycle.py:143`: replace the `REPLAgent._run_turn` example with the actual consumers: `RagPipeline.run()` copies `last_fetch_result` (`scripts/rag/pipeline.py:167`) and `get_diagnostics()` reports it as `fetch_result` (`:279`).
- `scripts/rag/pipeline_refiner.py:6`: change "Imported by rag/pipeline.py" to "Imported by rag/augment.py", the direct production importer.

Owner-decision items (ask before editing):
- `scripts/rag/stage.py:29` and `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md:35`: if writer-view attribution is desired, restate as "appended per stage by `RagPipelineStageLifecycle.run()`; `RagPipeline` copies the search-stage records and merges refiner records". `不明` whether the current caller-view wording is intentional.

## Target Files or Areas
- `scripts/rag/pipeline.py` (`:4`, `:6-10`, `:12-20`, `:156`, `:191-192`)
- `scripts/rag/stage_lifecycle.py` (`:116`, `:143`)
- `scripts/rag/pipeline_refiner.py` (`:6`)
- `scripts/rag/stage.py` (`:28-32`, owner-decision item)
- `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md` (`:35`, only if the owner-decision item is adopted)
- `tools/check_docstrings_baseline.txt` (only if a fix resolves the grandfathered `:202`/`:227`/`:228` entries)

## Required Changes
- The diff must be docstrings and comments only; no executable statement, signature, or constant changes.
- Docstring wording must not assert anything not present in current code; detailed behavioral claims stay in `docs/21_rag/`, which already carry them (`rag_03_01:41`, `rag_03_05:60-93`, `rag_03_06` section 6).
- If any fix clears a violation grandfathered in `tools/check_docstrings_baseline.txt` (`rag/augment.py` `:202`, `rag/pipeline.py` `:227`, `rag/stage.py` `:228`), the same commit must regenerate the baseline via `uv run python tools/check_docstrings.py --update-baseline`, because a stale baseline entry makes the gate exit 1 (`tools/check_docstrings.py:232-235`).
- Keep `on_clear` ownership where it is today (`RagPipeline`, `scripts/rag/pipeline.py:99,179`); fixing the lifecycle docstring is a wording change, not an invitation to add the callback to the lifecycle.

## Constraints
- Do not change behavior: `run()`, `augment()`, stage construction, and diagnostics export stay byte-identical in their executable parts.
- Do not add a cache; the no-cache design is settled in the docs (`docs/21_rag/rag_01_system_overview.md:124-126`), and `scripts/shared/config_validator.py` rejects configs that carry semantic-cache settings.
- Do not restate per-stage budgets or values in docstrings; that duplication is owned by `piprev009` and `piprev007`.
- Coordinate with `piprev013`: its module merges can move files that carry these docstrings (for example a `types.py` merge would touch `stage.py`), and both issues can require a `--update-baseline` run; sequence the baseline regeneration to avoid churn conflicts.
- Coordinate with `piprev010` before editing `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md`, which `piprev010` also edits for stage-name vocabulary.

## Acceptance Criteria
- `rg -n "on_clear" scripts/rag/stage_lifecycle.py` returns no match.
- `rg -in "cache" scripts/rag/pipeline.py` returns no match.
- `rg -n "REPLAgent" scripts/rag` returns no match.
- `rg -n "Imported by rag/pipeline.py" scripts/rag/pipeline_refiner.py` returns no match.
- `rg -n "rerank→augment" scripts/rag/pipeline.py` matches, and the module-layout block contains a `rag/augment.py` row.
- `git diff` for the change shows only docstring and comment lines (no non-docstring line touched in the three source files).
- `uv run python tools/check_docstrings.py` prints OK (or ALL OK) with no STALE BASELINE ENTRIES after any required baseline regeneration.
- `uv run pytest tests/rag -q`, `uv run ruff check .`, `uv run mypy scripts`, and `PYTHONPATH=scripts uv run lint-imports` stay green (baseline: 1050 passed, 2026-12-14).

## Testing Expectations
- No test changes are expected because no executable line changes; treat the full `tests/rag` suite as a no-op regression check and require the pass count to match the recorded baseline.
- Run `uv run python tools/check_docstrings.py` before and after; if the after-run lists STALE BASELINE ENTRIES, regenerate with `--update-baseline` and confirm the regenerated file contains no row for fixed violations while keeping all unrelated rows.

## Documentation Impact
- None required for the verified fixes: `docs/21_rag/` already states five pipeline stages, no cache, and the correct refiner module split (`rag_03_01:41`, `rag_01:124-126`, `rag_03_05:60,74`, `rag_03_06` section 6). This issue aligns the code comments to the docs, not the other way around.
- Only if the owner-decision item is adopted: `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md:35` gets the writer-view restatement of `stage_results`.
- Applies under the `docs/00_index.md` task-scope mapping only for the single optional `rag_03_03` line.

## Out of Scope
- Adding `on_clear` to the lifecycle or removing it from the pipeline (`piprev` scope would be behavioral; no issue owns it).
- The cumulative search counters and their diagnostics export (`piprev008`).
- Module merges and deletions (`piprev013`).
- Stage-name vocabulary mixing in records and docs (`piprev010`).

## Dependencies
- `piprev013` may move or delete modules whose docstrings this issue edits, and both issues can regenerate `tools/check_docstrings_baseline.txt`; land in either order but re-run `check_docstrings.py` after the second.
- `piprev010` edits the same docs page (`rag_03_03`) as the optional item; sequence the two docs edits.
- `piprev001`, `piprev008`, and `piprev011` change line numbers in `pipeline.py`, `stage_lifecycle.py`, and `stages/search.py`; re-verify every line reference here before executing.

## Unresolved Questions
- Whether "Recorded by RagPipeline.run()" (`stage.py:29`) and "appended by RagPipeline.run()" (`rag_03_03:35`) are deliberate caller-view wording or pre-extraction leftovers: `不明`. No ADR or docs page states an attribution convention for docstrings.
- Whether "Wraps RagLLM, RagRepository, and RagScorer" (`pipeline.py:82`) counts as acceptable caller-view wording or stale wording: `不明`; `pipeline.py` constructs only `RagLLM` directly (`:116`), while `RagRepository` and `RagScorer` are used inside the stages (`scripts/rag/stages/search.py:98`, `scripts/rag/stages/fusion.py:39`). This issue deliberately does not list it as a verified fix for that reason.
- Whether a "Module layout" block must enumerate every `rag` module a file imports, or only the principal delegates: `不明`; no repository convention exists for block completeness.
- Whether the repository wants a single canonical pipeline-order sentence shared between docstrings and `docs/21_rag/`, or duplicate-but-aligned wording in both: `不明`.

## AI Implementation Instruction
Do the seven verified edits as one commit containing only docstring and comment lines; each edit is backed by a grep listed in the Acceptance Criteria, so verify before and after with those exact greps. Run `uv run python tools/check_docstrings.py` before committing; if it reports STALE BASELINE ENTRIES, regenerate the baseline in the same commit rather than leaving the gate red. Do not touch `stage.py:29` or `rag_03_03:35` until the owner answers the attribution question; a wrong "fix" to an intentional convention is worse than the current wording.

## Traceability
- Finding: six verified stale docstring/comment claims plus two borderline stage-record attribution wordings in the pipeline modules, all traceable to the module extraction (`09a4c547c`) and the SemanticCache removal (`282b08f38`).
- Evidence: `scripts/rag/pipeline.py:4,6-10,12-20,32,82,116,156,191-192`; `scripts/rag/stage_lifecycle.py:21,116,119-127,143`; `scripts/rag/pipeline_refiner.py:6`; `scripts/rag/stage.py:28-32`; `scripts/rag/augment.py:8-10`; `scripts/rag/llm_client.py:61-62`; `scripts/rag/stages/search.py:98`; `scripts/rag/stages/fusion.py:39`; `scripts/rag/config_resolution.py` (no cache keys); `tests/rag/test_stage_lifecycle.py:177-217`; `tests/rag/test_pipeline_refiner_fallback.py:12`; `tests/rag/test_pipeline_refiner_fallback_counters.py:18`; `tools/check_docstrings.py:232-235`; `tools/check_docstrings_baseline.txt:202,227,228`; `docs/21_rag/rag_01_system_overview.md:124-126`; `docs/21_rag/rag_03_01_query_pipeline-overview.md:41`; `docs/21_rag/rag_03_02_query_pipeline-rag-pipeline-class.md:36`; `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md:28-38`; `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md:60,74`; `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md` section 6; commits `09a4c547c`, `282b08f38`.
- Related done work: SemanticCache removal (`req-005`, commit `282b08f38`); module extraction (`09a4c547c`); `rmcompat002` (`issues/done/20261110-170709_rmcompat002_rag-diagnostics-model.md`, the diagnostics model that correctly documents the current counters).
- Related open issues: `piprev010`, `piprev013`.
