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

## Traceability
- Finding: three query-time chunk-rendering sites with divergent label, truncation, and newline handling.
- Evidence: `scripts/rag/stages/augment.py:9-13,17-18,21-36`; `scripts/rag/llm_client.py:56,238-254`; `scripts/rag/llm_prompts.py:68,209-215`; `scripts/rag/utils.py:56-74,87-135`; `scripts/rag/pipeline_refiner.py:110-119`; `scripts/rag/augment.py:97`; `scripts/rag/config_resolution.py:87`; `tests/rag/test_rag_pipeline.py:150-300,599-603`; `tests/rag/test_rag_stages.py:1425-1439`; `tests/rag/test_rag_pipeline_stage.py:376-397`; `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md:41-45`; `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md:64`.
- Related done work: `ragrev00x` RAG review batch, `refactor_005`, `refactor_006` (RAG concern module merges).
- Related open issues: `piprev001`, `piprev003`, `piprev013`.
