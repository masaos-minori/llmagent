## Goal
- Add `format_chunk_content` and `chunk_label` to the Shared Utilities Detail inventory of `docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md` with their contracts (REQ-009).

## Scope
**Release unit**: rendering documentation

## Assumptions
- `Gated`: this document is gated on `plans/done/20261215-070915_piprev001_augment-stage-output-unread.md` phase 10 - the plan-level Depends-on applies to this Plan's docs unit; this page is not edited by the gating Plan, so the gate is about landing order of the Plan, not a text collision.
- Verified current text at HEAD 146f02001: `## Shared Utilities Detail (\`scripts/rag/utils.py\`)` is the section at `:28`, and the three sanitizer bullets (`sanitize_document()`, `sanitize_document_full()`, `sanitize_field()`) sit at `:43-45`; the new helper entries append to that list in the same voice.

## Design decisions
- N/A (docs-only row): the Plan's AC-6 fixes the outcome (the inventory lists the two helpers).

## Alternatives considered
- N/A: the Plan fixes the wording outcome (REQ-009, AC-6).

## Implementation
### Target file
`docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md`

### Procedure
1. After the three sanitizer bullets in the Shared Utilities Detail section, add `format_chunk_content()` with its contract - `sanitize_document` first, then truncation to `max_chars` when not `None`, then newline flattening only when `single_line` is true, the order being the documented contract - and `chunk_label()` with its contract - `sanitize_field` on both inputs, `(title or url, sanitized url)` return (REQ-009).
2. State that the three query-time renderings call these helpers with their own explicit shapes, and note they are query-time prompt-construction helpers, not ingestion write-path functions (Plan Risk 4 boundary).

### Method
- Two added bullets in the existing list; no restructuring of the section.

### Details
- Keep the existing sanitizer bullets byte-identical; the helper entries reference them (`format_chunk_content` calls `sanitize_document`, `chunk_label` calls `sanitize_field`).

## Compatibility considerations
- Land with the sibling docs rows (seq 07, 09) as the release unit `rendering documentation` (Plan Release units).
- The generated RAG reference content is configuration tables only (`tools/generate_reference_table.py:132`), so no generated block contains these names and `--check` must stay clean (Plan Documentation Impact).

## Security considerations
- N/A: descriptive text only; the sanitizer descriptions are unchanged.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `rg -n "format_chunk_content|chunk_label" docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md`: both helpers listed with contracts (Plan AC-6).
- `uv run python tools/generate_reference_table.py --check`: no drift.
- Correction (Step 3b): `tools/check_docs_claims.py` named in the frozen text does not exist; the applied doc gates are `run_validation_gates.py` plus `check_docs_quality.py`, `check_docs_structure.py`, `check_docs_content_policy.py` (global run), and `check_docs_consistency.py --domain rag` - all clean.

## Completion criteria
- The inventory lists both helpers with their argument semantics and the query-time scope note (Plan AC-6).

## Out of Scope
- The `rag_03_06` invariant paragraph (seq 07), the augment-stage page (seq 09), the sanitizer bullet texts, and all code changes (seq 01-06).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the two helper entries to the Shared Utilities Detail section (Plan Phase 9) | Completed | 2026-12-16 | 2026-12-16 | REQ-009; Gated: plans/done/20261215-070915_piprev001_augment-stage-output-unread.md phase 10 - that Plan's docs step must land first |
| 2 | Run the documentation checkers (`rules/tool-gates.md` doc gates) | Completed | 2026-12-16 | 2026-12-16 | Plan AC-6, AC-8; Gated: plans/done/20261215-070915_piprev001_augment-stage-output-unread.md phase 10 - that Plan's docs step must land first |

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
- **Requirement ID**: REQ-009 (utilities inventory lists the new helpers)
- **Source issue**: issues/20261214-204002_piprev002_dedupe-chunk-formatting-sites.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-072405_piprev002_dedupe-chunk-formatting-sites.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-213757
- **Related target files**: `docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md`
