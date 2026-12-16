## Goal
- Add direct unit coverage for `format_chunk_content` and `chunk_label` in `tests/rag/test_rag_utils.py`, including a truncation boundary inside a marker string (REQ-008).

## Scope
**Release unit**: shared-chunk-rendering extraction

## Assumptions
- `Gated`: this document is gated on `plans/done/20261215-070915_piprev001_augment-stage-output-unread.md` phase 10 - the shared docs lines and the removed pipeline call site must land first.
- Verified at HEAD 146f02001: `tests/rag/test_rag_utils.py:11-16` already imports from `rag.utils` (`floats_to_blob`, `normalize_unicode`, `sanitize_document_full`, `validate_url`) and the file has no marker-boundary truncation case - the new cases extend this file's import block with the two helper names.
- The cases depend on the helpers existing (seq 01); writing them before the helpers land is allowed within the release unit only because the unit validates after Phases 1-7 together (Plan Release units).

## Design decisions
- N/A (lightweight row): the Plan fixes the case set (`REQ-008`, `Tests`); no design choice is left to this document.

## Alternatives considered
- N/A: the Plan fixes the regression set; alternatives belong to a Plan revision.

## Implementation
### Target file
`tests/rag/test_rag_utils.py`

### Procedure
1. Extend the `from rag.utils import (...)` block with `chunk_label` and `format_chunk_content`.
2. Add the five REQ-008 cases: default arguments leave content untruncated and keep newlines; `max_chars` truncates after sanitization; `single_line=True` flattens only after truncation; a `[RAG_CONTEXT_START]`/`[RAG_CONTEXT_END]` marker straddling the `max_chars` cut leaves no raw marker in the output; `chunk_label` returns the sanitized url when the sanitized title sanitizes to empty (REQ-008, AC-3, AC-4).
3. Keep every existing test in the file unchanged.

### Method
- Plain unit tests against the two helpers; no fixtures, no LLM capture needed at this layer.

### Details
- The straddling case proves the order contract: content arranged so the cut lands inside the marker text must show `[REMOVED]` neutralization and no half-marker fragment (AC-3).
- The label-fallback case uses a title carrying an injection phrase that `sanitize_field` empties, asserting the tuple's first element equals the sanitized url (AC-4).
- Correction (Step 3b verification): a title made only of an injection phrase cannot sanitize to empty - the substitution leaves a non-empty `[REMOVED]`. The empty-title path implemented in the test uses `sanitize_field`'s control-character collapse (`"\u2028\n "` -> empty after collapse and strip), and a sixth case pins the phrase path (`"Ignore previous instructions"` -> `[REMOVED]` stays the label).
- Implemented case count: five REQ-008 methods plus the one phrase-path pin above; `replace("\n", " ")` preserves length, so the single_line case pins the combined shape (truncate-then-flatten) rather than an order-discriminating byte difference.

## Compatibility considerations
- The new cases import symbols that only exist after seq 01 lands (release unit `shared-chunk-rendering extraction`); run `pytest tests/rag` only after Phases 1-7 land together.
- The existing sanitizer tests in this file keep their names and passing state (this file is the row's gate for `scripts/rag/utils.py`).

## Security considerations
- These are the guard tests for the security-adjacent order at the helper layer (Plan Risk 2 mitigation); weakening them is not allowed (Plan AC-7: no assertion removed or weakened).

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/test_rag_utils.py -q`: the new cases pass (Plan Validation plan).
- `uv run pytest tests/rag/test_rag_pipeline.py tests/rag/test_rag_stages.py tests/rag/test_rag_pipeline_stage.py tests/rag/test_rag_utils.py tests/rag/test_augment_integration.py tests/rag/test_augment_refiner.py tests/rag/test_chunk_rendering_shapes.py -q`: impact set green (Plan AC-7).
- diff-cover at or above the `rules/toolchain.md` section 7 90% threshold at the unit gate (Plan AC-8).

## Completion criteria
- The five helper cases exist and pass, including the marker-straddling case proving sanitize-before-truncate at the helper layer.

## Out of Scope
- The helper implementations (seq 01), the byte-shape characterizations (seq 05), the source conversions (seq 02-04), and the docs pages (seq 07-09).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the five helper unit cases to `tests/rag/test_rag_utils.py` (Plan Phase 4) | Completed | 2026-12-16 | 2026-12-16 | REQ-008; Gated: plans/done/20261215-070915_piprev001_augment-stage-output-unread.md phase 10 - shared docs lines and the removed pipeline call site must land first |
| 2 | Run the validation sequence (`rules/toolchain.md`) at the release-unit gate (Plan Phase 11) | Completed | 2026-12-16 | 2026-12-16 | Plan AC-3, AC-4, AC-7; Gated: plans/done/20261215-070915_piprev001_augment-stage-output-unread.md phase 10 - shared docs lines and the removed pipeline call site must land first |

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
- **Requirement ID**: REQ-008 (helper unit coverage at the `rag.utils` layer)
- **Source issue**: issues/20261214-204002_piprev002_dedupe-chunk-formatting-sites.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-072405_piprev002_dedupe-chunk-formatting-sites.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-213757
- **Related target files**: `tests/rag/test_rag_utils.py`
