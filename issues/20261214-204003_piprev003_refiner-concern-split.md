# The refiner concern spans three modules, two functions named refine_context, and a wrapper whose defaults are unreachable

## Priority
Medium

## Summary
Refining retrieved chunks runs through four layers: `RagPipeline.augment()` calls `AugmentRefiner.run_refiner()` (`scripts/rag/pipeline.py:248-251`, `scripts/rag/augment.py:82-117`), which calls the module function `refine_context()` (`scripts/rag/pipeline_refiner.py:34-127`), which calls the method `RagLLM.refine_context()` (`scripts/rag/llm_client.py:238-268`). Two functions in the chain share the name `refine_context`, and the middle wrapper's three parameter defaults (`max_tokens: int = 2048`, `per_chunk_chars: int = 512`, `timeout: float | None = None` with a `30.0` fallback at `scripts/rag/pipeline_refiner.py:40-42`, `:99`) are never used in production, because the only production caller passes configuration values explicitly (`scripts/rag/augment.py:96-98`) - and those config defaults are different numbers (`refiner_max_tokens: 512`, `refiner_max_chars_per_chunk: 800`, `refiner_timeout": 30.0`, `scripts/rag/config_resolution.py:86-88`). `AugmentRefiner` also carries a `search_diagnostics` collaborator that no production code writes or reads (`scripts/rag/augment.py:42,48,70,73-80`).

## Background
Evidence label for every bullet: `Explicit in code`, verified by repository scan on 2026-12-14.

Chain and ownership:
- `scripts/rag/pipeline.py:128-137` constructs `AugmentRefiner` (or accepts an injected one, `:94`), passing `cfg`, `on_status=self._on_status`, `search_diagnostics=self.last_search_diagnostics`, and `llm=self._llm`.
- `scripts/rag/pipeline.py:217` calls `reset_request_state()` on every `augment()` call; `:249-251` calls `run_refiner(pipeline_result.reranked, query)`.
- `scripts/rag/augment.py:82-117` (`run_refiner`) wraps timing, calls `refine_context` (`:91-98`), and appends one `StageResult` with `stage_name=PipelineStageName.REFINER.value` (`:104-111`).
- `scripts/rag/pipeline_refiner.py:34-127` (`refine_context`) owns `RefineResult` (`:24-31`), the `on_status("refining context...")` call (`:101`), the delegation to `llm.refine_context` (`:102-108`), the audit-and-wrap step (`:110-119`), and the exception-to-reason mapping (`:121-127`).
- `scripts/rag/llm_client.py:238-268` (`RagLLM.refine_context`) builds the prompt items, posts to the LLM endpoint, and returns a string or raises.

Naming collision:
- `refine_context` is a module-level function at `scripts/rag/pipeline_refiner.py:34` and a method at `scripts/rag/llm_client.py:238`.
- `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md:64` names "`refine_context` (refiner prompt)" as a formatting site "in this module", and the same page documents helpers from both files, so the name does not identify one function.
- `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md:46` describes the refined path as `scripts/rag/pipeline_refiner.py`, which is the only place the two are disambiguated.

Unreachable wrapper defaults:
- `scripts/rag/pipeline_refiner.py:40-42` declares `max_tokens: int = 2048`, `per_chunk_chars: int = 512`, `timeout: float | None = None`; `:99` resolves the timeout to `30.0` when unset.
- The only production caller is `scripts/rag/augment.py:91-98`, which passes `max_tokens=self._cfg.refiner_max_tokens`, `per_chunk_chars=self._cfg.refiner_max_chars_per_chunk`, and `timeout=self._cfg.refiner_timeout` - all three always present.
- `scripts/rag/config_resolution.py:86-88` sets the resolved config defaults to `"refiner_max_tokens": 512`, `"refiner_max_chars_per_chunk": 800`, `"refiner_timeout": 30.0`. The wrapper's 2048/512 pair therefore does not match any config default pair; the value 512 means "max tokens" in the wrapper and "max chars per chunk" in the config.
- Tests call the wrapper with explicit values too (`tests/rag/test_pipeline_refiner_fallback_counters.py`, `tests/rag/test_augment_integration.py`), so no test exercises the defaults.

Dead collaborator state on `AugmentRefiner`:
- Constructor parameter `search_diagnostics: SearchDiagnostics | None = None` (`scripts/rag/augment.py:42`), stored at `:48`, replaced by a fresh `SearchDiagnostics()` in `reset_request_state()` (`:70`), exposed as a getter (`:73-76`) and setter (`:78-80`).
- `rg -n "_augment_refiner\.[a-z_]+" scripts` returns three matches only: `scripts/rag/pipeline.py:217` (`reset_request_state`), `:249` (`run_refiner`), `:255` (`last_stage_results` read). No production read or write of `search_diagnostics` exists; the constructor argument at `scripts/rag/pipeline.py:135` passes the previous run's `last_search_diagnostics` object, which `:217` immediately discards.
- The diagnostics the pipeline actually uses are `PipelineContext.search_diagnostics` (`scripts/rag/stage.py:53-55`, written by `scripts/rag/stages/search.py:181`) and `RagPipeline.last_search_diagnostics` (`scripts/rag/pipeline.py:109`, `:168-169`), which feed `derive_outcome()` (`:172-176`, `:257-261`) and `PipelineDiagnostics` (`scripts/rag/diagnostics.py:21-29`).
- `last_stage_results` has a setter (`scripts/rag/augment.py:57-59`) that no production code uses.
- Tests read the dead property: `tests/rag/test_augment_refiner.py:97` (`test_search_diagnostics_property`).

Module sizes in the chain (`stat -c "%s %n"`): `scripts/rag/augment.py` 3914 B, `scripts/rag/pipeline_refiner.py` 5696 B, `scripts/rag/llm_client.py` 11791 B.

## Problem
- Four layers for one operation, with the only added value at the middle layer being a `RefineResult` mapping, one status callback, and the marker wrap; the layer boundary is not documented as intentional anywhere in `docs/21_rag/`.
- Two same-named functions in the chain make the docs and the stack traces ambiguous (`pipeline_refiner.py:34` vs `llm_client.py:238`).
- The wrapper defaults encode a fourth, crossed copy of the refiner budget numbers (2048/512/30.0 against 512/800/30.0), so a reader tuning `refiner_max_chars_per_chunk` can read 512 from the wrapper and believe it is the configured value.
- `AugmentRefiner.search_diagnostics` is a state holder nobody uses: it accepts the previous run's diagnostics object, discards it on the next request, and offers a getter and setter that production never calls, which invites a future reader to treat it as the diagnostics source.

## Reason for Change
- Complexity: removing one layer or one name from the chain shortens the path a maintainer must follow to change refiner behavior.
- Config clarity: the refiner budget should have one source of default values, the resolved config, not two sets of numbers in two files.
- Dead state removal: an unread diagnostics collaborator is a false contract on a class the pipeline constructs for every instance.

## Implementation Intent
Two parts; Part 1 is independent of the layering decision.

Part 1 - remove the dead collaborator (do this first):
- Delete the `search_diagnostics` parameter from `AugmentRefiner.__init__` (`scripts/rag/augment.py:42`), the field (`:48`), its reassignment in `reset_request_state()` (`:70`), and the getter and setter (`:73-80`), and delete the argument at the construction site (`scripts/rag/pipeline.py:135`).
- Delete the setter `last_stage_results` (`scripts/rag/augment.py:57-59`) if no test depends on assignment rather than `append` (`:104`).
- Update `tests/rag/test_augment_refiner.py:97` and its construction helper (`:62-77`) to stop passing and asserting `search_diagnostics`.

Part 2 - collapse or rename the wrapper (owner decision required):
- Option A (collapse): move `RefineResult`, the reason strings, the `on_status` call, the audit-and-wrap step, and the exception mapping from `scripts/rag/pipeline_refiner.py` into `AugmentRefiner.run_refiner` (`scripts/rag/augment.py:82-117`), rename `RagLLM.refine_context` to a prompt-level name (for example `RagLLM.refine_chunks_prompt`), and delete `scripts/rag/pipeline_refiner.py`.
- Option B (keep both layers, rename): keep `scripts/rag/pipeline_refiner.py` as the policy layer and rename only the two functions so the chain has no duplicate name (`refine_context` vs `RagLLM.refine_prompt_output`), and delete the three unreachable defaults at `scripts/rag/pipeline_refiner.py:40-42` so the budget comes from the caller only.
- Whichever option is chosen, keep `RefineResult(text=None, reason=...)` as the failure contract that `scripts/rag/pipeline.py:262-264` and `scripts/rag/diagnostics.py:40-52` rely on, and keep the reason strings `refiner_returned_empty` and the `refiner_exception:` prefix, because `scripts/rag/diagnostics.py:44-52` matches them as text.

## Target Files or Areas
- `scripts/rag/augment.py` (`:37-59`, `:61-81`, `:82-117`)
- `scripts/rag/pipeline_refiner.py` (`:14-19`, `:24-42`, `:91-127`)
- `scripts/rag/llm_client.py` (`:238-268`)
- `scripts/rag/pipeline.py` (`:128-137`, `:217`, `:248-264`)
- `scripts/rag/diagnostics.py` (`:40-52`)
- `scripts/rag/config_resolution.py` (`:86-88`)
- `tests/rag/test_augment_refiner.py` (`:62-77`, `:97`), `tests/rag/test_augment_integration.py`, `tests/rag/test_pipeline_refiner_fallback_counters.py`, `tests/rag/test_pipeline_outcomes.py`, `tests/rag/test_rag_quality_regression.py` (`:264`, `:305`, `:346`)
- `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md` (`:46`), `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md` (`:64`)

## Required Changes
- Part 1 must not change `reset_request_state()`'s stated guarantee (`scripts/rag/augment.py:61-71`): a list previously handed to `RagPipeline.last_stage_results` must never be mutated in place, because `scripts/rag/pipeline.py:254-256` concatenates it into `last_stage_results`.
- The refiner stage record must stay a `StageResult` with `stage_name=PipelineStageName.REFINER.value`, `status` `success`/`degraded`, and `fallback_reason` carried from `RefineResult.reason` (`scripts/rag/augment.py:104-111`), because `PipelineDiagnostics` counts refiner fallbacks from those records (`scripts/rag/diagnostics.py:40-52`) and tests assert the counters (`tests/rag/test_pipeline_refiner_fallback_counters.py:113,142,171,200`).
- If Option A deletes `scripts/rag/pipeline_refiner.py`, the same commit must delete its `tools/check_docstrings_baseline.txt` row only if such a row exists for that file; the baseline currently lists `rag/llm_client.py` (`:221`), `rag/llm_prompts.py` (`:222`), `rag/augment.py` (`:202`), `rag/pipeline.py` (`:227`) and no `rag/pipeline_refiner.py` row, so no baseline line is coupled to deleting it (verify before the commit).
- Keep the refined-path wrap `f"{RAG_BLOCK_START}\n{audit.text}\n{RAG_BLOCK_END}"` (`scripts/rag/pipeline_refiner.py:118`) producing the same outer structure as the raw-chunk path (`docs/21_rag/rag_03_05_query_pipeline-augment-stages.md:46`).
- Remove the crossed default numbers rather than documenting them: after Part 2 the refiner budget values must exist only in `RagConfigImpl` / `_DEFAULTS_FOR_ALL` and in the config files.

## Constraints
- No change to refiner budget values (`refiner_max_tokens` 512, `refiner_max_chars_per_chunk` 800, `refiner_timeout` 30.0) and no change to `_REFINER_PROMPT_TEMPLATE` or `_REFINER_TEMPERATURE` (`scripts/rag/llm_prompts.py`, exported at `scripts/rag/llm_client.py:42-43`).
- Do not change chunk rendering while collapsing the chain; the renderer extraction is `piprev002` and touches `scripts/rag/llm_client.py:238-254` from the other side.
- `AugmentRefiner` must keep constructor injection (`cfg`, `on_status`, `llm`) so the existing test seam (`tests/rag/test_augment_refiner.py:62-77`) and the injection parameter at `scripts/rag/pipeline.py:94` stay usable.
- Do not merge `scripts/rag/augment.py` into `scripts/rag/pipeline.py` in the same commit as Part 1; a deletion of dead state and a module merge are different review units (`piprev013` owns merges).
- `scripts/rag/llm_client.py` must keep importing from `rag.utils` only in the lower direction it uses today (`:56`), to keep the `rag must not import from agent or mcp_servers` contract and the internal layering intact (`PYTHONPATH=scripts uv run lint-imports`).

## Acceptance Criteria
- After Part 1: `rg -n "search_diagnostics" scripts/rag/augment.py` returns no match, and `rg -n "search_diagnostics" scripts/rag` returns matches only in `scripts/rag/pipeline.py`, `scripts/rag/stage.py`, `scripts/rag/stage_lifecycle.py`, `scripts/rag/diagnostics.py`, and `scripts/rag/stages/search.py`.
- After Part 2: `rg -n "def refine_context" scripts/rag` returns at most one match, and any remaining pair of refiner functions has distinct names.
- `rg -n "= 2048|= 512" scripts/rag/pipeline_refiner.py` returns no match after Part 2.
- `uv run pytest tests/rag -q`, `uv run ruff check .`, `uv run mypy scripts`, and `PYTHONPATH=scripts uv run lint-imports` stay green, and the refiner counter tests (`tests/rag/test_pipeline_refiner_fallback_counters.py`) still pass unchanged.
- `docs/21_rag/` no longer refers to an ambiguous `refine_context` without naming the owning file.

## Testing Expectations
- Before Part 1, run the refiner suites and record the pass list, then re-run after; the only permitted test diff is removing the `search_diagnostics` construction argument and its assertion (`tests/rag/test_augment_refiner.py:97`).
- Add one characterization test that asserts `RagPipeline.last_stage_results` is not mutated across two consecutive `augment()` calls, which is the guarantee `reset_request_state()` documents (`scripts/rag/augment.py:61-71`) and the guarantee the pipeline relies on (`scripts/rag/pipeline.py:254-256`).
- Under Option A, add a test that refiner exceptions still produce `reason` starting with `refiner_exception:` and that `PipelineDiagnostics.to_dict()["refiner_exception_count"]` still counts it (`scripts/rag/diagnostics.py:47-52`), so the string contract is pinned before the layer that produced it disappears.
- Impact set: `uv run pytest tests/rag/test_augment_refiner.py tests/rag/test_augment_integration.py tests/rag/test_pipeline_refiner_fallback_counters.py tests/rag/test_pipeline_outcomes.py tests/rag/test_diagnostics.py -q`.

## Documentation Impact
- `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md:46`: restate which module owns the refined path after the collapse or rename.
- `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md`: the page describes the refiner and rerank helpers; update the function names it lists (`:64`).
- `docs/21_rag/rag_03_02_query_pipeline-rag-pipeline-class.md` and `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md`: update any `AugmentRefiner` collaborator list that names `search_diagnostics`.
- `docs/21_rag/rag_05_01-configuration-reference.md`: confirm the refiner budget values are presented as the single source after the wrapper defaults are removed.
- Applies under the `docs/00_index.md` task-scope mapping for the `docs/21_rag/rag_03_*` pages.

## Out of Scope
- The chunk-rendering helper extraction and the 300-character preview (`piprev002`).
- The `AugmentStage` dead context field (`piprev001`).
- The cumulative search counters on `RagPipeline` and `RagPipelineStageLifecycle` (`piprev008`).
- The `PipelineStageName` / class-name vocabulary mixing (`piprev010`).

## Dependencies
- `piprev002` and this issue both edit `scripts/rag/llm_client.py:238-254`; land them as separate commits, in either order, and re-verify line numbers before the second one.
- `piprev010` reads the `refiner_returned_empty` and `refiner_exception:` strings from `scripts/rag/diagnostics.py:44-52`; if `piprev010` replaces that string matching with a structured field, Part 2's Option A must keep the reason strings until that change lands.
- `piprev013` owns module merges; Part 2 Option A deletes a module, so the owner must decide whether that deletion belongs in the merge batch or here. `不明` which batch the repository prefers.

## Unresolved Questions
- Whether the wrapper layer is deliberate (policy at `pipeline_refiner.py`, transport at `llm_client.py`) or an artifact of an earlier extraction: `不明`. No ADR or `docs/21_rag/` page states the split as a design decision.
- Whether the 2048 default in `scripts/rag/pipeline_refiner.py:40` was ever an intended override when config is absent: `不明`; no config key named `refiner_max_tokens` carries 2048 anywhere (`config/*.toml`, `_DEFAULTS_FOR_ALL`).
- Whether `tests/rag/test_augment_refiner.py:97` asserts an intentional public contract of `AugmentRefiner` (a diagnostics accessor meant for future use) or merely tests leftover state: `不明`.
- Whether the repository prefers Part 2 Option A (delete a module) or Option B (rename): `不明`.

## AI Implementation Instruction
Do Part 1 as its own commit first: it is a pure deletion, and its only test change is dropping one assertion. Confirm with `rg -n "_augment_refiner\.[a-z_]+" scripts` that the pipeline touches only `reset_request_state`, `run_refiner`, and `last_stage_results` before deleting the diagnostics accessor. Then stop and ask the owner which Part 2 option they want before restructuring the chain; do not infer the option from the code. Under either option, run the refiner counter tests after every edit, because those counters are derived from reason strings that must survive the restructuring.

## Traceability
- Finding: four-layer refiner chain with duplicate function names, unreachable crossed defaults, and an unread diagnostics collaborator.
- Evidence: `scripts/rag/pipeline.py:94,128-137,217,248-264`; `scripts/rag/augment.py:37-59,61-81,82-117`; `scripts/rag/pipeline_refiner.py:24-42,91-127`; `scripts/rag/llm_client.py:238-268`; `scripts/rag/diagnostics.py:40-52`; `scripts/rag/config_resolution.py:86-88`; `scripts/rag/stage.py:53-55`; `scripts/rag/stages/search.py:181`; `tests/rag/test_augment_refiner.py:62-77,97`; `tests/rag/test_pipeline_refiner_fallback_counters.py:113,142,171,200`; `tests/rag/test_rag_quality_regression.py:264,305,346`; `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md:46`; `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md:64`.
- Related done work: `ragcrv006` (ChunkSettings collaborator), `refactor_005`, `refactor_006` (RAG concern module merges).
- Related open issues: `piprev001`, `piprev002`, `piprev008`, `piprev010`, `piprev013`.
