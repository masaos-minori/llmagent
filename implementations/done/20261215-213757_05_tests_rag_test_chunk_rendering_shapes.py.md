## Goal
- Create `tests/rag/test_chunk_rendering_shapes.py` (new) pinning the exact current output bytes of all three chunk renderings before any source file changes, so the extraction refactor is provably byte-preserving (REQ-001).

## Scope
**Release unit**: shared-chunk-rendering extraction

## Assumptions
- `Gated`: this document is gated on `plans/done/20261215-070915_piprev001_augment-stage-output-unread.md` phase 10 - the Plan's Depends-on bullet exists because landing this Plan first would pin a two-caller shape in the characterization test and collide with the shared doc lines; re-read `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md` at execution time rather than assuming the frozen text.
- The characterization imports `_format_chunks` from `rag.stages.augment` directly, the way `tests/rag/test_rag_pipeline.py:16-22` does (REQ-001), so the pinned shape is independent of how many callers `pipeline.py` has: the piprev001 Plan removing the `scripts/rag/pipeline.py:265` call cannot break this file.
- Verified current text at HEAD 146f02001: no existing test pins site 3's exact rendering (`tests/rag/test_rag_pipeline.py:583-627` pins the 300 budget and the sanitize-before-truncate order, not the full byte shape — re-verified at execution time, the piprev001 landing shifted the class from the frozen `:545-589`) and site 2 is pinned for sanitization only (`tests/rag/test_augment_refiner.py:140-230`).
- The file is written against the unmodified source and is never edited to accommodate a conversion (Plan Assumptions and Risk 1).

## Design decisions
- One fixed multi-line `content`, `title`, and `url` fixture per site, asserted against the exact rendered string, rather than substring assertions: only byte equality can prove the refactor changed nothing (REQ-001).

## Alternatives considered
- N/A (lightweight row): the Plan fixes the fixture strategy (`Tests`, REQ-001); no design choice is left to this document.

## Implementation
### Target file
`tests/rag/test_chunk_rendering_shapes.py` (new)

### Procedure
1. Import `_format_chunks` from `rag.stages.augment` directly (REQ-001), `_build_rerank_prompt` from `rag.llm_prompts`, and reuse the capture-LLM pattern of `tests/rag/test_augment_refiner.py` (`_make_capture_llm`, request-body capture) for site 2.
2. Site 1 test: one multi-line fixture hit through `_format_chunks`; assert the exact string including the `[Source: {label} | {url}]` wrapper, the `\n\n---\n\n` join, and the `[RAG_CONTEXT_START]`/`[RAG_CONTEXT_END]` wrap (REQ-001).
3. Site 2 test: drive `RagLLM.refine_context` with the capture-LLM pattern and assert the exact `f"[{i}] {label}\n{text}"` item rendering inside the captured prompt body (REQ-001).
4. Site 3 test: build the prompt through `_build_rerank_prompt` with the `RagConfig` fixture pattern of `tests/rag/test_rag_pipeline.py:583-627` (re-verified; the piprev001 landing shifted the class from `:545-589`), and assert the exact `f"\n{i}. {preview}"` prefix plus newline flattening in the item text (REQ-001).
5. Add the marker-straddling preview case: content whose `[RAG_CONTEXT_START]` marker straddles the 300-character cut, asserting the rendering contains no raw marker (REQ-001, AC-3).
6. Confirm the file passes against the unmodified source before any source-file change is applied (Plan Phase 1).

### Method
- New pytest module; fixtures reuse the existing `RawHit`/`RagHit` construction and capture patterns, so the file adds no new harness.

### Details
- Run order matters inside the release unit: this file is created and green first (Plan Phase 1), then Phases 2-7 run against it unchanged (Plan Release units reason).
- The file asserts rendered strings, not helper behavior; the helper unit behavior belongs to `tests/rag/test_rag_utils.py` (seq 06).

## Compatibility considerations
- Must be green against unmodified `scripts/rag` before seq 01-04 land, and must pass unchanged after them (Plan Validation plan); a failing parity test means reverting the conversion that broke it and re-deriving the shape argument (Plan Risk 1 mitigation).
- The file's existence and passing state is what AC-1 measures (`tests/rag/test_chunk_rendering_shapes.py` passes before and after, alongside `TestFormatChunksGoldenParity`).

## Security considerations
- N/A: test-only file; it records the security-adjacent marker behavior without changing it.

## Rollback considerations
- N/A: delete the file (single-file revert) if the whole unit is reverted.

## Validation plan
- `uv run pytest tests/rag/test_chunk_rendering_shapes.py -q`: green before any source change, green unchanged after Phases 2-7 (Plan Validation plan, AC-1).
- `uv run pytest tests/rag/test_rag_pipeline.py tests/rag/test_rag_stages.py tests/rag/test_rag_pipeline_stage.py tests/rag/test_rag_utils.py tests/rag/test_augment_integration.py tests/rag/test_augment_refiner.py tests/rag/test_chunk_rendering_shapes.py -q`: the impact set passes with no assertion removed (Plan AC-7).

## Completion criteria
- The file exists, passes against the unmodified source, pins all three byte shapes plus the straddling case, and passes unchanged after the three conversions.

## Out of Scope
- Helper unit behavior (seq 06), the source conversions (seq 01-04), the docs pages (seq 07-09), and the existing ADR-cited gates, which stay untouched.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Create the characterization file and confirm it passes against the unmodified source (Plan Phase 1) | Completed | 2026-12-16 | 2026-12-16 | REQ-001; Gated: plans/done/20261215-070915_piprev001_augment-stage-output-unread.md phase 10 - shared docs lines and the removed pipeline call site must land first |
| 2 | Run the validation sequence (`rules/toolchain.md`) at the release-unit gate (Plan Phase 11) | Completed | 2026-12-16 | 2026-12-16 | Plan AC-1, AC-2, AC-7; Gated: plans/done/20261215-070915_piprev001_augment-stage-output-unread.md phase 10 - shared docs lines and the removed pipeline call site must land first |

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
- **Requirement ID**: REQ-001 (characterization file pins the three current shapes)
- **Source issue**: issues/20261214-204002_piprev002_dedupe-chunk-formatting-sites.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-072405_piprev002_dedupe-chunk-formatting-sites.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-213757
- **Related target files**: `tests/rag/test_chunk_rendering_shapes.py`
