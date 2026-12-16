## Goal
- Build the injected block through `chunk_label` and `format_chunk_content`, so the canonical site 1 rendering calls the shared rule while its `[Source: ... | ...]` shape stays byte-identical (REQ-007).

## Scope
**Release unit**: shared-chunk-rendering extraction

## Assumptions
- `Gated`: this document is gated on `plans/done/20261215-070915_piprev001_augment-stage-output-unread.md` phase 10 - that Plan also rewrites `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md:41` and removes the pipeline-side `_format_chunks` call at `scripts/rag/pipeline.py:265`; until that Plan lands, `_format_chunks` has two callers (verified at HEAD 146f02001: `scripts/rag/stages/augment.py:54` and `scripts/rag/pipeline.py:44-46,265`).
- Verified current text at HEAD 146f02001: the import block `:8-13` pulls `RAG_BLOCK_END`, `RAG_BLOCK_START`, `sanitize_document`, `sanitize_field`; `:17-18` are the `_RAG_BLOCK_START`/`_RAG_BLOCK_END` aliases; `:31-34` builds `title = sanitize_field(c.title or "")`, `url = sanitize_field(c.url or "")`, `label = title or url`, `blocks.append(f"[Source: {label} | {url}]\n{sanitize_document(c.content)}")`.
- Gate resolved at execution time (Step 3b correction): the piprev001 Plan has landed (commit bca9ac43a) — the `scripts/rag/pipeline.py` alias import and call site are already removed, so `_format_chunks` now has a single caller (`scripts/rag/stages/augment.py:54`).
- The sanitized url appears twice in the wrapper (`{label}` fallback and the final `| {url}`), which is why `chunk_label` returns a tuple (Plan Design decision 2).

## Design decisions
- N/A (mechanical row): the Plan fixes the conversion shape (`REQ-007`); the aliases, the empty-input block, the `Content`-only rule, and the wrapper stay as they are.

## Alternatives considered
- N/A: the Plan fixes this mechanism; alternatives belong to a Plan revision.

## Implementation
### Target file
`scripts/rag/stages/augment.py`

### Procedure
1. Replace `:31-34` with `label, url = chunk_label(c.title or "", c.url or "")` and `blocks.append(f"[Source: {label} | {url}]\n{format_chunk_content(c.content)}")` (REQ-007): no `max_chars` and no `single_line`, so content stays untruncated with newlines intact (AC-4).
2. Swap the `sanitize_document, sanitize_field` entries out of the `:8-13` import block and import `chunk_label, format_chunk_content` from `rag.utils` instead (REQ-007).
3. Keep `:17-18` aliases, the `\n\n---\n\n` join, the marker wrap, and the empty-input block `[RAG_CONTEXT_START]\n\n[RAG_CONTEXT_END]` exactly as they are (REQ-010).

### Method
- One statement-pair replacement inside the `_format_chunks` loop plus an import swap; the function signature, complexity, and status semantics are unchanged.

### Details
- `format_chunk_content(c.content)` with default arguments sanitizes without truncation or flattening - byte-identical to today's `sanitize_document(c.content)` (AC-1).
- `_format_chunks` is called at `:54` (`ctx.augment_result = _format_chunks(ctx.reranked)`) and, until the gating Plan lands, also through the `pipeline.py` alias; neither caller's shape changes here (piprev001 owns the second caller's removal).

## Compatibility considerations
- The conversion compiles only after seq 01 adds the helpers (release unit `shared-chunk-rendering extraction`).
- The site-1 gates must pass unchanged: `tests/rag/test_rag_pipeline.py::TestFormatChunksGoldenParity` (its `rag.stages.augment` import is independent of `pipeline.py`), `tests/rag/test_rag_stages.py:1425-1439`, and `tests/rag/test_rag_pipeline_stage.py:362-397`, whose `test_augment_stage_content_only_invariant` is cited at `registry/manifests/invariant_coverage.yaml:466` and enforced by `.github/run_cited_adr_tests.py` under its current name (ADR-009, `docs/10_adr/adr_02_06_009_rag-fts5-text-separation.md:227-231`).

## Security considerations
- This site produces the injected block: the `[Source: ... | ...]` wrapper and `Content`-only rule are the trust-boundary control the docs name, and `chunk_label` preserves the sanitized-url fallback exactly (Plan Reference Files: `docs/91_security/security_01_architecture-and-trust-boundaries.md:73,177,180` stay accurate without edit).

## Rollback considerations
- N/A: revert the commit; the import swap and one statement pair revert mechanically.

## Validation plan
- `uv run pytest tests/rag/test_rag_stages.py tests/rag/test_rag_pipeline_stage.py tests/rag/test_augment_integration.py -q`: block markers and content unchanged; empty-input block still `[RAG_CONTEXT_START]\n\n[RAG_CONTEXT_END]` (Plan Validation plan).
- `rg -n "sanitize_document\(|sanitize_field\(" scripts/rag/stages/augment.py`: no match after the swap (Plan AC-2), and `uv run ruff check .` reports no unused import (Plan AC-8).

## Completion criteria
- The block builder renders through the two shared helpers with byte-identical output, the aliases and empty-input contract stay intact, and the site-1 gates and ADR-cited tests pass unchanged.

## Out of Scope
- Removing the `pipeline.py` second caller (owned by the gating piprev001 Plan), the dead `PipelineRunResult` discussion, the docs pages (seq 07-09), and the characterization file (seq 05).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Convert the `_format_chunks` block build to `chunk_label` + `format_chunk_content` and swap the imports (Plan Phase 7) | Completed | 2026-12-16 | 2026-12-16 | REQ-007, REQ-010; Gated: plans/done/20261215-070915_piprev001_augment-stage-output-unread.md phase 10 - shared docs lines and the removed pipeline call site must land first |
| 2 | Run the validation sequence (`rules/toolchain.md`) at the release-unit gate (Plan Phase 11) | Completed | 2026-12-16 | 2026-12-16 | Plan AC-1, AC-2, AC-6, AC-8; Gated: plans/done/20261215-070915_piprev001_augment-stage-output-unread.md phase 10 - shared docs lines and the removed pipeline call site must land first |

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
- **Requirement ID**: REQ-007 (augment site uses the shared helpers); REQ-010 (aliases, wrapper, empty-input block preserved)
- **Source issue**: issues/20261214-204002_piprev002_dedupe-chunk-formatting-sites.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-072405_piprev002_dedupe-chunk-formatting-sites.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-213757
- **Related target files**: `scripts/rag/stages/augment.py`
