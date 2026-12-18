## Goal

State the commit contract in `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md`: the store decides, the transaction executes and owns the in-transaction abort, and the commit result carries `doc_id` and `aborted_stale` (REQ-007).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Verification 20261218 at HEAD `0ae160159`: the ingestrev002/003 batches edited earlier paragraphs of this page, so the "unchanged" wording is superseded, but the anchors hold: section "4.9.2 Stale Payload Skips the Replace" at `:65-74` is still the page's only commit-adjacent section and states no commit result; no docs/21_rag page names get_or_create (confirmed by rg at HEAD).
- Superseded: the page is unchanged since the evidence revision `632771286`; the section "4.9.2 Stale Payload Skips the Replace" (`:62-67` area) is the page's only commit-adjacent text today — it already references `TransactionManager.commit` and the stale skip — and no section states the commit result (`Background` claim re-confirmed); no docs/21_rag page names get_or_create today (checked 20261218), so the rename adds a name rather than replacing one.
- Cross-batch: the ingestrev001, 002, 003, 004 and 005 batches each edit other paragraphs of this page (plan Assumptions); this row edits the commit-contract wording; compatible in any landing order, re-anchor by section title.

## Design decisions
- Extend the stale-skip section with the result contract rather than opening a new page section: the commit call returns `CommitResult` — the written row's `doc_id` and `aborted_stale`, the latter true exactly when the stale guard kept the stored row; one owner per decision: the store's decision method (new name `decide_existing_document`) decides registered/skip/replace, the commit executes the decision and owns only its in-transaction abort.
- The page keeps intent-level wording: field meanings, not signatures or line numbers (docs content policy).

## Alternatives considered
- A dedicated `TransactionManager` section: rejected — the page's granularity puts commit behavior under the existing freshness/skip section; a new section would duplicate the ownership statement `docs/21_rag/rag_02_05_ingestion_pipeline-document-manager.md` also states (seq 07).

## Implementation
### Target file
`docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md`

### Procedure
- Extend the stale-skip section per Design decisions; leave the ETag edge-case subsection, the configuration section and Keywords untouched unless a Keyword entry for the commit result is the page's established convention — follow the page's existing Keywords usage.

### Method
- Plan Phase 5, after the code phases (the page describes the post-change contract); run the docs gates.

### Details
- Wording must not restate skip/replace business rules (out of scope for the whole Plan): it states who decides, who executes, and what the result fields mean.

## Compatibility considerations
- The plan's read-back reference `docs/21_rag/rag_05_06-local-file-re-ingestion.md` (dash spelling; the Issue's underscore spelling does not exist) is not edited; read it to confirm the freshness wording stays consistent.
- `AC-7`: docs gates pass; the page reads as intent-level.

## Security considerations
N/A: documentation only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md` | docs gates + stale-reference scan | `uv run python tools/run_validation_gates.py`; `uv run python tools/detect_stale_references.py docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md` | Pass (AC-7) |

## Completion criteria
- The page states the one-owner split (store decides, transaction executes and aborts) and the meaning of both commit-result fields, without line numbers (REQ-007, AC-7).

## Out of Scope
- The document-manager ownership sentence (seq 07); the log field sentence (seq 08); every business rule about when skip/replace/abort happens.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | Docs updated 20261218; docs gates pass |
| 2 | N/A: doc-only row | N/A | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | Docs updated 20261218; docs gates pass |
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
- **Requirement ID**: `REQ-007` (commit contract and one owner per decision in the docs)
- **Source issue**: issues/20261214-215051_ingestrev007_dead-commit-parameters.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-180501_ingestrev007_dead-commit-parameters.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-114349
- **Related target files**: `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md`
