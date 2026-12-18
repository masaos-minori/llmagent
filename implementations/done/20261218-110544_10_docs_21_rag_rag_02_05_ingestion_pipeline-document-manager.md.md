## Goal

State in `docs/21_rag/rag_02_05_ingestion_pipeline-document-manager.md` that the document manager's local-file branch recognizes a local file through the shared rule (REQ-006).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Re-verified 20261218 at HEAD `6bf1c3e2d`: the existing-document handling paragraph (`:32`) names `handle_existing_document()` and the skip/replace rules, and the bullets at `:34`-`:37` carry the validator-equality and file hash rules without naming how a local file is recognized — exactly as the plan's row claims.
- Cross-plan anchoring (recorded in the plan's re-verification note): the ingestrev003 batch `20261218-104852` seq 08 has landed (commit `6bf1c3e2d`) — its shared-read sentence is now in the same paragraph after the skip/replace-flags sentence; this row's recognition sentence lands beside it (no duplication, no contradiction).

## Design decisions
- One added sentence in the existing-document handling paragraph: the file branch first asks the shared local-file rule in the RAG utilities (`is_local_file_url` (new)) to decide that a url names a local file, then applies the existing hash-comparison rule; the HTTP branch is unchanged.
- Intent-level wording; no line numbers (docs content policy).

## Alternatives considered
- Recording the recognition only in `rag_02_09`: rejected — the plan asks this page to state the class's dependency on the rule at the point where the skip/replace rules are described.

## Implementation
### Target file
`docs/21_rag/rag_02_05_ingestion_pipeline-document-manager.md`

### Procedure
- Extend the existing-document handling paragraph (`:32`-`:36` area) with the recognition sentence per Design decisions; keep the validator-equality, hash and freshness bullets untouched (including the ingestrev003 batch's sentence when it lands).

### Method
- Plan Phase 3.

### Details
- The page already describes SHA-256 hashes stored in the `etag` column for local files (`rag_02_02` carries the producer-side counterpart); this sentence only names who decides that a url is a local file.

## Compatibility considerations
- AC-5 readback: the page reads intent-level and `uv run python tools/run_validation_gates.py` passes for the changed doc.

## Security considerations
N/A: documentation only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `docs/21_rag/rag_02_05_ingestion_pipeline-document-manager.md` | docs gates + stale-reference scan | `uv run python tools/run_validation_gates.py`; `uv run python tools/detect_stale_references.py docs/21_rag/rag_02_05_ingestion_pipeline-document-manager.md` | Pass (AC-5) |

## Completion criteria
- The page states that the local-file branch recognizes a local-file URL through the shared rule (REQ-006, AC-5).

## Out of Scope
- The recognition change itself (seq 03); the shared-read sentence (ingestrev003 batch seq 08); `rag_02_09` (seq 08) and `rag_02_04` (seq 09).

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
- **Requirement ID**: `REQ-006` (docs: local-file branch uses the shared rule)
- **Source issue**: issues/20261214-215048_ingestrev004_file-url-predicate-sites.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-175949_ingestrev004_file-url-predicate-sites.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-110544
- **Related target files**: `docs/21_rag/rag_02_05_ingestion_pipeline-document-manager.md`
