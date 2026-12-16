## Goal
- Put the query-time chunk rendering rule (sanitize, then truncate, then optionally flatten, plus the title-or-url label rule) behind one shared implementation in `scripts/rag/utils.py`, keep the three output shapes byte-identical, and give the rerank preview length a declared name.

## Priority
High

## Scope
- **In-Scope**: a new characterization test file that pins the byte shape of all three renderings; `format_chunk_content` and `chunk_label` in `scripts/rag/utils.py`; `_RERANK_PREVIEW_CHARS: int = 300` in `scripts/rag/llm_prompts.py` and its `__all__`; converting `scripts/rag/llm_prompts.py:213`, `scripts/rag/llm_client.py:249-251`, and `scripts/rag/stages/augment.py:31-34` to call the shared helpers; unit coverage for the new helpers including a truncation boundary inside a marker string; documentation updates on three pages.
- **Out-of-Scope**: retuning 300, 800, `rag_top_k`, or `top_k_rerank`; adding a `RagConfig` key for the preview length; `summarize_tool_result` and its `[:200]` argument dump (`scripts/rag/llm_client.py:226`); the augment-stage dead field and the duplicated formatter call site; the refiner wrapper defaults (`scripts/rag/pipeline_refiner.py:41`); behavior of `sanitize_document`, `sanitize_field`, `sanitize_document_full`, `_MARKER_PATTERN`, `_MARKER_CATEGORY`, `RAG_BLOCK_START`, `RAG_BLOCK_END`; merging `scripts/rag/llm_prompts.py` into `scripts/rag/llm_client.py`; the stale `result_source` claim at `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md:70`.
- **Dependencies**: one hard ordering dependency, recorded as the `Depends on` bullet below.
  - **Depends on**: `plans/20261215-070915_piprev001_augment-stage-output-unread.md` | phase 10 | that Plan removes the second `_format_chunks` call at `scripts/rag/pipeline.py:265` and rewrites `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md:41,45,50`; landing this Plan first would pin a two-caller shape in the characterization test and collide with those exact doc lines.

## Background
Retrieved chunk content reaches an LLM prompt through three separate renderings. `_format_chunks` builds the injected block, `RagLLM.refine_context` builds the refiner prompt, and `_build_rerank_prompt` builds the rerank previews; each calls the sanitizers itself and each truncates and labels differently. `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md:64` and `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md:56` both state the sanitize-at-the-formatting-site invariant as three separate sites. The Issue records the finding; Step 2 verification confirmed the three sites and corrected its evidence details, recorded in the Issue's `## Adversarial Verification (2026-12-15)` section.

## Problem
The invariant has three definitions to maintain: a label-rule change must be made in `scripts/rag/stages/augment.py:31-33` and `scripts/rag/llm_client.py:249-250`, and a truncation-order change in `scripts/rag/llm_client.py:251` and `scripts/rag/llm_prompts.py:213`, with nothing in code or docs requiring them to stay aligned. The rerank prompt scores a 300-character single-line unlabeled preview while the refiner sees a labeled multi-line chunk of `refiner_max_chars_per_chunk` characters and the injected block is untruncated. The 300 is undeclared configuration: it is not in `RagConfig` (`scripts/rag/models_config.py:28`), `_DTO_FIELDS` (`scripts/rag/config_resolution.py:41-68`), or `_DEFAULTS_FOR_ALL` (`scripts/rag/config_resolution.py:72-103`).

## Reason for Change
The injection control the documentation describes has no single implementation point to audit, and one chunk-length limit is a config value, one is a magic number, and one is unlimited. Extracting the shared part keeps the sanitizer contract auditable in one file while the three shapes stay explicit.

## Implementation Intent
Extract only what the three sites genuinely share - the content pipeline order and the label rule - into `scripts/rag/utils.py`, and let each site keep its own f-string shape so every output byte stays the same. Name the rerank preview limit instead of repeating a literal. Do not merge the three shapes into one rendering.

## Requirements
- `REQ-001`: Create `tests/rag/test_chunk_rendering_shapes.py`, importing `_format_chunks` from `rag.stages.augment` directly the way `tests/rag/test_rag_pipeline.py:16-22` does, with one fixed multi-line `content`, `title`, and `url` per site and assert the exact current output bytes of all three renderings, including site 3's `f"\n{i}. {preview}"` prefix and newline flattening and site 2's `f"[{i}] {label}\n{text}"` prefix. These tests MUST pass against the current code before any source file changes.
- `REQ-002`: Add `_RERANK_PREVIEW_CHARS: int = 300` to the `scripts/rag/llm_prompts.py` constant block beside `_SUMMARIZE_INPUT_MAX_CHARS` (`:68`) with a comment naming it the per-item rerank preview character budget, add it to the module `__all__` (`:300-316`), and use it at the preview slice; the value stays 300.
- `REQ-003`: Add `format_chunk_content(content: str, *, max_chars: int | None = None, single_line: bool = False) -> str` to `scripts/rag/utils.py`: `sanitize_document` first, then truncation to `max_chars` when it is not `None`, then newline flattening only when `single_line` is true, in that order, with a docstring that states the order is the contract.
- `REQ-004`: Add `chunk_label(title: str, url: str) -> tuple[str, str]` to `scripts/rag/utils.py`: sanitize both fields with `sanitize_field`, return `(title or url, sanitized url)`, so the label rule is defined once.
- `REQ-005`: Convert `scripts/rag/llm_prompts.py` to build the preview with `format_chunk_content(chunk.content, max_chars=_RERANK_PREVIEW_CHARS, single_line=True)` and keep the `f"\n{i}. {preview}"` line unchanged; drop the `sanitize_document` import if nothing else in the module uses it.
- `REQ-006`: Convert `scripts/rag/llm_client.py:249-251` to `label, _url = chunk_label(c.title or "", c.url or "")` plus `text = format_chunk_content(c.content, max_chars=per_chunk_chars)` and keep `f"[{i}] {label}\n{text}"`; drop the `sanitize_document, sanitize_field` import at `:56` if nothing else in the module uses them.
- `REQ-007`: Convert `scripts/rag/stages/augment.py:31-34` to `label, url = chunk_label(c.title or "", c.url or "")` plus `f"[Source: {label} | {url}]\n{format_chunk_content(c.content)}"`; keep the `_RAG_BLOCK_START` / `_RAG_BLOCK_END` aliases (`:17-18`), the empty-input block, the `Content`-only rule, and the `[Source: ...]` wrapper; import `chunk_label` and `format_chunk_content` from `rag.utils` in place of `sanitize_document` and `sanitize_field`.
- `REQ-008`: Add unit coverage for the two helpers in `tests/rag/test_rag_utils.py`: default arguments leave content untruncated and keep newlines, `max_chars` truncates after sanitization, `single_line` flattens only after truncation, a marker string straddling the truncation boundary leaves no raw marker, and `chunk_label` falls back to the sanitized url when the sanitized title is empty.
- `REQ-009`: Update the three documentation pages so the invariant names one implementation point with three shapes rather than three sanitizing sites.
- `REQ-010`: Preserve `sanitize_document`, `sanitize_field`, `sanitize_document_full`, `_MARKER_PATTERN`, `_MARKER_CATEGORY`, `RAG_BLOCK_START`, `RAG_BLOCK_END`, the `sanitize_document_full` call in the refined path (`scripts/rag/pipeline_refiner.py:110`), `refiner_max_chars_per_chunk` (800), the unused `per_chunk_chars: int = 512` default in `scripts/rag/pipeline_refiner.py:41`, and `summarize_tool_result` with its `_SUMMARIZE_INPUT_MAX_CHARS`.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/rag/utils.py` | Modify: add `format_chunk_content` and `chunk_label` below the sanitizer definitions | The sanitizers and the boundary markers already live here and this is the lowest `rag` layer, so all three sites can share the rule without a new intra-layer edge | REQ-003, REQ-004; AC-1, AC-3, AC-4, AC-8 | `scripts/rag/utils.py:56-135` holds the markers and the three sanitizers; imports are only `shared.vector_validation` (`:15`) and `rag.models_result` (`:17`) (checked in Step 2) | `tests/rag/test_rag_utils.py` | Verified |
| `scripts/rag/llm_prompts.py` | Modify: add the named preview constant and `__all__` entry, convert the preview build at `:213` to the shared helper, and drop the `sanitize_document` import if unused | The 300 literal is undeclared configuration and this site re-implements the sanitize-then-truncate-then-flatten order | REQ-002, REQ-005, REQ-010; AC-1, AC-2, AC-5, AC-8 | `scripts/rag/llm_prompts.py:38` imports `sanitize_document`; `:211-214` builds the preview; `:300-316` is `__all__` and already exports `_SUMMARIZE_INPUT_MAX_CHARS` (`:308`) (checked in Step 2) | `tests/rag/test_rag_pipeline.py`, `tests/rag/test_rerank_validation.py` | Verified |
| `scripts/rag/llm_client.py` | Modify: convert the refiner prompt loop at `:249-251` to the shared helpers and drop the `sanitize_document, sanitize_field` import at `:56` if unused | This site repeats site 1's label rule verbatim and its own sanitize-then-truncate order | REQ-006, REQ-010; AC-1, AC-2, AC-5, AC-8 | `scripts/rag/llm_client.py:247-253` renders `f"[{i}] {label}\n{text}"` with `text = sanitize_document(c.content)[:per_chunk_chars]` (`:251`) (checked in Step 2) | `tests/rag/test_augment_refiner.py`, `tests/rag/test_pipeline_refiner_fallback.py` | Verified |
| `scripts/rag/stages/augment.py` | Modify: convert the block builder at `:31-34` to the shared helpers and swap the sanitizer imports for the helper imports | Site 1 is the canonical rendering named by the docs and must call the shared rule too | REQ-007, REQ-010; AC-1, AC-2, AC-6, AC-8 | `scripts/rag/stages/augment.py:8-13` imports `sanitize_document, sanitize_field`; `:31-34` builds the `[Source: ...]` block; `:17-18` are the marker aliases (checked in Step 2) | `tests/rag/test_rag_pipeline.py`, `tests/rag/test_rag_stages.py`, `tests/rag/test_rag_pipeline_stage.py` | Verified |
| `tests/rag/test_chunk_rendering_shapes.py` | Create the characterization file that pins the three current output shapes | The refactor is byte-preserving, so the shapes must be pinned before anything moves; no existing test asserts site 3's prefix or flattening | REQ-001; AC-1, AC-2 | `tests/rag/test_rag_pipeline.py:545-589` pins the 300 budget but not the rendering; `tests/rag/test_augment_refiner.py:140-188` pins site 2 sanitization only (checked in Step 2) | `tests/rag/test_chunk_rendering_shapes.py` | Verified |
| `tests/rag/test_rag_utils.py` | Modify: add the helper unit tests, including the truncation boundary inside a marker string | The new helpers are the single implementation point of a security-adjacent order and need direct coverage at that layer | REQ-008; AC-3, AC-4, AC-7 | `tests/rag/test_rag_utils.py:11-16` imports from `rag.utils` and the file has no marker-boundary truncation case (checked in Step 2) | `tests/rag/test_rag_utils.py` | Verified |
| `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md` | Modify: rewrite the `:64` invariant paragraph so it names the shared implementation point and the three shapes it produces | The page currently enumerates three sites that each sanitize | REQ-009; AC-6, AC-8 | `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md:64` names `refine_context`, `_build_rerank_prompt`, and `_format_chunks` (checked in Step 2) | `tests/rag/test_rag_pipeline.py` | Verified |
| `docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md` | Modify: add the two new `rag.utils` helpers to the shared-utilities inventory | The helper inventory documents `rag.utils` functions and must list the new ones | REQ-009; AC-6, AC-8 | `docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md:28` is the `Shared Utilities Detail` section and `:43-45` document the three sanitizers (checked in Step 2) | `tests/rag/test_rag_utils.py` | Verified |
| `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md` | Modify: rewrite `:41`, `:43`, `:46`, and `:56` so the sole-implementation claim names the shared renderer and the three shapes are recorded as intentional | Two pages carry the invariant and this page also carries the "sole formatting implementation" claim the Issue names | REQ-009; AC-6, AC-8 | `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md:41` states `_format_chunks` is the sole formatting implementation and `:56` enumerates the three sites (checked in Step 2) | `tests/rag/test_rag_pipeline_stage.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/rag/pipeline_refiner.py` | `:102-119` is the refined path that must keep calling `sanitize_document_full`, and `:41` holds the unused `per_chunk_chars` default this Plan must not change | REQ-010 |
| `scripts/rag/augment.py` | `:91-97` supplies `per_chunk_chars` from `refiner_max_chars_per_chunk`; the value flow must stay unchanged | REQ-010 |
| `scripts/rag/config_resolution.py` | `:87` fixes `refiner_max_chars_per_chunk` at 800 and `:41-68` and `:72-103` show why the preview limit is not a config key | REQ-002, REQ-010 |
| `scripts/rag/models_config.py` | `:28` is the `RagConfig` field list that this Plan must not extend | REQ-002 |
| `scripts/shared/types.py` | `:157` defines `RagHit` as a union of three dataclasses, which is why the helpers take `content`, `title`, and `url` strings instead of a hit object | REQ-003, REQ-004 |
| `tests/rag/test_rag_pipeline.py` | `:545-589` pins the rerank 300 budget and sanitize-before-truncate order and `:592-611` is the golden parity class; both must keep passing unchanged | REQ-001, REQ-005 |
| `tests/rag/test_augment_refiner.py` | `:140-230` are the site-2 request-body pins that must keep passing unchanged and supply the capture-LLM pattern the new characterization file reuses | REQ-001, REQ-006 |
| `tests/rag/test_rag_stages.py` | `:1425-1439` assert the injected block's markers and content and must pass unchanged | REQ-007 |
| `tests/rag/test_rag_pipeline_stage.py` | `:362-397` assert the augment stage's produced block through `ctx.augment_result`, including `test_augment_stage_content_only_invariant`, which `registry/manifests/invariant_coverage.yaml:466` cites, and must pass unchanged | REQ-007 |
| `tests/rag/test_augment_integration.py` | Drives the full augment path end to end and is part of the impact set named by the Issue | REQ-005, REQ-006, REQ-007 |
| `tests/integration/test_rag_turn_integration.py` | `:18-24` and `:336-340` describe sanitization at the three formatting sites; their prose stays true after the extraction, so they are read, not edited | REQ-009 |
| `docs/91_security/security_01_architecture-and-trust-boundaries.md` | `:73,177,180` name `sanitize_document()` as the RAG trust-boundary mitigation and must stay accurate after the docs edits | REQ-009 |
| `docs/10_adr/adr_02_06_009_rag-fts5-text-separation.md` | `:227-231` cite the format-chunks and augment-stage tests as ADR invariant tests that this Plan must keep passing under their current names | REQ-001, REQ-007 |
| `registry/manifests/invariant_coverage.yaml` | `:466` cites `tests/rag/test_rag_pipeline_stage.py::TestAugmentStage::test_augment_stage_content_only_invariant`, which must keep its name and passing state | REQ-007 |
| `skills/DESIGN.md` | The Shared Vocabulary and import-layer contract decide that `scripts/rag/utils.py` may not import from `rag.llm_prompts` or `rag.llm_client` | REQ-003, REQ-004 |

## Acceptance Criteria
- AC-1 (REQ-001 to REQ-007): `tests/rag/test_chunk_rendering_shapes.py` passes unchanged before and after the refactor, and `tests/rag/test_rag_pipeline.py::TestFormatChunksGoldenParity::test_format_chunks_output_golden_parity` passes byte for byte.
- AC-2 (REQ-005 to REQ-007): `rg -n "sanitize_document\(|sanitize_field\(" scripts/rag/stages/augment.py scripts/rag/llm_client.py scripts/rag/llm_prompts.py` returns no match, and `rg -n "sanitize_document\(|chunk_label\(|format_chunk_content\(" scripts/rag` shows the calls only in `scripts/rag/utils.py` plus the three converted sites.
- AC-3 (REQ-003, REQ-008): a case where a boundary marker straddles the `max_chars` cut leaves no raw `[RAG_CONTEXT_START]` or `[RAG_CONTEXT_END]` in the helper's output, proving sanitization runs before truncation.
- AC-4 (REQ-003, REQ-004, REQ-008): `format_chunk_content` with no `max_chars` returns untruncated content with newlines intact, and with `single_line=True` flattens after truncation; `chunk_label` returns the sanitized url when the sanitized title is empty.
- AC-5 (REQ-002): `rg -n "\[:300\]" scripts/rag` returns no match and `_RERANK_PREVIEW_CHARS` appears in the `scripts/rag/llm_prompts.py` constant block and in `__all__`.
- AC-6 (REQ-009): `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md` names the shared implementation point instead of three sanitizing sites, `docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md` lists the two helpers, and `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md` no longer claims `_format_chunks` is reached by two pipeline call sites.
- AC-7 (REQ-001, REQ-008, and the whole change): `uv run pytest tests/rag/test_rag_pipeline.py tests/rag/test_rag_stages.py tests/rag/test_rag_pipeline_stage.py tests/rag/test_rag_utils.py tests/rag/test_augment_integration.py tests/rag/test_augment_refiner.py tests/rag/test_chunk_rendering_shapes.py -q` passes with no assertion removed or weakened.
- AC-8 (all Requirements): `uv run ruff check .` reports no unused import in the three converted modules, `uv run mypy scripts` passes, `PYTHONPATH=scripts uv run lint-imports` reports 10 contracts kept and 0 broken, and the `rules/toolchain.md` section 7 diff-cover sequence reports coverage at or above the 90% threshold.

## Tests
- REQ-001, REQ-005 to REQ-007: `tests/rag/test_chunk_rendering_shapes.py` - one fixed fixture per site asserting the exact rendered string, run before the source changes and again after each conversion.
- REQ-003, REQ-004, REQ-008: new unit cases in `tests/rag/test_rag_utils.py` for truncation order, marker straddling, newline flattening, and the label fallback.
- REQ-005: keep `tests/rag/test_rag_pipeline.py:545-589` (rerank 300 budget, straddling cut, marker neutralization) unchanged as the site-3 gate.
- REQ-006: keep `tests/rag/test_augment_refiner.py:140-230` unchanged as the site-2 gate.
- REQ-007: keep `tests/rag/test_rag_pipeline.py::TestFormatChunksGoldenParity`, `tests/rag/test_rag_stages.py:1425-1439`, and `tests/rag/test_rag_pipeline_stage.py:362-397` unchanged as the site-1 gate.
- Impact set: `uv run pytest tests/rag/test_rag_pipeline.py tests/rag/test_rag_stages.py tests/rag/test_rag_pipeline_stage.py tests/rag/test_rag_utils.py tests/rag/test_augment_integration.py tests/rag/test_augment_refiner.py tests/rag/test_chunk_rendering_shapes.py -q`, plus `uv run python .github/run_cited_adr_tests.py` in the CI gate run for the ADR-cited tests.

## Documentation Impact
Required. The task rows are "RAG rerank validation and context-trust boundary" in `docs/00_index.md`'s Document References by Task table (`docs/00_index.md:184`: `21_rag/rag_03_06_query_pipeline-helpers-and-cache.md` + `21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md`) and "RAG stage status / diagnostics / error handling" (`docs/00_index.md:183`: `21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md` + `21_rag/rag_03_05_query_pipeline-augment-stages.md` + `21_rag/rag_05_04-error-handling-reference.md`). REQ-009 drives the edits in `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md`, `docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md`, and `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md`. `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md`, `docs/21_rag/rag_05_04-error-handling-reference.md`, and `docs/91_security/security_01_architecture-and-trust-boundaries.md` are read for consistency and need no edit because `sanitize_document()` remains the sanitizer the shared helper calls. The generated RAG reference content is configuration tables only (`tools/generate_reference_table.py:132`), so `uv run python tools/generate_reference_table.py --check` must stay clean without a manual regeneration.

## Assumptions
- The shared implementation goes in `scripts/rag/utils.py`, and the API is two helpers rather than the Issue's single flag-matrix function; both choices are recorded with their rejected alternatives in `Design` and follow the Issue's recommendation to keep three explicit shapes.
- Output bytes at all three sites stay identical; the characterization file is written against the current code and is never edited to accommodate a conversion.
- `scripts/rag/utils.py` needs no new import to host the helpers, because both take `str` arguments (`scripts/shared/types.py:157` makes a hit-typed parameter a union), verified in Step 2.
- The three sanitizer functions and the marker constants keep their current behavior, so the grandfathered docstring rows `tools/check_docstrings_baseline.txt:221,222,230,236` stay untouched.
- Step 8b overlap judgment (sequencing dependency): the piprev001 Frozen Plan also targets `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md`, and both Plans write the page's `:41`. That Plan rewrites the sentence that names the call sites reaching `_format_chunks`; this Plan rewrites the sentence that names the implementation behind it. The designs do not contradict, so the relation is ordering, and the `Depends on` bullet in `Scope` gates this Plan until that Plan's last documentation step (10) lands, with the page re-read at this Plan's Phase 10 rather than assumed.
- Step 8b overlap judgment (compatible): the same Plan also targets `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md` at `:68-70` and states in its own Implementation step 10 that the sanitization invariant text at `:64` stays untouched, which is the only line this Plan edits on that page. The two edits are disjoint and need no ordering beyond the shared baseline.
- The piprev001 Plan's `tests/rag/test_rag_pipeline.py` edits are therefore present in the base of this Plan's diff, including its `PipelineRunResult` construction updates.
- The piprev003 Issue's refiner-wrapper restructuring touches `scripts/rag/llm_client.py:238-262` from the outside while this Plan edits only `:249-251`, so no ordering edge is recorded in `Scope`: this Plan is frozen first, and whichever Plan is written second against that region records the dependency and rebases. `tests/rag/test_augment_refiner.py` is the gate both sides share.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the 300-character rerank preview is a deliberate cost control or an inherited literal | No document records it and no config key exposes it; `scripts/rag/llm_prompts.py:58` shows a same-valued token budget for a different call | Keep the value and give it a name, which is what this Plan does; retuning needs a retrieval-quality measurement in a separate Issue | False |
| UNK-02 | Whether the rerank prompt should carry chunk labels | No document or test records the scoring-side intent; the current tests pin unlabeled previews | Keep the current shape, which AC-1 and AC-2 pin; adding labels is a retrieval change outside this Plan | False |
| UNK-03 | Whether the owner accepts the two-helper API instead of the Issue's single `format_chunk_for_prompt` function | No recorded owner decision; the Issue names its example as "for example" | This Plan adopts the two helpers for the reasons in `Design`; a later amendment can wrap them in one function without changing the call sites' behavior | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/rag/utils.py` | Modify | High | 2 | High (80% single author) | not applicable (rsynced) |
| `scripts/rag/llm_prompts.py` | Modify | Medium | 2 | High (89% single author) | not applicable (rsynced) |
| `scripts/rag/llm_client.py` | Modify | High | 2 | High (91% single author) | not applicable (rsynced) |
| `scripts/rag/stages/augment.py` | Modify | Medium | 1 | High (94% single author) | not applicable (rsynced) |
| `tests/rag/test_chunk_rendering_shapes.py` | Create | Low | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tests/rag/test_rag_utils.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |

## Design
**Path classification**: Path B. Nine target rows across three layers plus a new test file, a shared-helper extraction that three modules call, an owner decision the Issue left `不明`, and a hard ordering dependency on another Frozen Plan.

**Design decision 1 (where the shared rule lives - the Issue's first `不明`).**
- **Decision**: `scripts/rag/utils.py`, as `format_chunk_content` and `chunk_label`.
- **Alternatives considered**: `scripts/rag/llm_prompts.py` beside the prompt templates - rejected because it would force `scripts/rag/stages/augment.py`, a stage module, to import the prompt-template module, adding a stage-to-prompts edge for logic that is not a template; a new `scripts/rag/rendering.py` module - rejected because it splits the sanitizer call order away from the sanitizers it calls and would become a 1 KB module that `piprev013` would have to merge back.
- **Compatibility impact**: no call-site signature changes outside the three modules; `scripts/rag/utils.py` gains two public functions and keeps its imports (`shared.vector_validation` at `:15`, `rag.models_result` at `:17`), so no `lint-imports` contract changes.
- **Reversibility**: one commit; deleting the two helpers and restoring the three inline renderings returns the previous state with no data or config migration.

**Design decision 2 (API shape - the Issue's example signature).**
- **Decision**: two helpers that each cover one shared rule, with each site keeping its own f-string shape.
- **Alternatives considered**: the Issue's `format_chunk_for_prompt(hit, *, max_chars, single_line, numbered)` - rejected because the three label formats (`[Source: {label} | {url}]`, `[{i}] {label}`, none) cannot be produced by one return value without a template parameter, and site 1 uses the sanitized url twice, so the function would either return a partial string the caller must re-wrap or grow a parameter per site. A class hierarchy of per-site renderers - rejected as an oversized design for two shared rules and contrary to `skills/DESIGN.md` Avoid implementation-reference duplication.
- **Compatibility impact**: `scripts/rag/utils.py`'s public surface grows by two functions; `RagHit` is a union alias (`scripts/shared/types.py:157`), so the helpers take `str` arguments and work for `RawHit`, `MergedHit`, and `RankedHit` call sites without union attribute typing.
- **Reversibility**: the helpers have no state and no callers outside `rag`; collapsing them back into the call sites is a mechanical revert.

**Design decision 3 (how the 300 limit is declared).**
- **Decision**: `_RERANK_PREVIEW_CHARS: int = 300` in the `scripts/rag/llm_prompts.py` constant block (`:68` neighborhood) and in `__all__` (`:300-316`).
- **Alternatives considered**: a `RagConfig` key - rejected because the Issue fixes the value and a config key would require `scripts/rag/models_config.py`, `_DTO_FIELDS` and `_DEFAULTS_FOR_ALL` in `scripts/rag/config_resolution.py`, the `registry/manifests/config_ownership.yaml` manifest, and configuration documentation; reusing `_MQE_MAX_TOKENS` (`:58`) - rejected because that constant counts completion tokens for a different LLM call and reusing it would couple two unrelated budgets that happen to share the value 300.
- **Compatibility impact**: none for callers; `scripts/rag/llm_client.py` does not need the new constant, and no test asserts on `__all__` contents (`rg -n "__all__" tests/rag` returns nothing).
- **Reversibility**: constant declaration and one slice expression.

**Consumer scan** (`uv run python tools/scan_change_consumers.py --seed sanitize_document --seed _build_rerank_prompt --seed refine_context`: 22 `scripts/`, 52 test, 15 docs, 9 ADR-citation candidates; testmon state: `.testmondata` 2.4 days old):
- target rows: `scripts/rag/utils.py`, `scripts/rag/llm_prompts.py`, `scripts/rag/llm_client.py`, `scripts/rag/stages/augment.py`, `tests/rag/test_rag_utils.py`, `tests/rag/test_chunk_rendering_shapes.py`, and the three docs pages named in Documentation Impact.
- reference rows: `tests/rag/test_rag_pipeline.py`, `tests/rag/test_rag_stages.py`, `tests/rag/test_rag_pipeline_stage.py`, `tests/rag/test_augment_refiner.py`, `tests/rag/test_augment_integration.py`, `tests/rag/test_rerank_validation.py`, `tests/rag/test_pipeline_refiner_fallback.py`, `tests/rag/ingestion/test_chunk_splitter.py`, `tests/integration/test_rag_turn_integration.py`, `docs/21_rag/rag_03_01_query_pipeline-overview.md`, `docs/91_security/security_01_architecture-and-trust-boundaries.md`, `docs/10_adr/adr_01_index.md`, `docs/10_adr/adr_02_06_009_rag-fts5-text-separation.md`, `registry/manifests/invariant_coverage.yaml`.
- not affected: `scripts/rag/pipeline_refiner.py` (its `sanitize_document_full` call at `:110` is the audit variant and stays); `scripts/rag/repository.py` and the ingestion modules (`rg -n "sanitize_document\(" scripts/rag` shows no ingestion call); `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py` (formats no chunks itself; it forwards `augment()`'s string).

**Predictable fallout check.**
- Module size: `wc -c` reports `scripts/rag/utils.py` 7822 B, `scripts/rag/llm_prompts.py` 12643 B, `scripts/rag/llm_client.py` 11791 B, `scripts/rag/stages/augment.py` 2048 B against the 32768 B gate, and `uv run python tools/check_module_size.py` reports ALL OK. The two helpers add well under 1 KB, so no split row is needed; none of these files is a `piprev013` merge candidate.
- Skill size: N/A: no covered instruction file changes.
- Pinned counts: no test asserts on any `__all__` list, and no test counts `rag.utils` functions. The count-sensitive names are the four ADR-cited tests (`tests/rag/test_rag_pipeline.py::TestFormatChunksDesign2::test_content_appears_in_output`, `::test_normalized_content_does_not_appear`, `::test_real_normalized_content_attribute_excluded`, `tests/rag/test_rag_pipeline_stage.py::TestAugmentStage::test_augment_stage_content_only_invariant`), which this Plan does not rename or delete; `registry/manifests/invariant_coverage.yaml:466` and `.github/run_cited_adr_tests.py` enforce them.
- Tool inventory: N/A: no `tools/*.py` added or removed.
- Generated blocks: `tools/generate_reference_table.py:132` generates RAG configuration tables only, so the new helper names do not appear in a generated block; `uv run python tools/generate_reference_table.py --check` must stay clean, and `tools/check_docstrings_baseline.txt` grandfathering is unaffected because no existing docstring is removed.

**Architecture analysis.** After the change the import edges are: `rag.stages.augment` → `rag.utils` (unchanged edge, different symbols), `rag.llm_prompts` → `rag.utils` (unchanged edge, `sanitize_document` import drops because the call moves), `rag.llm_client` → `rag.utils` (unchanged edge, `sanitize_document, sanitize_field` imports drop), and `rag.llm_client` → `rag.llm_prompts` (unchanged). No new edge is created, no cycle is introduced, and the import-layer contract in `skills/DESIGN.md` holds because `rag.utils` imports nothing from `rag.llm_prompts` or `rag.llm_client`. Existing-pattern check (ast-grep): N/A: the design adds two module-level functions and introduces no new `Protocol`, `abc.ABC`, or base-class hierarchy.

**Dependency graphing.** Files requiring changes: the nine rows of `Implementation Target Files`. Verified call structure: `_build_rerank_prompt` is called only at `scripts/rag/llm_client.py:190` and exported in `scripts/rag/llm_prompts.py:315`; `RagLLM.refine_context` is called only at `scripts/rag/pipeline_refiner.py:102-106`; `_format_chunks` is called at `scripts/rag/stages/augment.py:54` and, until the dependency lands, at `scripts/rag/pipeline.py:265` through the alias imported at `scripts/rag/pipeline.py:44-46`.

**Historical analysis.** Churn and bus factor come from `uv run python tools/fill_affected_areas.py` in the `Affected areas` table. `scripts/rag/utils.py` and `scripts/rag/llm_client.py` carry the highest blast radius because every query-time render passes through them. The three sites were last touched by the RAG concern-module merges recorded in the Issue's Related done work (`refactor_005`, `refactor_006`), which moved the formatter into `scripts/rag/stages/augment.py` without moving the shared rule, which is how three shapes survived in one package.

**Validation quality baseline.** `uv run radon cc` on the four touched source modules reports their highest complexities as `_format_chunks` B(6), `sanitize_document_full` A(4), and `_build_rerank_prompt` A(3); this change adds no branch to any of them and moves work into two new single-purpose functions. `uv run vulture scripts/rag/llm_prompts.py scripts/rag/llm_client.py scripts/rag/stages/augment.py scripts/rag/utils.py --min-confidence 80` reports no finding in the modules this Plan edits after the conversions remove the now-unused sanitizer imports. `uv run bandit -q -r` on the four modules reports no issues. The diff-coverage baseline is the `rules/toolchain.md` section 7 sequence, and this Plan requires reaching that document's 90% threshold.

**Operational dependency inspection.** `ss -ltnH` on this dev host lists no listener for the rag-pipeline MCP server and `/opt/llm/rag.sqlite` does not exist, so the `fuser` database-lock check was not run: nothing on this host holds the pipeline. No dependency upgrade is planned, so `pip-audit` is not applicable. Production restart is the deploy hand-off in Implementation step 10.

**Persisted schema check**: N/A: no DDL, schema version, or migration - the change is in-process prompt construction.

## Implementation steps
1. **Phase 1: Pin the three shapes**
   - [ ] Create `tests/rag/test_chunk_rendering_shapes.py` with the fixed fixtures and the three byte-exact assertions, plus the marker-straddling preview case, and confirm it passes against the unmodified source (REQ-001; `tests/rag/test_chunk_rendering_shapes.py`)
2. **Phase 2: Name the preview limit**
   - [ ] Add `_RERANK_PREVIEW_CHARS: int = 300` to the constant block beside `_SUMMARIZE_INPUT_MAX_CHARS` and to `__all__`, and use it in the preview slice (REQ-002; `scripts/rag/llm_prompts.py`)
3. **Phase 3: Add the shared rules**
   - [ ] Add `format_chunk_content` and `chunk_label` below `sanitize_document_full` with docstrings that state the sanitize-then-truncate-then-flatten order (REQ-003, REQ-004; `scripts/rag/utils.py`)
4. **Phase 4: Unit-cover the helpers**
   - [ ] Add the truncation-order, marker-straddling, flattening, and label-fallback cases (REQ-008; `tests/rag/test_rag_utils.py`)
5. **Phase 5: Convert the rerank site**
   - [ ] Build the preview through `format_chunk_content(chunk.content, max_chars=_RERANK_PREVIEW_CHARS, single_line=True)`, keep `f"\n{i}. {preview}"`, and drop the unused `sanitize_document` import (REQ-005, REQ-010; `scripts/rag/llm_prompts.py`)
6. **Phase 6: Convert the refiner site**
   - [ ] Build the refiner items through `chunk_label` and `format_chunk_content(..., max_chars=per_chunk_chars)`, keep `f"[{i}] {label}\n{text}"`, and drop the unused `sanitize_document, sanitize_field` import at `:56` (REQ-006, REQ-010; `scripts/rag/llm_client.py`)
7. **Phase 7: Convert the augment site**
   - [ ] Build each block through `chunk_label` and `format_chunk_content(c.content)`, keep the `[Source: {label} | {url}]` wrapper, the `\n\n---\n\n` join, the marker wrap, the empty-input block, and the `:17-18` aliases, and swap the imports (REQ-007, REQ-010; `scripts/rag/stages/augment.py`)
8. **Phase 8: Record the invariant in the helper documentation**
   - [ ] Rewrite the `:64` invariant paragraph so it names the shared implementation point and the three shapes it produces (REQ-009; `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md`)
9. **Phase 9: Record the helpers in the utilities inventory**
   - [ ] Add `format_chunk_content` and `chunk_label` to the Shared Utilities Detail section with their contracts (REQ-009; `docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md`)
10. **Phase 10: Record the shapes in the augment-stage page**
   - [ ] Update `:41`, `:43`, `:46`, and `:56` so the sole-implementation claim names the shared renderer and the three shapes are recorded as intentional divergence (REQ-009; `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md`)
11. **Phase 11: Verification and deployment hand-off**
   - [ ] Run `uv run python tools/run_validation_gates.py --full`, which covers ruff, mypy, the filtered test suite with `--cov`, `coverage xml`, the diff-cover gate, `lint-imports`, `check_module_size.py`, `check_docstrings.py`, `generate_reference_table.py --check`, and the ADR cited-test run; then hand off to `skills/deploy/SKILL.md` (rsync of the changed `scripts/` and `docs/` files, rag-pipeline MCP server restart) with the prerequisite that the change is committed and pushed first and that deploying is the user's decision (REQ-001 to REQ-010; `scripts/rag/utils.py`, `scripts/rag/llm_client.py`, `scripts/rag/llm_prompts.py`, `scripts/rag/stages/augment.py`)

### Release units
**Unit**: shared-chunk-rendering extraction | **Phases**: 1, 2, 3, 4, 5, 6, 7 | **Reason**: the characterization file is only meaningful if it is written against the unmodified source, and each converted call site depends on the helpers existing in `scripts/rag/utils.py`, so Phases 5-7 cannot pass `uv run mypy scripts` or the parity tests before Phases 1-4 land; landing them separately leaves a module that calls a helper that does not exist.

**Unit**: rendering documentation | **Phases**: 8, 9, 10 | **Reason**: the three pages describe the same invariant, so a partial update leaves `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md` naming three sanitizing sites while `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md` names one implementation point, and AC-6 fails until all three land together.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/rag/test_chunk_rendering_shapes.py` | Characterization baseline before any source edit | `uv run pytest tests/rag/test_chunk_rendering_shapes.py -q` | Passes against unmodified `scripts/rag`, then passes unchanged after Phases 5-7 |
| `scripts/rag/utils.py` | Helper unit tests | `uv run pytest tests/rag/test_rag_utils.py -q` | New cases pass; sanitization before truncation is proven by the marker-straddling case |
| `scripts/rag/llm_prompts.py` | Site-3 byte parity and preview budget | `uv run pytest tests/rag/test_rag_pipeline.py -q` | `TestBuildRerankPromptSanitization` and `TestFormatChunksGoldenParity` pass unchanged; `rg -n "\[:300\]" scripts/rag` returns no match |
| `scripts/rag/llm_client.py` | Site-2 request-body parity | `uv run pytest tests/rag/test_augment_refiner.py tests/rag/test_pipeline_refiner_fallback.py -q` | Captured prompt body bytes unchanged; straddling-cut case passes |
| `scripts/rag/stages/augment.py` | Site-1 block parity | `uv run pytest tests/rag/test_rag_stages.py tests/rag/test_rag_pipeline_stage.py tests/rag/test_augment_integration.py -q` | Block markers and content unchanged; empty-input block still `[RAG_CONTEXT_START]\n\n[RAG_CONTEXT_END]` |
| `scripts/rag/` whole change | Unused-import and type check | `uv run ruff check .` then `uv run mypy scripts` | Clean; no unused `sanitize_document` or `sanitize_field` import remains in the three converted modules |
| `scripts/rag/` boundary | Import contract | `PYTHONPATH=scripts uv run lint-imports` | 10 contracts kept, 0 broken |
| whole change | Full gate sequence and diff coverage | `uv run python tools/run_validation_gates.py --full` | All gates green; diff-cover at or above the 90% threshold |
| `docs/21_rag/` generated content | Generated-reference drift | `uv run python tools/generate_reference_table.py --check` | No drift: RAG generated content is configuration tables only |
| ADR-cited invariant tests | Blocking CI invariant run | `uv run python .github/run_cited_adr_tests.py` | The cited format-chunks and augment-stage tests still exist and pass |

## Risks
- **Risk**: a conversion changes an output byte and the refactor silently alters what the LLM sees. → **Mitigation**: `tests/rag/test_chunk_rendering_shapes.py` is written first and never edited to accommodate a conversion; per the Issue's instruction, a failing parity test means reverting that conversion and re-deriving the shape argument.
- **Risk**: moving the order into a helper makes it easier to truncate before sanitizing later, which can cut a marker in half and defeat `_MARKER_PATTERN`. → **Mitigation**: AC-3 pins the marker-straddling case at the helper layer, and the helper docstring states the order as its contract.
- **Risk**: dropping the sanitizer imports breaks a module that still needs them. → **Mitigation**: `rg -n "sanitize_document\(|sanitize_field\(" scripts/rag` after each conversion (AC-2) plus `uv run ruff check .` (AC-8) report any remaining use or leftover import.
- **Risk**: `scripts/rag/utils.py` is imported by the ingestion path as well, so a helper placed there becomes reachable from indexing code that must not sanitize corpus text at write time. → **Mitigation**: the helpers are additive and no ingestion module is edited; `rg -n "sanitize_document\(" scripts/rag` confirms no ingestion call exists today, and `tests/rag/ingestion/test_chunk_splitter.py` runs in the full-suite gate unchanged.
- **Risk**: the docs pages land out of order with the dependency Plan and restate a call site that no longer exists. → **Mitigation**: the `Depends on` bullet gates this Plan until the piprev001 Plan's last documentation step lands, and the three pages are re-read at Phases 8-10 rather than assumed.
- **Risk**: piprev003 restructures `RagLLM.refine_context` and collides with Phase 6's three lines. → **Mitigation**: the sequencing is recorded in `Assumptions`; the two changes land as separate commits and whichever lands second rebases, with `tests/rag/test_augment_refiner.py` as the shared gate.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Create `tests/rag/test_chunk_rendering_shapes.py` pinning the three current shapes | Completed | — | 20261216-145527 | REQ-001 |
| 2 | Add `_RERANK_PREVIEW_CHARS` to `scripts/rag/llm_prompts.py` and its `__all__` | Completed | — | 20261216-145527 | REQ-002 |
| 3 | Add `format_chunk_content` and `chunk_label` to `scripts/rag/utils.py` | Completed | — | 20261216-145527 | REQ-003, REQ-004 |
| 4 | Add the helper unit cases to `tests/rag/test_rag_utils.py` | Completed | — | 20261216-145527 | REQ-008 |
| 5 | Convert the rerank preview build in `scripts/rag/llm_prompts.py` | Completed | — | 20261216-145527 | REQ-005 |
| 6 | Convert the refiner prompt loop in `scripts/rag/llm_client.py` | Completed | — | 20261216-145527 | REQ-006 |
| 7 | Convert the block builder in `scripts/rag/stages/augment.py` | Completed | — | 20261216-145527 | REQ-007 |
| 8 | Rewrite the invariant paragraph in `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md` | Completed | — | 20261216-145527 | REQ-009 |
| 9 | Add the helpers to `docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md` | Completed | — | 20261216-145527 | REQ-009 |
| 10 | Update `:41,43,46,56` in `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md` | Completed | — | 20261216-145527 | REQ-009 |
| 11 | Run the full gate sequence and hand off deployment | In Progress | — | — | REQ-001 to REQ-010; deploy is the user's decision |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261215-213757_01_scripts_rag_utils.py.md | 3,11 | Procedure | Completed | — | — |
| implementations/20261215-213757_02_scripts_rag_llm_prompts.py.md | 2,5,11 | Procedure | Completed | — | — |
| implementations/20261215-213757_03_scripts_rag_llm_client.py.md | 6,11 | Procedure | Completed | — | — |
| implementations/20261215-213757_04_scripts_rag_stages_augment.py.md | 7,11 | Procedure | Completed | — | — |
| implementations/20261215-213757_05_tests_rag_test_chunk_rendering_shapes.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261215-213757_06_tests_rag_test_rag_utils.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261215-213757_07_docs_21_rag_rag_03_06_query_pipeline-helpers-and-cache.md.md | 8 | Procedure | Completed | — | — |
| implementations/20261215-213757_08_docs_21_rag_rag_02_09_ingestion_pipeline-shared-utilities.md.md | 9 | Procedure | Completed | — | — |
| implementations/20261215-213757_09_docs_21_rag_rag_03_05_query_pipeline-augment-stages.md.md | 10 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-204002_piprev002_dedupe-chunk-formatting-sites.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261215-072405
- **Evidence revision**: 7f878cd0fedc9ddde8692dce62d4445a2361b2d0
- **Related target files**: `tests/rag/test_chunk_rendering_shapes.py`, `scripts/rag/utils.py`, `scripts/rag/llm_prompts.py`, `scripts/rag/llm_client.py`, `scripts/rag/stages/augment.py`, `tests/rag/test_rag_utils.py`, `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md`, `docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md`, `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Testing Expectations ("Add a characterization test ... no test pins site 3's exact rendering"); Step 2 read `tests/rag/test_rag_pipeline.py:545-589`, `:592-611` and `tests/rag/test_augment_refiner.py:140-230` and found the budget pinned but the byte shapes not | `tests/rag/test_chunk_rendering_shapes.py` | 1 | AC-1, AC-7 | `tests/rag/test_chunk_rendering_shapes.py` | Derived from confirmed evidence |
| REQ-002 | Issue Required Changes ("The 300 limit must become a named constant") and Acceptance Criteria | `scripts/rag/llm_prompts.py` | 2 | AC-5 | `tests/rag/test_rag_pipeline.py::TestBuildRerankPromptSanitization` | Explicit in issue |
| REQ-003 | Issue Implementation Intent and Required Changes ("Sanitization must still happen before truncation at every site"); Step 2 read `scripts/rag/utils.py:56-135` | `scripts/rag/utils.py` | 3 | AC-3, AC-4, AC-8 | `tests/rag/test_rag_utils.py` | Explicit in issue |
| REQ-004 | Issue Problem section on the duplicated label rule; Step 2 read `scripts/rag/stages/augment.py:31-33` and `scripts/rag/llm_client.py:249-250` and found the same rule written twice | `scripts/rag/utils.py` | 3 | AC-4 | `tests/rag/test_rag_utils.py` | Derived from confirmed evidence |
| REQ-005 | Issue Target Files or Areas; Step 2 read `scripts/rag/llm_prompts.py:38`, `:211-214` | `scripts/rag/llm_prompts.py` | 5 | AC-1, AC-2, AC-5, AC-8 | `tests/rag/test_chunk_rendering_shapes.py`, `tests/rag/test_rag_pipeline.py` | Explicit in issue |
| REQ-006 | Issue Target Files or Areas; Step 2 read `scripts/rag/llm_client.py:247-253` | `scripts/rag/llm_client.py` | 6 | AC-1, AC-2, AC-8 | `tests/rag/test_chunk_rendering_shapes.py`, `tests/rag/test_augment_refiner.py` | Explicit in issue |
| REQ-007 | Issue Target Files or Areas; Step 2 read `scripts/rag/stages/augment.py:17-18`, `:21-36` | `scripts/rag/stages/augment.py` | 7 | AC-1, AC-2, AC-6, AC-8 | `tests/rag/test_chunk_rendering_shapes.py`, `tests/rag/test_rag_stages.py` | Explicit in issue |
| REQ-008 | Issue Testing Expectations ("add one case where the truncation boundary falls inside a marker string"); Step 2 confirmed `tests/rag/test_rag_utils.py:11-16` imports the sanitizers but has no such case | `tests/rag/test_rag_utils.py` | 4 | AC-3, AC-4, AC-7 | `tests/rag/test_rag_utils.py` | Confirmed by repository evidence |
| REQ-009 | Issue Documentation Impact; Step 2 read `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md:64` | `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md` | 8 | AC-6, AC-8 | `tests/rag/test_rag_pipeline.py` | Explicit in issue |
| REQ-009 | Issue Documentation Impact ("add the new helper to the `rag.utils` helper inventory if it lands there") | `docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md` | 9 | AC-6, AC-8 | `tests/rag/test_rag_utils.py` | Explicit in issue |
| REQ-009 | Issue Documentation Impact and Unresolved Question 4; Step 2 read `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md:41,43,46,56` | `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md` | 10 | AC-6, AC-8 | `tests/rag/test_rag_pipeline_stage.py` | Explicit in issue |
| REQ-010 | Issue Constraints ("No change to `sanitize_document` ... `RAG_BLOCK_END`") and Required Changes (the layering rule); Step 2 read `scripts/rag/utils.py:15,17` and `scripts/shared/types.py:157` | `scripts/rag/utils.py` | 3 | AC-8 | `PYTHONPATH=scripts uv run lint-imports` | Derived from confirmed evidence |
| REQ-010 | Issue Out of Scope ("`summarize_tool_result` and its `_SUMMARIZE_INPUT_MAX_CHARS`") and Constraints; Step 2 read `scripts/rag/llm_client.py:56,226` | `scripts/rag/llm_client.py` | 6 | AC-2, AC-8 | `tests/rag/test_augment_refiner.py` | Explicit in issue |
| REQ-010 | Issue Constraints ("Preserve the `_RAG_BLOCK_START` / `_RAG_BLOCK_END` aliases at `scripts/rag/stages/augment.py:17-18`") | `scripts/rag/stages/augment.py` | 7 | AC-2, AC-8 | `tests/rag/test_rag_pipeline.py`, `tests/rag/test_rag_stages.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261215-213757 -->
