## Goal

Describe the `sanitize_document_full()` audit trail as named detection categories and per-category counts
(REQ-004, REQ-007, AC-3, AC-5).

## Scope
**Release unit**: Refiner output boundary with the detection shape

## Assumptions

- `:43-45` pins the current sanitization wording; the change is the audit-trail sentence at `:44`, not the
  pattern list or the marker-handling claim at `:43`.
- The marker-handling sentence at `:43` already states that retrieved text cannot close or reopen the
  block, so it stays as is; only the audit-trail shape is updated.

## Design decisions

- Wording states that the trail records the matched category name and the number of occurrences per
  category, and that no document text is recorded.
- Keep the risk-reduction framing already present in `:43` (best-effort phrase list, structural marker
  control).

## Alternatives considered

- Replace `:43` with the category list: rejected, the phrase list is best-effort and enumerating it in the
  index-level doc would create a second source of truth for the pattern names.

## Implementation

### Target file
`docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md`

### Procedure

Rewrite the `sanitize_document_full()` bullet at `:44` so the audit trail is described as named categories
plus per-category counts, and add the no-document-text statement.

### Method

Documentation-only change; keep `:43` and `:45` unchanged.

### Details

- Say explicitly that the recorded values are category names and counts, never the matched text, so the AC-3
  boundary is readable from the document.
- Keep the statement that a boundary-marker match counts as sanitization.

## Compatibility considerations

- `docs/00_index.md` gains the task mapping row for this document through plan row 15; the field set itself
  is documented in `docs/21_rag/rag_04_dto-models-types.md:88` (plan row 14).
- The implementation side is `scripts/rag/utils.py` (plan row 4); the document must not claim behavior that
  row does not implement.

## Security considerations

- This is the document that makes the no-document-text logging rule visible to a reader (AC-3).

## Rollback considerations

- Reverting this document re-creates the mismatch with the implementation; revert with the release unit.

## Validation plan

- Run `uv run python tools/detect_stale_references.py` on the changed document and the docs consistency
  gates per `rules/toolchain.md`.

## Completion criteria

- The document states that the audit trail names categories and counts and records no document text.

## Out of Scope

- `sanitize_document()` and `sanitize_field()` behavior (`:43`, `:45`).
- The `SanitizeResult` field list, which is plan row 14.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261209-110211 | 20261209-110211 | Plan step 4, table row 13. The `sanitize_document_full()` bullet now describes named categories plus per-category counts and states that the recorded values are never the matched text; `:43` and `:45` are unchanged. Files: docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md. |
| 2 | Add or update tests per Validation plan | N/A | — | — | N/A: documentation row. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261209-110211 | 20261209-110211 | docs consistency gates pass; citation checker clean on this document. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261209-110211 | 20261209-110211 | This document is the target; the boundary-marker match is still recorded as sanitization under its own category name. |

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
- **Requirement ID**: `REQ-004` (detection recorded by named category and count, no document text); `REQ-007` (documentation states the contract)
- **Source issue**: `issues/20261125-093150_ragrem005_rag-rerank-context-trust.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261206-203143_ragrem005_rag-rerank-context-trust.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-093624
- **Related target files**: `docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md`
