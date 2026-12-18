## Goal

State in `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md` section 4.9 that one stored-freshness read is shared by the skip/replace decision and the resolution (REQ-008).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Re-verified 20261218: the page is unchanged since the evidence revision `632771286`; section `4.9` (`:29-34`) describes the guard modes, `4.9.1` the edge cases and `4.9.2` ("Stale Payload Skips the Replace", `:62-81`) the commit-level skip — no sentence yet names a read count or a shared reader, as the plan's row claims.
- Landing order and cross-plan anchoring: the ingestrev002 batch's seq 04 rewrites the `4.9` intro and the `4.9.1` end (retirement sentence), and the ingestrev001 batch's seq 09 adds its sentence at the end of `4.9.2`; this row adds the shared-read sentence in the `4.9` intro area — three different paragraphs of the same section, compatible in any order (recorded in both plans' re-verification notes; re-anchor by heading, not line number, if another batch landed first).

## Design decisions
- One sentence in the section intro: the skip/replace decision (`handle_existing_document`) and the freshness resolution (`is_stale_incoming`, `resolve_incoming`) read the stored row through one shared reader (`read_stored_freshness` (new) in the `ETagManager` module), at most one read per decision call — the single place the page says how many reads a decision costs.
- Intent-level wording; no line numbers (docs content policy).

## Alternatives considered
- Duplicating the statement in `4.9.1` and `4.9.2`: rejected — the plan asks for the single shared-read statement; repeating counts invites divergence.

## Implementation
### Target file
`docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md`

### Procedure
- In section `4.9`'s intro paragraph, add the shared-read sentence per Design decisions (after the live-guard API description the ingestrev002 seq 04 creates, if that batch landed first).
- Keep `4.9.1` edge cases and `4.9.2` untouched (aside from other batches' recorded sentences); do not touch `4.10` or `docs/21_rag/rag_02_05_ingestion_pipeline-document-manager.md` (seq 08 owns it).

### Method
- Plan Phase 5.

### Details
- The sentence names methods (level allowed by the docs policy) but not line numbers or read-count tables.

## Compatibility considerations
- AC-7 readback: the section states one shared read; gates pass for the changed doc.

## Security considerations
N/A: documentation only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md` | docs gates + stale-reference scan | `uv run python tools/run_validation_gates.py`; `uv run python tools/detect_stale_references.py docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md` | Pass (AC-7) |

## Completion criteria
- Section 4.9 states the single shared stored-freshness read used by both the decision and the resolution (REQ-008, AC-7).

## Out of Scope
- The intro rewrite and retirement record (ingestrev002 seq 04); the `4.9.2` end sentence (ingestrev001 seq 09); `rag_02_05` (seq 08).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | |
| 2 | N/A: doc-only row | N/A | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |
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
- **Requirement ID**: `REQ-008` (docs: single shared read statement)
- **Source issue**: issues/20261214-215047_ingestrev003_freshness-query-duplication.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-175723_ingestrev003_freshness-query-duplication.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-104852
- **Related target files**: `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md`
