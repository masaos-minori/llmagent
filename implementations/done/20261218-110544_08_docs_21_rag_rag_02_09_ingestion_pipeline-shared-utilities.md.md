## Goal

Name the local-file URL rule and its empty-path decision beside `validate_url` in `docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md` (REQ-006).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Re-verified 20261218: the page is unchanged since the evidence revision `632771286`; the bullet at `:50` states "validate_url() returns true only for an http or https URL with a non-empty host" — no sentence names a local-file rule or the empty-path case, exactly as the plan's row claims.
- The rule sentence lands after seq 01 adds the predicate (plan Phase 3 follows Phase 1).

## Design decisions
- One new bullet directly after the `validate_url` bullet: the shared utilities also own the local-file URL rule (`is_local_file_url` (new)) — a `file://` URL with a non-empty remainder is a local-file URL and a `file://` URL with nothing after the scheme is not, so an artifact carrying it is rejected with the validation-failure reason. Naming the function is allowed by the docs policy (method-level); line numbers and read-count tables are not used.
- The `validate_url` bullet itself stays byte-identical (its behavior is out of scope).

## Alternatives considered
- Recording the decision only in the pipeline pages: rejected — `rag_02_09` is the page that documents the shared-utility vocabulary; the plan names it as the home of the empty-path decision (AC-5).

## Implementation
### Target file
`docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md`

### Procedure
- Insert the new bullet after the `validate_url` bullet (`:50` area, re-anchor by the bullet text) with the wording per Design decisions; no other sentence changes.

### Method
- Plan Phase 3.

### Details
- The bullet describes the decision, not the implementation expression; the private prefix constant is an implementation detail and is not documented.

## Compatibility considerations
- Cross-plan: the ingestrev003 batch `20261218-104852` does not touch this page; no other open procedure edits `rag_02_09` (re-verified against the open batches `20261218-101924` and `20261218-104852`).
- AC-5 readback: the page states the rule and the empty-path decision; docs gates pass.

## Security considerations
N/A: documentation only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md` | docs gates + stale-reference scan | `uv run python tools/run_validation_gates.py`; `uv run python tools/detect_stale_references.py docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md` | Pass (AC-5) |

## Completion criteria
- The page names the shared local-file rule and records that a `file://` URL with an empty path is not a local-file URL (REQ-006, AC-5).

## Out of Scope
- The rule implementation (seq 01); the ingester page (seq 09) and the document-manager page (seq 10); `rag_02_02` and `rag_05_06-local-file-re-ingestion.md` (reference only).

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
- **Requirement ID**: `REQ-006` (docs: rule name and empty-path decision beside `validate_url`)
- **Source issue**: issues/20261214-215048_ingestrev004_file-url-predicate-sites.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-175949_ingestrev004_file-url-predicate-sites.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-110544
- **Related target files**: `docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md`
