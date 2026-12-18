## Goal

State in `docs/21_rag/rag_02_05_ingestion_pipeline-document-manager.md` where stored freshness is read and that the class writes none (REQ-008).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Re-verified 20261218 after both earlier batches landed: the page is unchanged since the evidence revision `632771286` (the 103626 and 101924 batches did not edit it); the existing-document handling paragraph (`:32`) names `handle_existing_document()` and the skip/replace rules, and the following bullets (`:34-37`) already state the freshness fields are "written by the document re-insert inside the same transaction, under the `ETagManager` guard" — no sentence names the reads or the dead parameters, exactly as the plan's row claims.
- The page never names `fetched_at` as a parameter or is_file_url (re-checked), so the parameter deletions need no wording removal; only the read-consolidation sentence is added.

## Design decisions
- One added sentence in the existing-document handling paragraph: both the skip/replace decision branches read the stored row through the single shared freshness reader (`read_stored_freshness` (new), owned by the `ETagManager` module), at most once per decision — and the class itself performs no freshness write (the re-insert wording already says so; the new sentence makes it explicit).
- Intent-level wording; no line numbers or counts (docs content policy).

## Alternatives considered
- Rewriting the whole skip/replace bullet list: rejected — the rules are correct today; only the read location and the "writes none" claim are new information.

## Implementation
### Target file
`docs/21_rag/rag_02_05_ingestion_pipeline-document-manager.md`

### Procedure
- Extend the existing-document handling paragraph (`:32`-`:36` area): add the single-shared-read sentence and the "the class performs no freshness write" statement, keeping the existing validator-equality and `file://` hash rules untouched.
- Do not add or remove any other sentence; `docs/21_rag/rag_05_06_local-file-re-ingestion.md` is read-back only (its hash-comparison description stays true: outcomes are unchanged).

### Method
- Plan Phase 5.

### Details
- Cross-plan note: the ingestrev002 batch's seq 04 rewrites `rag_02_06` section 4.9 around the same fact; this page's sentence is about `DocumentManager`'s read only — no duplicated paragraph, no contradiction in any landing order.

## Compatibility considerations
- AC-7 readback: the page reads intent-level and `uv run python tools/run_validation_gates.py` passes for the changed doc.

## Security considerations
N/A: documentation only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `docs/21_rag/rag_02_05_ingestion_pipeline-document-manager.md` | docs gates + stale-reference scan | `uv run python tools/run_validation_gates.py`; `uv run python tools/detect_stale_references.py docs/21_rag/rag_02_05_ingestion_pipeline-document-manager.md` | Pass (AC-7) |

## Completion criteria
- The page states the single shared read and the no-write property of the class (REQ-008, AC-7).

## Out of Scope
- The `rag_02_06` section 4.9 wording (seq 09); `rag_05_06` (read-back only).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261218-151212 | 20261218-151212 | 20261218: single-shared-read + no-write sentence added |
| 2 | N/A: doc-only row | N/A | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261218-152215 | 20261218-152215 | 20261218 batch-end validation: directory 580 green; full suite 20057 passed 1 skipped; diff-cover 100% (40 lines); mypy 719 files; lint-imports 10 kept; validation gates pass |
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
- **Requirement ID**: `REQ-008` (docs: read location and no-write statement)
- **Source issue**: issues/20261214-215047_ingestrev003_freshness-query-duplication.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-175723_ingestrev003_freshness-query-duplication.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-104852
- **Related target files**: `docs/21_rag/rag_02_05_ingestion_pipeline-document-manager.md`
