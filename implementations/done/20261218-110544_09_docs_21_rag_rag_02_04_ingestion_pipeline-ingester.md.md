## Goal

State in `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` that the ingestion path asks one shared URL rule instead of restating the scheme (REQ-006).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Re-verified 20261218 at HEAD `6bf1c3e2d`: the page was edited once since the evidence revision `632771286` (the ingestrev001 batch `20261218-101924`), and the re-verified anchors hold: it describes artifact-envelope validation (`:41`) and the grouping/validation quarantine rules (`:134`-`:138`, reason `validation_failed`, cross-linking `scripts/rag/ingestion/embedding.py`), and carries no statement of the scheme rule (no `file://` mention anywhere on the page — re-verified), exactly as the plan's row claims.
- The sentence lands after seq 02 makes the grouping site ask the shared rule (plan Phase 3 follows Phase 2).

## Design decisions
- One sentence appended to the grouping/validation paragraph that explains `validation_failed` (`:134`-`:138` area): a url is accepted when it satisfies the shared http/https rule or the shared local-file rule in the RAG utilities, rather than each stage restating the scheme test — intent-level, no line numbers, no re-statement of the empty-path decision (owned by `rag_02_09`, seq 08).
- Anchor by paragraph text: the ingestrev001 batch `20261218-101924` seq 10 and the ingestrev003 batch do not edit this page, but its quarantine paragraph already cross-links `scripts/rag/ingestion/embedding.py`; append after the validation-failure sentence in the same paragraph.

## Alternatives considered
- Adding a new section for URL validation: rejected — one factual sentence is what the plan asks for; a new section would duplicate `rag_02_09`'s vocabulary documentation.

## Implementation
### Target file
`docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`

### Procedure
- Append the sentence per Design decisions to the grouping/validation paragraph (`:134`-`:138` area, re-anchor by paragraph); do not touch the failure-reason names (`validation_failed`, `parse_failed`, `storage_failed`) or any other paragraph.

### Method
- Plan Phase 3.

### Details
- The page may name the two shared rules descriptively; naming `is_local_file_url` (new) explicitly is optional — the sentence's job is the single-source fact, not the vocabulary list.

## Compatibility considerations
- AC-5 readback: the page reads intent-level; docs gates pass.

## Security considerations
N/A: documentation only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` | docs gates + stale-reference scan | `uv run python tools/run_validation_gates.py`; `uv run python tools/detect_stale_references.py docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` | Pass (AC-5) |

## Completion criteria
- The page states that the ingestion path asks the shared URL rules instead of restating the scheme (REQ-006, AC-5).

## Out of Scope
- The rule and its decision record (seq 01/08); the document-manager page (seq 10).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | implemented and validated 20261218 |
| 2 | N/A: doc-only row | N/A | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | implemented and validated 20261218 |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | This document is the documentation update |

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
- **Requirement ID**: `REQ-006` (docs: one-line single-source statement)
- **Source issue**: issues/20261214-215048_ingestrev004_file-url-predicate-sites.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-175949_ingestrev004_file-url-predicate-sites.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-110544
- **Related target files**: `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`
