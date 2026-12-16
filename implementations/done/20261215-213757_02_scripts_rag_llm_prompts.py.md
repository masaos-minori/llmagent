## Goal
- Name the 300-character rerank preview budget as `_RERANK_PREVIEW_CHARS` (new) and build the preview through `format_chunk_content`, so the rerank site stops re-implementing the sanitize-then-truncate-then-flatten order (REQ-002, REQ-005).

## Scope
**Release unit**: shared-chunk-rendering extraction

## Assumptions
- `Gated`: this document is gated on `plans/done/20261215-070915_piprev001_augment-stage-output-unread.md` phase 10 - that Plan's docs step must land first; this Plan's docs rows re-read the pages, and the call-graph statement about `scripts/rag/pipeline.py:265` changes when that Plan lands.
- Verified at HEAD 146f02001: `:38` imports `sanitize_document`; `:58` is `_MQE_MAX_TOKENS: int = 300` (same value, different call - not reused); `:68` is `_SUMMARIZE_INPUT_MAX_CHARS: int = 8000`; `:211-214` builds the preview as `sanitize_document(chunk.content)[:300].replace("\n", " ")` appended through `f"\n{i}. {preview}"`; `:300-316` is `__all__`, exporting `_SUMMARIZE_INPUT_MAX_CHARS` (`:308`) and `_build_rerank_prompt` (`:315`).
- `sanitize_document` is used nowhere else in the module (only the `:213` call), so the import at `:38` drops with the conversion.
- The value 300 stays 300; whether it is a deliberate cost control is UNK-01, resolved by naming it (Plan Unknowns).

## Design decisions
- Declare the limit as a module constant beside `_SUMMARIZE_INPUT_MAX_CHARS` and export it in `__all__`, not as a `RagConfig` key and not by reusing `_MQE_MAX_TOKENS` (Plan Design decision 3): a config key would pull in `scripts/rag/models_config.py`, `scripts/rag/config_resolution.py`, and the ownership manifest, and `_MQE_MAX_TOKENS` counts completion tokens for a different LLM call.

## Alternatives considered
- `RagConfig` key or `_MQE_MAX_TOKENS` reuse: both rejected by Plan Design decision 3; adding a key is Plan Out-of-Scope.

## Implementation
### Target file
`scripts/rag/llm_prompts.py`

### Procedure
1. Plan Phase 2 (REQ-002): add `_RERANK_PREVIEW_CHARS: int = 300` to the constant block beside `_SUMMARIZE_INPUT_MAX_CHARS` (`:68`) with a comment naming it the per-item rerank preview character budget, and add `"_RERANK_PREVIEW_CHARS"` to `__all__` (`:300-316`).
2. Plan Phase 5 (REQ-005): replace `preview = sanitize_document(chunk.content)[:300].replace("\n", " ")` at `:213` with `preview = format_chunk_content(chunk.content, max_chars=_RERANK_PREVIEW_CHARS, single_line=True)`, keeping the `items_text += f"\n{i}. {preview}"` line byte-identical (REQ-005).
3. Delete the `from rag.utils import sanitize_document` line at `:38` and import `format_chunk_content` from `rag.utils` in its place.

### Method
- Constant declaration, one expression replacement, one import swap; no control-flow change. `_build_rerank_prompt`'s signature and its single caller (`scripts/rag/llm_client.py:190`) stay unchanged.

### Details
- The preview stays single-line and unlabeled: `single_line=True` flattens after truncation, matching the current `.replace("\n", " ")`-after-`[:300]` order byte for byte (AC-1); whether the rerank prompt should carry labels is UNK-02, resolved by keeping the current shape.
- The template selection, `_RERANK_TEMPERATURE`, and `_RERANK_MAX_TOKENS` handling around the loop stay unchanged.

## Compatibility considerations
- The conversion compiles only after seq 01 adds `format_chunk_content` (release unit `shared-chunk-rendering extraction`).
- `tests/rag/test_rag_pipeline.py:583-627` (`TestBuildRerankPromptSanitization`; re-verified at execution time — the piprev001 landing shifted the class from the frozen `:545-589`) is the site-3 gate and must pass unchanged; the new characterization file (seq 05) pins this rendering's exact bytes first.
- No test asserts on `__all__` contents (`rg -n "__all__" tests/rag` returns nothing), so the new export is safe (Plan Predictable fallout check).

## Security considerations
- The helper call preserves sanitization-before-truncation at this site; the straddling-marker preview case (seq 01 Phase 1 file and seq 06) guards it (AC-3).

## Rollback considerations
- N/A: revert the commit; the constant and one expression revert mechanically.

## Validation plan
- `uv run pytest tests/rag/test_rag_pipeline.py -q`: `TestBuildRerankPromptSanitization` and `TestFormatChunksGoldenParity` pass unchanged (Plan Validation plan).
- `rg -n "\[:300\]" scripts/rag`: no match, and `_RERANK_PREVIEW_CHARS` (new) appears in the constant block and `__all__` (Plan AC-5).
- `uv run ruff check .`: no unused import after the swap (Plan AC-8).

## Completion criteria
- The module declares and exports `_RERANK_PREVIEW_CHARS` (new) (value 300), builds the preview through `format_chunk_content`, contains no `[:300]` slice and no `sanitize_document` use, and the site-3 gates pass unchanged.

## Out of Scope
- Retuning 300, adding a `RagConfig` key, labeling the rerank preview, and the docs pages (seq 07-09).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `_RERANK_PREVIEW_CHARS` (new) with its `__all__` entry and convert the preview build; drop the unused import (Plan Phases 2, 5) | Completed | 2026-12-16 | 2026-12-16 | REQ-002, REQ-005; Gated: plans/done/20261215-070915_piprev001_augment-stage-output-unread.md phase 10 - shared docs lines and the removed pipeline call site must land first |
| 2 | Run the validation sequence (`rules/toolchain.md`) at the release-unit gate (Plan Phase 11) | Completed | 2026-12-16 | 2026-12-16 | Plan AC-1, AC-2, AC-5, AC-8; Gated: plans/done/20261215-070915_piprev001_augment-stage-output-unread.md phase 10 - shared docs lines and the removed pipeline call site must land first |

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
- **Requirement ID**: REQ-002 (named preview constant); REQ-005 (rerank site uses the shared helper); REQ-010 (value and shape preserved)
- **Source issue**: issues/20261214-204002_piprev002_dedupe-chunk-formatting-sites.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-072405_piprev002_dedupe-chunk-formatting-sites.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-213757
- **Related target files**: `scripts/rag/llm_prompts.py`
