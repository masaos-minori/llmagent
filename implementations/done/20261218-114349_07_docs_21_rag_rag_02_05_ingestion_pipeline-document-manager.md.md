## Goal

State in `docs/21_rag/rag_02_05_ingestion_pipeline-document-manager.md` which method decides skip/replace and which executes it: the store's decision method owns the decision, delegating to `handle_existing_document` for a registered URL, and the commit executes the outcome (REQ-007).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Verification 20261218 at HEAD `0ae160159`: the page's "Existing-document handling" paragraph (`:32`) is the live anchor (edited by the ingestrev002/003/004 batches, so the "unchanged" wording is superseded); the paragraph describes `handle_existing_document` and still names no store decision method. No docs/21_rag page names get_or_create (confirmed by rg at HEAD).
- Superseded: the page is unchanged since the evidence revision `632771286`; the page describes `handle_existing_document` ("returns the document id together with a skip flag and a replace-chunks flag", `:32` area) and does not name the store's decision method today — the omission the row corrects; no docs/21_rag page names get_or_create today (checked 20261218).
- Cross-batch: the ingestrev003 batch `20261218-104852` and the ingestrev004 batch `20261218-110544` also target this page in different paragraphs (plan Assumptions); compatible in any landing order; re-anchor by section text.

## Design decisions
- One ownership sentence next to the existing-document-handling text: for a registered URL the store's decision method (`decide_existing_document`) asks `handle_existing_document` and returns its decision unchanged; `TransactionManager.commit` executes the decision and owns only its in-transaction stale abort. The page names the new method — it names no old method because none appears in the docs today.
- Flag-meaning wording stays as the page already words it; the sentence adds ownership, not semantics.

## Alternatives considered
- Putting the ownership statement only on the supporting-components page (seq 06): rejected — the plan's Documentation Impact assigns the decision-owner sentence to this page, and the page is where readers learn how a registered URL is handled.

## Implementation
### Target file
`docs/21_rag/rag_02_05_ingestion_pipeline-document-manager.md`

### Procedure
- Add the ownership sentence per Design decisions next to the existing-document-handling text; leave the freshness and force wording untouched.

### Method
- Plan Phase 5; run the docs gates.

### Details
- Intent-level wording; no line numbers, no signatures (docs content policy).

## Compatibility considerations
- The statement must not contradict seq 06's commit-contract wording: seq 07 owns "who decides", seq 06 owns "what the commit returns".
- `AC-7`: docs gates pass.

## Security considerations
N/A: documentation only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `docs/21_rag/rag_02_05_ingestion_pipeline-document-manager.md` | docs gates + stale-reference scan | `uv run python tools/run_validation_gates.py`; `uv run python tools/detect_stale_references.py docs/21_rag/rag_02_05_ingestion_pipeline-document-manager.md` | Pass (AC-7) |

## Completion criteria
- The page names the decision method, states that it owns the registered/skip/replace decision and delegates to `handle_existing_document`, and states that the commit only executes it (REQ-007, AC-7).

## Out of Scope
- The commit-result fields (seq 06); the log field (seq 08); `handle_existing_document`'s own behavior (owned by the ingestrev003 batch).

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
- **Requirement ID**: `REQ-007` (decision ownership in the docs)
- **Source issue**: issues/20261214-215051_ingestrev007_dead-commit-parameters.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-180501_ingestrev007_dead-commit-parameters.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-114349
- **Related target files**: `docs/21_rag/rag_02_05_ingestion_pipeline-document-manager.md`
