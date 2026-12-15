# Three query-time formatting sites re-implement the sanitize-and-truncate rule with three different shapes

## Priority
High

## Summary
Retrieved chunk content is rendered into an LLM prompt at three sites, each of which calls the sanitizers itself and each of which truncates and labels differently: `_format_chunks` (`scripts/rag/stages/augment.py:21-36`) builds the injected block, `RagLLM.refine_context` (`scripts/rag/llm_client.py:238-254`) builds the refiner prompt, and `_build_rerank_prompt` (`scripts/rag/llm_prompts.py:209-215`) builds the rerank prompt. The repository documents sanitization at the formatting site as an invariant (`docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md:64`) and documents the augment format as the canonical chunk rendering (`docs/21_rag/rag_03_05_query_pipeline-augment-stages.md:42`), but the label rule exists in two of the three sites, the truncation limits are 300 characters at one, a config value at another, and none at the third, and the rerank preview is the only site that flattens newlines. One shared rendering helper with three explicit shapes would keep the invariant defined once.

## Background
Evidence label for every bullet: `Explicit in code`, verified by repository scan on 2026-12-14.

Site 1 - injected block (`scripts/rag/stages/augment.py:21-36`):
- `:31-33` `title = sanitize_field(c.title or "")`, `url = sanitize_field(c.url or "")`, `label = title or url`.
- `:34` `f"[Source: {label} | {url}]\n{sanitize_document(c.content)}"` - content is sanitized with no length limit.
- `:35-36` joins blocks with `\n\n---\n\n` and wraps with `RAG_BLOCK_START` / `RAG_BLOCK_END` (`scripts/rag/utils.py:56-57`).
- `:17-18` defines private aliases `_RAG_BLOCK_START` / `_RAG_BLOCK_END` for import compatibility.

Site 2 - refiner prompt (`scripts/rag/llm_client.py:238-254`):
- `:249-250` repeats the same label rule with `sanitize_field(c.title or "")` and `sanitize_field(c.url or "")`.
- `:251` `text = sanitize_document(c.content)[:per_chunk_chars]` - sanitized first, then truncated.
- `:252-253` renders `f"[{i}] {label}\n{text}"` joined with `\n\n`; newlines are preserved.
- `per_chunk_chars` reaches it from config as `refiner_max_chars_per_chunk` (`scripts/rag/augment.py:97`, `scripts/rag/config_resolution.py:87`).

Site 3 - rerank prompt (`scripts/rag/llm_prompts.py:209-215`):
- `:212` `preview = sanitize_document(chunk.content)[:300].replace("\n", " ")` - a hard-coded 300, sanitized then truncated then flattened.
- `:213` renders `f"\n{i}. {preview}"` - no title, no URL, no label at all.
- `300` appears nowhere else in the repository as a named constant; the nearest named length constant is `_SUMMARIZE_INPUT_MAX_CHARS: int = 8000` (`scripts/rag/llm_prompts.py:68`), which belongs to a different trust boundary.

Sanitizer implementations the three sites share:
- `scripts/rag/utils.py:87` `sanitize_document`, `:98` `sanitize_field`, `:110` `sanitize_document_full`, with `_MARKER_PATTERN` at `:63-72` and `_MARKER_CATEGORY` at `:74`.
- Imports: `scripts/rag/stages/augment.py:9-13`, `scripts/rag/llm_client.py:56`, `scripts/rag/llm_prompts.py` (imports `sanitize_document` for `:212`).

Documented shape of the invariant:
- `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md:64` names three query-time formatting sites - `refine_context` (refiner prompt), `_build_rerank_prompt` (rerank previews), and the augment stage's `_format_chunks` - and states the invariant "reduces risk at the formatting site".
- `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md:41-42` calls `_format_chunks` "the sole formatting implementation" and prints its format as `[Source: {title or url} | {url}]\n{sanitize_document(content)}`. The sentence is true only of site 1: the two prompt builders do not call it.
- The rerank preview length and the newline flattening at `scripts/rag/llm_prompts.py:212` are not documented on any `docs/21_rag/` page (no `docs/21_rag/` page names a 300-character preview).

Out of this issue by the repository's own statement: `summarize_tool_result` (`scripts/rag/llm_client.py:225-236`) - `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md:64` records it as a different trust boundary (agent tool output, not corpus chunks).

## Problem
- The sanitizer invariant has three definitions to maintain. A new injection pattern added to `_MARKER_PATTERN` protects all three only because they all call the same helper, but a change to the label rule or the truncation order has to be made three times, and nothing in code or docs says they must stay aligned.
- Cross-stage consistency: reranking scores a 300-character single-line, unlabeled preview (`llm_prompts.py:212-213`) while the refiner sees a labeled multi-line chunk of `refiner_max_chars_per_chunk` characters (`llm_client.py:249-252`) and the injected block carries unsanitized-length full content (`stages/augment.py:34`). A chunk that looks distinct at rerank time may not be the chunk the refiner and the conversation see.
- The 300-character literal at `scripts/rag/llm_prompts.py:212` is undeclared configuration: it is not in `RagConfigImpl` (`scripts/rag/models_config.py:14-42`), not in `_DTO_FIELDS` (`scripts/rag/config_resolution.py:41-68`), and not in `_DEFAULTS_FOR_ALL` (`scripts/rag/config_resolution.py:72-103`).
- Site 2 duplicates the label rule with site 1 verbatim, so a title-sanitization fix must be applied in two files that no test ties together.

## Reason for Change
- Security-adjacent invariant: the injection control the docs describe is implemented at three places, and the review found no single implementation point to audit.
- Retrieval quality: the preview a cross-encoder scores is a different rendering of the same chunk than the text that is finally injected.
- Configuration hygiene: one chunk-length limit is a config value, one is a magic number, one is unlimited.

## Implementation Intent
One shared renderer, three explicit shapes.

Step 1 - declare the missing limit:
- Add a module-level named constant in `scripts/rag/llm_prompts.py` (for example `_RERANK_PREVIEW_CHARS: int = 300`) next to `_SUMMARIZE_INPUT_MAX_CHARS` (`:68`), and use it at `:212`. Keep the value 300; this issue does not retune it.

Step 2 - extract one chunk renderer:
- Add a helper (for example `format_chunk_for_prompt(hit, *, max_chars: int | None, single_line: bool, numbered: bool) -> str`) that performs the label rule (`sanitize_field(title) or sanitize_field(url)`), then `sanitize_document(content)`, then truncation, then optional newline flattening, and returns the rendered line or block.
- Place it in `scripts/rag/utils.py`, where the sanitizers already live (`:87-135`), so the invariant's implementation and its control live together, or in `scripts/rag/llm_prompts.py` if the owner prefers to keep prompt-shape logic beside the prompt templates (`:111-215`). Which file the owner prefers is `不明` and recorded below.
- Rewrite the three sites to call it with their current shapes so output bytes stay identical: site 1 keeps `[Source: {label} | {url}]` plus full content, site 2 keeps `[{i}] {label}\n{text[:per_chunk_chars]}`, site 3 keeps `{i}. {preview}` from a 300-character single-line preview with no label.

Step 3 - record the shapes in documentation so the divergence is intentional rather than accidental, in `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md` and `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md`.

Do not collapse the three shapes into one identical rendering: the rerank prompt is a scoring input, the refiner prompt is a compression input, and the augment block is the injected text, and their length limits serve different purposes.

## Target Files or Areas
- `scripts/rag/stages/augment.py` (`:9-13`, `:21-36`)
- `scripts/rag/llm_client.py` (`:56`, `:238-254`)
- `scripts/rag/llm_prompts.py` (`:68`, `:209-215`)
- `scripts/rag/utils.py` (`:56-74`, `:87-135`)
- `tests/rag/test_rag_pipeline.py` (`:150-300`, `:599-603`), `tests/rag/test_rag_stages.py` (`:1425-1439`), `tests/rag/test_rag_pipeline_stage.py` (`:376-397`), `tests/rag/test_rag_utils.py`, `tests/rag/test_llm_client_timeout.py`, `tests/rag/test_augment_integration.py`, `tests/rag/test_pipeline_refiner_fallback_counters.py`
- `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md` (`:41-45`), `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md` (`:64`)

## Required Changes
- Output bytes at all three sites must be unchanged; the golden parity test `tests/rag/test_rag_pipeline.py:599-603` and the injection tests (`tests/rag/test_rag_stages.py:1425-1439`, `tests/rag/test_rag_pipeline_stage.py:376-397`) are the byte-level gate.
- Sanitization must still happen before truncation at every site, which is the current order at `scripts/rag/llm_client.py:251` and `scripts/rag/llm_prompts.py:212`; truncating raw text first can cut a marker in half and defeat `_MARKER_PATTERN` (`scripts/rag/utils.py:63-72`).
- `sanitize_document` must remain the query-time sanitizer for chunk content and `sanitize_document_full` must remain the audit-trail variant used by the refined path (`scripts/rag/pipeline_refiner.py:110-119`); the shared renderer must not switch which one it calls.
- If the helper moves into `scripts/rag/utils.py`, it must not import from `rag.llm_prompts` or `rag.llm_client` - `utils.py` is the lower layer today (its imports are `shared.vector_validation` at `:15` and `rag.models_result` at `:17`).
- The 300 limit must become a named constant in the same commit that introduces the shared renderer, so the diff shows where the value now lives.

## Constraints
- No change to `sanitize_document`, `sanitize_field`, `sanitize_document_full`, `_MARKER_PATTERN`, `_MARKER_CATEGORY`, `RAG_BLOCK_START`, or `RAG_BLOCK_END` behavior (`scripts/rag/utils.py:56-135`); this issue moves where the rule is applied, not what it does.
- No change to `refiner_max_chars_per_chunk` (800, `scripts/rag/config_resolution.py:87`) or to the rerank preview value (300); values are settled inputs for this issue.
- Keep `summarize_tool_result` out of the shared renderer (`scripts/rag/llm_client.py:225-236`), as `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md:64` records it as a separate trust boundary.
- Do not merge `scripts/rag/llm_prompts.py` into `scripts/rag/llm_client.py` as part of this change: both are over 11 KB (`11791 B` and `12643 B`) and outside the 2 KB consolidation line `piprev013` works on.
- Preserve the `_RAG_BLOCK_START` / `_RAG_BLOCK_END` aliases at `scripts/rag/stages/augment.py:17-18` until their external importers are audited; they exist because "existing imports depend on them" (comment at `:16-17`).

## Acceptance Criteria
- `rg -n "sanitize_document\(" scripts/rag` reports the shared renderer plus the refined-path audit call, and no other query-time chunk rendering site: the three rendering sites call the renderer instead of calling `sanitize_document` themselves.
- `rg -n "\[:300\]" scripts/rag` returns no match, and the rerank preview length is a named constant listed in `scripts/rag/llm_prompts.py`'s `__all__`-adjacent constant block (near `:68`).
- `uv run pytest tests/rag -q`, `uv run ruff check .`, `uv run mypy scripts`, and `PYTHONPATH=scripts uv run lint-imports` stay green, with `tests/rag/test_rag_pipeline.py::test_format_chunks_output_golden_parity` passing byte-for-byte.
- `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md` names the single implementation point rather than three sites that each sanitize.

## Testing Expectations
- Add a characterization test that captures each of the three outputs for one fixed `RagHit` (title, URL, multi-line content, embedded forbidden phrase) before the refactor, and assert the same three strings after it; the existing tests cover site 1 and site 2's sanitization but no test pins site 3's exact rendering (`tests/rag/` contains no assertion on a 300-character flattened preview).
- Keep the marker-neutralization regressions and add one case where the truncation boundary falls inside a marker string, to prove the sanitize-before-truncate order is preserved.
- Run the affected suites together as the impact set: `uv run pytest tests/rag/test_rag_pipeline.py tests/rag/test_rag_stages.py tests/rag/test_rag_pipeline_stage.py tests/rag/test_rag_utils.py tests/rag/test_augment_integration.py -q`.

## Documentation Impact
- `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md:41-45`: the "sole formatting implementation" claim must name the shared renderer and state that the augment stage and the raw-chunk fallback both reach it.
- `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md:64`: replace the three-site enumeration with the single implementation point plus the three shapes it produces.
- `docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md`: add the new helper to the `rag.utils` helper inventory if it lands there.
- Applies under the `docs/00_index.md` task-scope mapping for the `docs/21_rag/rag_03_*` and `rag_02_09` pages.

## Out of Scope
- Retuning 300, 800, or any `rag_top_k` / `top_k_rerank` value.
- The augment-stage dead field and its duplicated call site (`piprev001`).
- The refiner call chain and its unreachable wrapper defaults (`piprev003`).
- `summarize_tool_result` and its `_SUMMARIZE_INPUT_MAX_CHARS` value.

## Dependencies
- `piprev001` should land first, so site 1 has one caller before the renderer is extracted.
- `piprev003` touches `scripts/rag/llm_client.py:238-254` from the wrapper side; sequence the two edits as separate commits so neither diff contains both a move and a restructure.
- `piprev013` (small-module consolidation) does not touch these four files, since none is under 2 KB (`stages/augment.py` is 2048 B, the others are 7822-12643 B); if `stages/augment.py` is later merged, the renderer call site moves with it.

## Unresolved Questions
- Which file should own the shared renderer (`scripts/rag/utils.py` beside the sanitizers, or `scripts/rag/llm_prompts.py` beside the templates): `不明`. No page in `docs/21_rag/` or rule in `skills/DESIGN.md` assigns prompt-shape helpers to a layer.
- Whether the 300-character rerank preview is a deliberate cost control for the rerank prompt: `不明`. No document records it, and no config key exposes it.
- Whether the rerank prompt should carry chunk labels at all - scoring without labels is a design choice that this review cannot confirm from code: `不明`.
- Whether `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md:41` ("sole formatting implementation") was intended to cover the prompt builders: `不明`.

## AI Implementation Instruction
Add the characterization tests first and confirm they pass against the current code, so the three shapes are pinned before anything moves. Then introduce the named preview constant, then extract the renderer, then convert the three call sites one at a time, running the byte-level parity tests after each conversion. If any site's output changes, revert that conversion and re-derive the shape argument instead of editing the test. Do not change sanitizer behavior, do not change numeric limits, and do not move `sanitize_document_full` calls out of the refined path.

## Adversarial Verification (2026-12-15)
- Confirmed (three sites): `scripts/rag/stages/augment.py:21-36` builds `[Source: {label} | {url}]\n{sanitize_document(c.content)}` (`:31-34`), joins with `\n\n---\n\n` (`:35`) and wraps with the block markers (`:36`), with the private aliases at `:17-18`. `scripts/rag/llm_client.py:247-253` repeats the label rule (`:249-250`), truncates after sanitizing (`:251` `[:per_chunk_chars]`), and renders `f"[{i}] {label}\n{text}"` joined with `\n\n` (`:252-253`). `scripts/rag/llm_prompts.py:211-214` renders `preview = sanitize_document(chunk.content)[:300].replace("\n", " ")` (`:213`) into `f"\n{i}. {preview}"` (`:214`) with no label. `scripts/rag/llm_client.py:183-197` is the rerank caller (`:190`), and `scripts/rag/llm_prompts.py:38` imports `sanitize_document`.
- Confirmed (sanitizer inventory): `rg -n "sanitize_document\(|sanitize_field\(|sanitize_document_full\(" scripts/rag` returns 11 matches. Outside `scripts/rag/utils.py` the query-time chunk renders are exactly the three sites (`stages/augment.py:34`, `llm_client.py:251`, `llm_prompts.py:213`) plus the label calls (`stages/augment.py:31-32`, `llm_client.py:249-250`); `scripts/rag/pipeline_refiner.py:110` is the only `sanitize_document_full` caller. No ingestion-path call exists.
- Correction (line drift): the 300-character slice is `scripts/rag/llm_prompts.py:213`, not `:212`; the `refine_context` body spans `scripts/rag/llm_client.py:238-262` with the rendering loop at `:247-253`. `_format_chunks` at `scripts/rag/stages/augment.py:21-36` and the constants at `scripts/rag/utils.py:56-74`, `:87-135` are exact as written.
- Correction (file sizes): `scripts/rag/llm_prompts.py` is 12643 B and `scripts/rag/llm_client.py` is 11791 B - the Constraints section (`:85`) lists the two numbers in the reverse order of the two files it names. The claim that both exceed 11 KB holds, and `scripts/rag/utils.py` is 7822 B, so none of the four files sits under the consolidation line `piprev013` works on.
- Correction (the 300 literal): the only `[:300]` in `scripts/rag` is `scripts/rag/llm_prompts.py:213`, but a named constant with the same numeric value already exists in the same file: `_MQE_MAX_TOKENS: int = 300` (`:58`), which counts completion tokens, not characters. A second undeclared literal sits in the same area: `[:200]` at `scripts/rag/llm_client.py:226` (the `summarize_tool_result` argument dump), which this Issue places out of scope.
- Correction (test coverage, the Issue's weakest claim): site 3 is not unpinned. `tests/rag/test_rag_pipeline.py:545-589` (`TestBuildRerankPromptSanitization`) asserts the 300-character per-item budget twice (`:566-569`, `:586-589`), a phrase straddling the 300-character cut (`:571-576`), and marker neutralization inside a preview (`:578-585`). Site 2 is pinned by `tests/rag/test_augment_refiner.py:140-188` (injection substitution and the sanitize-then-truncate order across the `per_chunk_chars` cut) and `:192-230` (a forged multi-line title stays on one line). What is genuinely unpinned is byte-exact rendering: no test asserts the `f"\n{i}. {preview}"` prefix or the newline flattening at site 3, and none asserts the exact `f"[{i}] {label}\n{text}"` bytes at site 2.
- Correction (Target Files list): the Issue lists `tests/rag/test_llm_client_timeout.py`, which does not exercise `refine_context` rendering; `refine_context` appears in `tests/rag/test_augment_refiner.py`, `tests/rag/test_pipeline_refiner_fallback.py`, and `tests/rag/test_pipeline_refiner_fallback_counters.py`, and the first is the site-2 rendering test file the list omits.
- Confirmed (caller chain and the settled limits): `scripts/rag/augment.py:91-97` passes `per_chunk_chars=self._cfg.refiner_max_chars_per_chunk` through `scripts/rag/pipeline_refiner.py:102-106` to `scripts/rag/llm_client.py:243,251`; the config value is 800 (`scripts/rag/config_resolution.py:87`, `scripts/rag/models_config.py:28`). `scripts/rag/pipeline_refiner.py:41` declares a `per_chunk_chars: int = 512` default that the pipeline call never uses - `piprev003`'s finding, which this Issue must not change.
- Confirmed (documentation shape): `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md:41` states "`_format_chunks` ... is the sole formatting implementation; both AugmentStage and the raw-chunk fallback in `RagPipeline.augment()` call it", `:43-47` print site 1's format, and `:56` carries a second three-site enumeration (`_format_chunks`, `RagLLM.refine_context`, `_build_rerank_prompt`) that the Issue's Documentation Impact does not list. `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md:64` is the invariant statement the Issue names, and `docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md:43-45` is the `rag.utils` helper inventory the new helper joins if it lands there.
- Additional docs consumers that stay accurate: `docs/91_security/security_01_architecture-and-trust-boundaries.md:73,177,180` name `sanitize_document()` as the mitigation "in `rag_03_05`", and `tests/integration/test_rag_turn_integration.py:18-24,336-340` describe sanitization "at each query-path chunk-to-prompt formatting site". Both remain true when the sanitizer moves behind a shared renderer called at those sites, so they are reference rows, not edit targets.
- Sequenced by the repository state: `piprev001` now has a Frozen Plan that rewrites `scripts/rag/pipeline.py:265` and `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md:41,45,50`. This Issue's Step 3 edits the same lines of the same page, so its Dependencies note becomes a hard ordering relation against that Plan rather than a suggestion. `tests/rag/test_rag_pipeline.py:16-22` already imports `_RAG_BLOCK_START`, `_RAG_BLOCK_END`, and `_format_chunks` directly from `rag.stages.augment`, so removing the `scripts/rag/pipeline.py:44-46` alias does not disturb the existing byte-level gate, and a new characterization file can use the same direct import.
- Narrowed design: the Issue's example signature `format_chunk_for_prompt(hit, *, max_chars, single_line, numbered)` cannot return byte-identical output for the three sites, because the label formats differ per site (`[Source: {label} | {url}]` at site 1, `[{i}] {label}` at site 2, none at site 3) and site 1 uses the sanitized url twice (label fallback and the `| {url}` field). The extractable common part is the content pipeline (sanitize, then truncate, then optionally flatten) and the label rule, not the whole line.
- Confirmed layering constraint: `scripts/rag/utils.py` imports only `shared.vector_validation` (`:15`) and `rag.models_result` (`:17`), and `RagHit` is a union alias (`scripts/shared/types.py:157` = `RawHit | MergedHit | RankedHit`), so a hit-typed parameter would force union attribute typing in the lowest layer. Helpers that take `content`, `title`, `url` strings need no new import in `scripts/rag/utils.py` and keep the 10 `lint-imports` contracts kept.
- Confirmed constant placement pattern: `scripts/rag/llm_prompts.py:300-316` is the module `__all__`, and it already exports private constants such as `_SUMMARIZE_INPUT_MAX_CHARS` (`:308`), which `scripts/rag/llm_client.py:46` imports. A `_RERANK_PREVIEW_CHARS` constant follows that pattern. No test asserts on any `__all__` list (`rg -n "__all__" tests/rag` returns nothing).
- Gate baselines at HEAD 7f878cd0fedc9ddde8692dce62d4445a2361b2d0: `uv run pytest tests/rag/test_rag_pipeline.py tests/rag/test_rag_stages.py tests/rag/test_rag_pipeline_stage.py tests/rag/test_rag_utils.py tests/rag/test_augment_integration.py tests/rag/test_augment_refiner.py -q` = 220 passed; `uv run python tools/check_module_size.py` = ALL OK; `PYTHONPATH=scripts uv run lint-imports` = 10 kept, 0 broken; `uv run python tools/check_contract_drift.py` = "No drift found"; `tools/check_docstrings_baseline.txt:221,222,230,236` already grandfather `rag/llm_client.py`, `rag/llm_prompts.py`, `rag/stages/augment.py`, and `rag/utils.py`.
- Consumer scan (`uv run python tools/scan_change_consumers.py --seed sanitize_document --seed _build_rerank_prompt --seed refine_context`): 22 `scripts/`, 52 test, 15 docs, and 9 ADR-citation candidates; all `scripts/` candidates are inside `rag/`. Testmon state: `.testmondata` 2.4 days old.
- Out-of-scope observation carried from `piprev001`: `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md:70` claims `SearchDiagnostics` carries a `result_source`, which `rg -n "result_source" scripts` does not find. That stale claim is not this Issue's target.

## Proposed Realization Approach
- Renderer location (the Issue's first `不明`): `scripts/rag/utils.py`. The sanitizers and the boundary markers already live there (`:56-135`), the invariant pages document `rag.utils` as the home of that contract (`docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md:43-45`), and `utils.py` is the lowest layer of `rag`, so all three sites can import the helper without a new intra-layer edge. Putting it in `scripts/rag/llm_prompts.py` would force `scripts/rag/stages/augment.py`, a stage module, to import the prompt-template module, coupling the stage loop to prompt shapes for no benefit.
- Renderer API (a deviation from the Issue's example, stated for approval): two helpers instead of one flag-matrix function. `format_chunk_content(content: str, *, max_chars: int | None = None, single_line: bool = False) -> str` performs sanitize, then truncate, then optional newline flattening, in that order. `chunk_label(title: str, url: str) -> tuple[str, str]` returns `(label, sanitized url)` for the label rule. Each site keeps its own f-string shape, so output bytes stay identical and the shared code holds only the parts the sites genuinely share.
- The 300 limit: declare `_RERANK_PREVIEW_CHARS: int = 300` in the `scripts/rag/llm_prompts.py` constant block beside `_SUMMARIZE_INPUT_MAX_CHARS` (`:68`) and add it to the module `__all__` (`:300-316`), following the existing private-constant pattern. Do not make it a `RagConfig` key: the Issue fixes the value, and a config key would require `scripts/rag/models_config.py`, `_DTO_FIELDS` and `_DEFAULTS_FOR_ALL` in `scripts/rag/config_resolution.py`, the config-ownership manifest, and configuration documentation for no behavior change.
- Whether the rerank prompt should carry labels (the Issue's third `不明`): keep the current unlabeled single-line preview. Byte-identical output is this Issue's own gate, and changing the scoring input is a retrieval-quality change that needs its own measurement.
- Order of work: characterization tests for all three byte shapes first, then the named constant, then the two helpers, then the three call-site conversions one at a time with the parity tests re-run after each, as the Issue's AI Implementation Instruction states.

## Traceability
- Finding: three query-time chunk-rendering sites with divergent label, truncation, and newline handling.
- Evidence: `scripts/rag/stages/augment.py:9-13,17-18,21-36`; `scripts/rag/llm_client.py:56,238-254`; `scripts/rag/llm_prompts.py:68,209-215`; `scripts/rag/utils.py:56-74,87-135`; `scripts/rag/pipeline_refiner.py:110-119`; `scripts/rag/augment.py:97`; `scripts/rag/config_resolution.py:87`; `tests/rag/test_rag_pipeline.py:150-300,599-603`; `tests/rag/test_rag_stages.py:1425-1439`; `tests/rag/test_rag_pipeline_stage.py:376-397`; `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md:41-45`; `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md:64`.
- Related done work: `ragrev00x` RAG review batch, `refactor_005`, `refactor_006` (RAG concern module merges).
- Related open issues: `piprev001`, `piprev003`, `piprev013`.
