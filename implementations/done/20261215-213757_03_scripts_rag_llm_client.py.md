## Goal
- Build the refiner prompt items through `chunk_label` and `format_chunk_content`, so the refiner site stops duplicating site 1's label rule and its own sanitize-then-truncate order (REQ-006).

## Scope
**Release unit**: shared-chunk-rendering extraction

## Assumptions
- `Gated`: this document is gated on `plans/done/20261215-070915_piprev001_augment-stage-output-unread.md` phase 10 - the shared docs lines and the removed pipeline call site must land first.
- Verified at HEAD 146f02001: `:56` imports `sanitize_document, sanitize_field`; `sanitize_field` is used only at `:249-250` and `sanitize_document` only at `:251`, so both drop with the conversion; `:247-253` renders `items.append(f"[{i}] {label}\n{text}")` with `text = sanitize_document(c.content)[:per_chunk_chars]`; `refine_context` (`:238`) takes `per_chunk_chars` from the caller (`scripts/rag/augment.py:91-97` supplies it from `refiner_max_chars_per_chunk`, value 800 at `scripts/rag/config_resolution.py:87`) - that flow stays unchanged.
- piprev003's refiner-wrapper restructuring touches `scripts/rag/llm_client.py:238-262` from the outside while this document edits only `:249-251`: separate commits, whichever lands second rebases, and `tests/rag/test_augment_refiner.py` is the shared gate (Plan Assumptions).

## Design decisions
- N/A (mechanical row): the Plan fixes the conversion shape (`REQ-006`); `summarize_tool_result` and its `args_str = _json_dumps(args)[:200]` at `:226` are Plan Out-of-Scope and untouched.

## Alternatives considered
- N/A: the Plan fixes this mechanism; alternatives belong to a Plan revision.

## Implementation
### Target file
`scripts/rag/llm_client.py`

### Procedure
1. Replace `:249-250` with `label, _url = chunk_label(c.title or "", c.url or "")` and `:251` with `text = format_chunk_content(c.content, max_chars=per_chunk_chars)`, keeping `items.append(f"[{i}] {label}\n{text}")` byte-identical (REQ-006).
2. Delete the `from rag.utils import sanitize_document, sanitize_field` line at `:56` and import `chunk_label, format_chunk_content` from `rag.utils` in its place.

### Method
- Two statement replacements plus one import swap inside the `refine_context` item loop; `refine_context`'s signature, the `"\n\n".join(items)` join, and the template handling stay unchanged.

### Details
- The refiner shape stays labeled and multi-line: `max_chars=per_chunk_chars` with `single_line` left at its default keeps newlines intact, matching the current `[:per_chunk_chars]` behavior byte for byte (AC-1).
- The audit variant `sanitize_document_full` call lives in `scripts/rag/pipeline_refiner.py:110`, not here, and is untouched (REQ-010).

## Compatibility considerations
- The conversion compiles only after seq 01 adds the helpers (release unit `shared-chunk-rendering extraction`).
- `tests/rag/test_augment_refiner.py:140-230` (captured request-body pins) and `tests/rag/test_pipeline_refiner_fallback.py` must pass unchanged (Plan Tests); the capture-LLM pattern in that file is what seq 05 reuses for site 2.

## Security considerations
- The forged-title case (`test_augment_refiner.py` REQ-003/AC-3 test) pins that a title carrying a marker or newline collapses to one line with `[REMOVED]`: `chunk_label` preserves that behavior because it applies `sanitize_field` exactly as `:249-250` does.

## Rollback considerations
- N/A: revert the commit; the import swap and two statements revert mechanically.

## Validation plan
- `uv run pytest tests/rag/test_augment_refiner.py tests/rag/test_pipeline_refiner_fallback.py -q`: captured prompt body bytes unchanged (Plan Validation plan).
- `rg -n "sanitize_document\(|sanitize_field\(" scripts/rag/llm_client.py`: no match after the swap (Plan AC-2), and `uv run ruff check .` reports no unused import (Plan AC-8).

## Completion criteria
- The refiner items render through the two shared helpers with identical prompt-body bytes, the module carries no direct sanitizer call, and the site-2 gates pass unchanged.

## Out of Scope
- `summarize_tool_result` and its `[:200]` argument dump, `per_chunk_chars` value flow, the wrapper defaults at `scripts/rag/pipeline_refiner.py:41`, the rerank site (seq 02), the augment site (seq 04), and the docs pages (seq 07-09).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Convert the refiner item loop to `chunk_label` + `format_chunk_content` and swap the imports (Plan Phase 6) | Completed | 2026-12-16 | 2026-12-16 | REQ-006, REQ-010; Gated: plans/done/20261215-070915_piprev001_augment-stage-output-unread.md phase 10 - shared docs lines and the removed pipeline call site must land first |
| 2 | Run the validation sequence (`rules/toolchain.md`) at the release-unit gate (Plan Phase 11) | Completed | 2026-12-16 | 2026-12-16 | Plan AC-1, AC-2, AC-8; Gated: plans/done/20261215-070915_piprev001_augment-stage-output-unread.md phase 10 - shared docs lines and the removed pipeline call site must land first |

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
- **Requirement ID**: REQ-006 (refiner site uses the shared helpers); REQ-010 (label rule and truncation budget preserved)
- **Source issue**: issues/20261214-204002_piprev002_dedupe-chunk-formatting-sites.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-072405_piprev002_dedupe-chunk-formatting-sites.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-213757
- **Related target files**: `scripts/rag/llm_client.py`
