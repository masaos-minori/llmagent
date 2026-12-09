## Goal

Update the `SanitizeResult` type description so it names the category and count fields (REQ-004, REQ-007,
AC-3, AC-5).

## Scope
**Release unit**: Refiner output boundary with the detection shape

## Assumptions

- `:88` currently describes `SanitizeResult` as sanitized text, whether it was modified, and the detected
  patterns; the added field is `counts` from plan row 1 and `patterns_detected` now holds category names.
- The `SearchDiagnostics` paragraph at `:90` is another plan's scope (`plans/done/20261206-201136_ragrem004_rag-pipeline-outcomes.md`) and is not touched here.

## Design decisions

- Extend the `:88` sentence only: name the two new fields and state that the detected-pattern list holds
  category names, not matched text.
- Keep the DTO-layer immutability statement at `:85-86` unchanged; the dataclass stays frozen.

## Alternatives considered

- Add a separate `SanitizeResult` subsection: rejected, `:88` is the pinned single description for this DTO
  and a new heading would create a second claim to maintain.

## Implementation

### Target file
`docs/21_rag/rag_04_dto-models-types.md`

### Procedure

Rewrite the `SanitizeResult` clause to list the fields: sanitized text, whether it was modified, the
detected category names, and the per-category counts.

### Method

Documentation-only change inside the existing sentence; no new heading and no reordering of the DTO list.

### Details

- Say that the categories are the names from `scripts/rag/utils.py::_INJECTION_PATTERNS` name pairs, so the
  reader can trace the source of the names.
- State that the recorded values contain no document text, matching AC-3.

## Compatibility considerations

- `docs/00_index.md` maps this file through the "RAG types / repository / LLM utils" task row
  (`docs/00_index.md:182`), so no index row is needed for this change.
- Other plans target this file at `docs/21_rag/rag_04_dto-models-types.md:43` (plan 006) and `:64`, `:67`,
  `:81` (plan 010); this change touches only `:88`, so the overlap is disjoint.

## Security considerations

- The description must not imply that any field can carry retrieved text.

## Rollback considerations

- Reverting this document leaves the documented field set behind the implementation; revert with the
  release unit.

## Validation plan

- Run `uv run python tools/detect_stale_references.py` on the changed document and the docs consistency
  gates per `rules/toolchain.md`.

## Completion criteria

- The `SanitizeResult` description lists the category and count fields and states that the detected list
  holds category names.

## Out of Scope

- `SearchDiagnostics` (`:90`) and the other result DTOs in this section.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261209-110211 | 20261209-110211 | Plan step 4, table row 14. `:88` now lists the field set as sanitized text, modified flag, category names, and per-category counts, with the no-document-text statement. Files: docs/21_rag/rag_04_dto-models-types.md. |
| 2 | Add or update tests per Validation plan | N/A | — | — | N/A: documentation row. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261209-110211 | 20261209-110211 | docs consistency gates pass; citation checker clean. The task row in `docs/00_index.md` already maps this document, so the row was not edited. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261209-110211 | 20261209-110211 | This document is the target. |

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
- **Related target files**: `docs/21_rag/rag_04_dto-models-types.md`
