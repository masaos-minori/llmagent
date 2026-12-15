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

## Adversarial Verification (2026-12-15)

Every measurement below is against HEAD `7f878cd0fedc9ddde8692dce62d4445a2361b2d0`. No code was modified; the one probe
run (correction 2) edited a copy under `/tmp/opencode/` and was discarded.

### Confirmed as written

1. Claim 1: `scripts/rag/stage_lifecycle.py:116` reads `"""Execute MQE→search→RRF→rerank→augment on an open DB;
   returns PipelineRunResult; on_clear() called on exit."""`. `rg -n "on_clear" scripts/rag/stage_lifecycle.py`
   matches that one line, and the class declares no `on_clear` parameter, attribute, or call. The callback is owned by
   `RagPipeline`: parameter `scripts/rag/pipeline.py:93`, field `:99`, invoked in `run()`'s `finally` at `:179`, with a
   second true statement at `:233` (`# run() already calls on_clear() in its finally block`).
2. Claim 2: `pipeline.py:4` states the four-stage chain, `:7-11` lists `[1]`-`[4]`, `:156` repeats it. The lifecycle
   builds five stages (`scripts/rag/stage_lifecycle.py:119-127`, `AugmentStage()` at `:126`), and
   `docs/21_rag/rag_03_01_query_pipeline-overview.md:41` lists `[5] AugmentStage`.
3. Claim 3: `pipeline.py:191-192` lists "no cache hit" as an empty-return condition; `rg -in "cache"
   scripts/rag/pipeline.py` matches only `:191`, and `rg -in "cache" scripts/rag/stage_lifecycle.py` matches nothing.
   `scripts/shared/config_validator.py:108-114` rejects the three removed semantic-cache keys
   (`semantic_cache_max_size`, `semantic_cache_threshold`, `use_semantic_cache`). The docs state the opposite of the
   docstring at `docs/21_rag/rag_01_system_overview.md:124-126`,
   `docs/21_rag/rag_03_02_query_pipeline-rag-pipeline-class.md:36`, and
   `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md:30-32` (section 6 "Retrieval Freshness").
4. Claim 4: `scripts/rag/stage_lifecycle.py:143` is `# Store for two-stage fetch callers (e.g. REPLAgent._run_turn)`.
   `rg -n "class REPLAgent" scripts tests` returns no match. `last_fetch_result` is written at
   `scripts/rag/stage_lifecycle.py:51,144`, copied at `scripts/rag/pipeline.py:101,167`, exported as the
   `fetch_result` key at `:279`, and asserted in `tests/rag/test_stage_lifecycle.py:177-217`.
5. Claim 5: `scripts/rag/pipeline_refiner.py:6` is `Imported by rag/pipeline.py during orchestrator construction.`
   `pipeline.py` imports `rag.augment` at `:32` and never imports `rag.pipeline_refiner`; the only importers of
   `rag.pipeline_refiner` are `scripts/rag/augment.py:24`, `tests/rag/test_pipeline_refiner_fallback.py:12`, and
   `tests/rag/test_pipeline_refiner_fallback_counters.py:18`.
6. Claim 6: the Module layout block is `pipeline.py:12-20`; it names `rag/pipeline_refiner.py` at `:15` and omits
   `rag/augment.py`, whose `AugmentRefiner` the file imports at `:32` and constructs at `:132`.
   `scripts/rag/augment.py:8-10` states the correct pairing, and `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md:48,74`
   agrees.
7. Both borderline attributions are writer-view errors, measured: stage records are appended at
   `scripts/rag/stage_lifecycle.py:74` inside the stage loop and at `scripts/rag/augment.py:104` for the refiner
   record; `RagPipeline` only copies them (`scripts/rag/pipeline.py:166`) and merges the refiner's records
   (`:254-256`). Inside `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md:29-35` every field line
   uses writer view ("written by `MqeStage`", ... ) except `stage_results`, which is the odd line in its own list.
8. Gate coupling is real but narrower than the issue implies: `tools/check_docstrings.py` inspects module-level
   docstrings only (`check_docstring` `:73-123`, `collect_issues` `:130-137`), so of the six claims only the two
   inside `pipeline.py`'s module docstring (`:4`, `:6-10`, `:12-20`) are inside a checked region. Baseline rows
   `:202 rag/augment.py	empty description`, `:227 rag/pipeline.py	empty description`, `:228 rag/stage.py	missing
   separator` all exist, and there is no row for `rag/stage_lifecycle.py` or `rag/pipeline_refiner.py` - measured,
   `check_docstring` returns `[]` for both files.
9. Provenance is confirmed: `git log -S "on_clear() called on exit" -- scripts/rag/stage_lifecycle.py` and
   `git log -S "REPLAgent._run_turn" -- scripts/rag/stage_lifecycle.py` both return `09a4c547c`, and `282b08f38`
   ("req-005: remove SemanticCache from RAG pipeline and MCP server") is present.
10. No test asserts any of the wording this issue changes: no `__doc__` read exists in `tests/rag` (the only
    `__doc__` assertions in the suite are `tests/mcp_servers/shell/test_shell_tool_schema.py:92` and
    `tests/mcp_servers/test_audit_redaction.py:316`), so the "no test changes" expectation holds.

### Corrections to the issue text

1. "six docstring or comment claims" undercounts by one. `scripts/rag/pipeline.py:80` - the `RagPipeline` class
   docstring `"""Orchestrates MQE → KNN+BM25 search → RRF → Cross-Encoder rerank.` - carries the same four-stage
   claim this issue fixes at `:4` and `:156`, and the issue never names it. `grep -n "rerank" scripts/rag/pipeline.py`
   shows three chain statements (`:4`, `:80`, `:156`); fixing two of three leaves the file contradicting
   `docs/21_rag/rag_03_01_query_pipeline-overview.md:41` on the line a reader reaches first, and the acceptance
   criterion that the code states five stages is not met.
2. `## Required Changes` item 3 and `## Testing Expectations` item 2 both direct a `--update-baseline` regeneration.
   Both are corrected on mechanism and on measurement. Mechanism: `write_baseline` (`tools/check_docstrings.py:158-165`)
   rewrites all 258 rows from the live violation set, so a regeneration inside a batch where twelve other Plans land
   can silently absorb unrelated row changes; the repository's batch rule for this file is surgical row deletion
   (the same rule the `piprev013` Plan records). Measurement: no verified fix clears a grandfathered violation. A probe
   copy of `pipeline.py` with the module-docstring edits applied (`:4` extended chain, a `[5]` line, an added
   `rag/augment.py` layout row) was run through `check_docstring`: `rag/pipeline.py` reports `empty description`
   before and after, because the docstring already contains several em dashes and `EM_DASH_SPLIT_RE` therefore yields
   more than two parts (`tools/check_docstrings.py:109-115`). `rag/augment.py` is not edited, and the `rag/stage.py`
   edit lands in a class docstring (`:29-32`), which the checker does not read. The correct outcome is therefore
   "no baseline edit", and `check_docstrings.py` must print the same `OK - no new violations (258 grandfathered in
   the baseline).` line before and after.
3. "the name survives only in git history" is false at HEAD. `scripts/agent/session.py:55` reads `Imported by
   REPLAgent to decouple persistence from REPL logic.` and `scripts/agent/history.py:4` reads `Conversation history
   compression layer extracted from REPLAgent.`. Both are outside `scripts/rag/`, so they do not invalidate the
   acceptance criterion `rg -n "REPLAgent" scripts/rag`, but they are the same class of stale claim and belong in a
   follow-up Issue for the agent layer. `docs/` carries no `REPLAgent` mention (`grep -rn "REPLAgent" docs/` is
   empty), so no documentation edit is involved.
4. "The only caches left in `rag/` are the URL caches at `scripts/rag/llm_client.py:61-62`" is too narrow: the
   ingestion subtree also holds `RobotsCache` (`scripts/rag/ingestion/robots.py:50`, used at
   `scripts/rag/ingestion/crawler.py:104`) and a conditional-header cache (`scripts/rag/ingestion/http_fetcher.py:321`,
   described at `scripts/rag/ingestion/crawler.py:152-153`). None is on the `augment()` return path, so the claim's
   conclusion stands; the citation should say "no retrieval cache" rather than "the only caches".
5. Acceptance criterion 6 names "the three source files"; four source files are edited once the owner-decision item
   is adopted (`scripts/rag/pipeline.py`, `scripts/rag/stage_lifecycle.py`, `scripts/rag/pipeline_refiner.py`,
   `scripts/rag/stage.py`), plus the optional docs page. Reword the criterion as "every changed hunk in the edited
   files is a docstring or comment line".
6. "`piprev013` ... land in either order" is not the measured cheapest order, and "`piprev010` also edits the same
   docs page" undercounts the owners. Measured against the `Implementation Target Files` tables of the Plans in
   `plans/`: `piprev013` holds rows on `scripts/rag/pipeline.py` (`:81`), `scripts/rag/stage_lifecycle.py` (`:82`),
   `scripts/rag/stage.py` (`:106`), and `tools/check_docstrings_baseline.txt` (`:74`), and it lands after the twelve
   other Frozen Plans; `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md` has three owners
   (`piprev001:78`, `piprev008:53`, `piprev010:58`), and none of them restates `stage_results` at `:35`. Landing this
   issue before `piprev013` would shift every line reference here twice.

### Facts the issue omits that a plan must treat as target rows

1. `scripts/rag/pipeline.py:80` - the seventh stale chain statement (correction 1). Any plan that closes this issue
   must edit it or state why the file may keep a chain that its own module docstring no longer states.
2. `scripts/rag/pipeline.py:196` - the `augment()` fallback-chain docstring names `refine_context()` as chain step 2.
   The Frozen `piprev003` Plan renames that function to `refine_reranked_chunks`
   (`plans/20261215-075115_piprev003_refiner-concern-split.md:43`) and holds a target row on `scripts/rag/pipeline.py`
   that edits `:194-197`, the same docstring block whose `:191-192` lines this issue deletes
   (`plans/20261215-075115_piprev003_refiner-concern-split.md:45`); the Frozen `piprev001` Plan also updates the
   fallback-chain docstring lines (`plans/20261215-070915_piprev001_augment-stage-output-unread.md:73`). The new
   `[5] Augment` wording must therefore use the post-rename name, and the cache-line deletion must be re-located by
   content, not by the HEAD line numbers this issue quotes.
3. `last_fetch_result` has three production consumers, not two: `RagPipeline.run()` copies it
   (`scripts/rag/pipeline.py:167`), `get_diagnostics()` exports it as `fetch_result` (`:279`), and the rag-pipeline
   MCP service reads it and re-emits its hits (`scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py:49,165-170`).
   The replacement comment must not imply a single caller view; the mcp consumer may stay unnamed but the wording must
   stay true for it.
4. `tools/check_docstrings_baseline.txt` needs a measured decision, not a conditional instruction. The probe in
   correction 2 shows the row kinds are unchanged, so the row set stays at 258. A plan may still list the file as a
   reference row, but it must not run `--update-baseline`, and it must assert the gate output is identical before and
   after.
5. The `rag/stage.py` baseline row (`:228`, `missing separator`) belongs to `piprev013`, not here. `piprev013`
   candidate 1 merges `scripts/rag/types.py` into `scripts/rag/stage.py`
   (`plans/20261215-140156_piprev013_merge-small-rag-modules.md:106`) and its own row makes the `:228` deletion
   conditional on rewriting that module's first docstring line. `piprev014`'s only `stage.py` edit is the
   `StageResult` class docstring (`:29-32`), which cannot clear a module-docstring violation, so `piprev014` must
   leave `:228` alone; the row is deleted exactly once, by whichever `piprev013` commit adds the separator.
6. A hazard the issue does not state: `scripts/rag/stage_lifecycle.py` and `scripts/rag/pipeline_refiner.py` have no
   baseline row because their module docstrings pass. An edit that adds a second em dash anywhere inside either
   module docstring creates a new violation and makes `tools/check_docstrings.py` exit 1 (`:95-108`). Both files'
   module docstrings must stay byte-identical; `pipeline_refiner.py`'s fix is inside that module docstring (`:6`), so
   it must keep exactly one em dash on `:2` and add none.
7. `scripts/rag/pipeline.py:82` ("Wraps RagLLM, RagRepository, and RagScorer into a single runnable unit") is the
   third half-accurate attribution in the same file and belongs to the same convention decision as `stage.py:29`: the
   file constructs `RagLLM` directly (`:116`, imported at `:38`) while `RagRepository` and `RagScorer` are used inside
   the stages (`scripts/rag/stages/search.py:98`, `scripts/rag/stages/fusion.py:39`). It must not be edited by one
   plan and left by another.
8. The Module layout block's convention is measurable, which resolves the issue's third Unresolved Question: the block
   already names modules `pipeline.py` does not import (`rag/repository.py` at `:13`, `rag/pipeline_refiner.py` at
   `:15`) while omitting several modules it does import (`rag/enums.py`, `rag/exceptions.py`, `rag/models_*`,
   `rag/stage.py`, `rag/stages/*`). The block is a family view, not an import list. Adding the `rag/augment.py` row
   fixes a family-view omission; making the block exhaustive is a larger rewrite the issue does not ask for and the
   plan must record as out of scope.
9. `scripts/rag/pipeline.py:208` ("Updates ``self.last_stage_results`` with per-stage status") is accurate - the
   pipeline does update its own field by copy (`:166`) and merge (`:254-256`) - and must not be "fixed" alongside
   `stage.py:29`.
10. Follow-up Issue candidate the issue does not list: the two agent-layer `REPLAgent` claims
    (`scripts/agent/session.py:55`, `scripts/agent/history.py:4`), which this issue's rag-scoped acceptance criteria
    cannot reach.

## Proposed Realization Approach

Owner-decision items resolved by measurement into recommended options. One commit, docstring and comment lines only.

1. Seven stale claims, not six: the six the issue lists, plus `scripts/rag/pipeline.py:80` (correction 1). The class
   docstring at `:80`, extended from `Orchestrates MQE → KNN+BM25 search → RRF → Cross-Encoder rerank.` to name the
   augment stage, so the module docstring, the class docstring, and `run()`'s docstring state the same five-stage chain
   (`docs/21_rag/rag_03_01_query_pipeline-overview.md:41`). The `[5]` line names both carriers the docs name -
   `AugmentStage` formats the block, `AugmentRefiner` refines it - and uses `refine_reranked_chunks`, the name the
   Frozen `piprev003` Plan leaves in place. In edit terms the nine claims (these seven stale claims plus the two
   attribution wordings of item 2) become eleven edit sites: six in `scripts/rag/pipeline.py` (`:4`, `:6-11`,
   `:12-20`, `:80`, `:156`, `:191-192`), two in `scripts/rag/stage_lifecycle.py` (`:116`, `:143`), and one each in
   `scripts/rag/pipeline_refiner.py:6`, `scripts/rag/stage.py:29-32`, and
   `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md:35`.
2. Attribution convention (`scripts/rag/stage.py:29`, `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md:35`):
   **adopt writer view**, measured rather than stylistic. The writers are `scripts/rag/stage_lifecycle.py:74` and
   `scripts/rag/augment.py:104`; `RagPipeline` only copies and merges (`scripts/rag/pipeline.py:166,254-256`); the
   docs list's own convention at `:29-35` is writer view for every other field; and no repository rule states a
   caller-view convention (`grep -rn -i "docstring" rules/*.md` documents only the format gate
   `rules/tool-gates.md:51-52`, nothing about attribution). Recommended wording: `Per-stage outcome appended by
   RagPipelineStageLifecycle.run() (and by AugmentRefiner for the refiner record); RagPipeline copies the stage
   records and merges the refiner's.` For the docs line: `stage_results - appended by RagPipelineStageLifecycle.run()
   per stage, then merged with the refiner records by RagPipeline`.
3. `scripts/rag/pipeline.py:82`: **leave unchanged** under the recommended option, and record it as the same
   convention decision, not a separate fix. It describes the wrapped unit as a whole, which is the file's family-view
   convention already visible in the Module layout block (fact 8). If the owner instead demands writer view
   everywhere, `:82` must move in the same commit as `stage.py:29`; a mix of conventions in one file is worse than
   either.
4. Baseline: **no edit**. The gate must print `OK - no new violations (258 grandfathered in the baseline).` before
   and after; `--update-baseline` is forbidden for this Plan (correction 2). `rag/stage.py:228` is `piprev013`'s row.
5. Canonical pipeline-order sentence: **duplicate but aligned**, because the docstrings must carry the chain only and
   `docs/21_rag/rag_03_01_query_pipeline-overview.md:38-43` owns the per-stage detail, budgets, and the refiner step;
   restating that detail in a docstring is already forbidden by this issue's `## Required Changes`.
6. Sequencing: land this issue **last** in the batch - after the twelve Frozen Plans and after `piprev013`. It shares
   target rows with `piprev001`, `piprev003`, `piprev008`, `piprev011` (`scripts/rag/pipeline.py`,
   `scripts/rag/stage_lifecycle.py`), `piprev003` (`scripts/rag/pipeline_refiner.py`,
   `tests/rag/test_pipeline_refiner_fallback.py`, `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md`),
   `piprev005` and `piprev013` (`scripts/rag/stage.py`), `piprev001`, `piprev008`, `piprev010`
   (`docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md`), and `piprev013`
   (`tools/check_docstrings_baseline.txt` as a reference row). Then re-locate all seven edits by content against the
   state those Plans leave, and verify with the issue's own greps plus `tools/check_docstrings.py` and
   `tools/fix_docstring_paths.py --dry-run`.

## Traceability
- Finding: six verified stale docstring/comment claims plus two borderline stage-record attribution wordings in the pipeline modules, all traceable to the module extraction (`09a4c547c`) and the SemanticCache removal (`282b08f38`).
- Evidence: `scripts/rag/pipeline.py:4,6-10,12-20,32,82,116,156,191-192`; `scripts/rag/stage_lifecycle.py:21,116,119-127,143`; `scripts/rag/pipeline_refiner.py:6`; `scripts/rag/stage.py:28-32`; `scripts/rag/augment.py:8-10`; `scripts/rag/llm_client.py:61-62`; `scripts/rag/stages/search.py:98`; `scripts/rag/stages/fusion.py:39`; `scripts/rag/config_resolution.py` (no cache keys); `tests/rag/test_stage_lifecycle.py:177-217`; `tests/rag/test_pipeline_refiner_fallback.py:12`; `tests/rag/test_pipeline_refiner_fallback_counters.py:18`; `tools/check_docstrings.py:232-235`; `tools/check_docstrings_baseline.txt:202,227,228`; `docs/21_rag/rag_01_system_overview.md:124-126`; `docs/21_rag/rag_03_01_query_pipeline-overview.md:41`; `docs/21_rag/rag_03_02_query_pipeline-rag-pipeline-class.md:36`; `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md:28-38`; `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md:60,74`; `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md` section 6; commits `09a4c547c`, `282b08f38`.
- Related done work: SemanticCache removal (`req-005`, commit `282b08f38`); module extraction (`09a4c547c`); `rmcompat002` (`issues/done/20261110-170709_rmcompat002_rag-diagnostics-model.md`, the diagnostics model that correctly documents the current counters).
- Related open issues: `piprev010`, `piprev013`.
