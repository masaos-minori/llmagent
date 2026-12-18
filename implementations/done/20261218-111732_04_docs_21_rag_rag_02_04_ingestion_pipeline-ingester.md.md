## Goal

State the worker-count owner and the `embed_and_store` outcome vocabulary in `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` (REQ-007).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Re-verified 20261218 (implementation pass): the page changed since the evidence revision `632771286` (batches `20261218-101924` and `20261218-110544` edited other paragraphs). Re-anchored live: the `Parallel Embedding` bullet at `:59` and section `4.4 Embedding API` at `:89-98` (the exhausted-retry sentence ends the response paragraph at `:98`) — neither states the worker-count owner nor the whitespace-only outcome, exactly as the plan's row claims.
- Superseded record — Re-verified 20261218 at the planning pass: the page was unchanged since the evidence revision `632771286`; the `Parallel Embedding` bullet at `:57` already names `scripts/rag/ingestion/chunk_preparation.py` as the parallel owner and section `4.4 Embedding API` (`:88-96`) documents the request shape (`{"content": "{text}"}`), the response rules and the sentence that a broken response "is retried and ends as `embedding_failed`" — neither states that the worker count reaches only `ChunkFactory` nor the whitespace-only outcome, exactly as the plan's row claims.
- The sentences land after the production changes (plan Phase 3 follows Phase 2).
- Cross-plan: the ingestrev001 batch `20261218-101924` seq 08 edits this page's stage-sequence wrapper sentence (`:46-48` area) and the ingestrev004 batch `20261218-110544` seq 09 appends one sentence to its validation/quarantine paragraph (`:134-` area); different sections, compatible in any landing order — re-anchor by heading, not line number.

## Design decisions
- Extend the `Parallel Embedding` bullet: the thread count is owned by `ChunkFactory`, the only collaborator that receives `embed_workers` (the embedding service does not hold it) — the single-owner fact of REQ-007.
- Add one sentence to section `4.4 Embedding API` after the exhausted-retry outcome: a chunk whose content is whitespace-only never reaches the endpoint — it is reported as a validation failure (no request attempted), while an exhausted retry stays an embedding failure; this is the page-level counterpart of the `rag_05_04` table row (seq 05).
- Intent-level wording; no line numbers (docs content policy).

## Alternatives considered
- Documenting the outcome only in `rag_05_04`: rejected — the plan names this page as the place that states the owner and the `embed_and_store` outcome split where the embedding pipeline is described.

## Implementation
### Target file
`docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`

### Procedure
- Edit the `Parallel Embedding` bullet (`:57` area, re-anchor by bullet text) per Design decisions.
- Append the outcome sentence to section `4.4 Embedding API` after the `embedding_failed` sentence (`:96` area); do not touch the request/response rules or the dimension constant text.

### Method
- Plan Phase 3.

### Details
- The page keeps naming `chunk_preparation.py` (the module) alongside `ChunkFactory` (the class) so the owner sentence matches the code's naming.

## Compatibility considerations
- The ingestrev001 batch's chunk-read-cache procedures edit other paragraphs of this page (`:46` area per that batch's docs row); no overlap with these two anchors (recorded in that plan's overlap notes).
- AC-6 readback: the page reads intent-level; docs gates pass.

## Security considerations
N/A: documentation only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` | docs gates + stale-reference scan | `uv run python tools/run_validation_gates.py`; `uv run python tools/detect_stale_references.py docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` | Pass (AC-6) |

## Completion criteria
- The page states that `ChunkFactory` owns the worker count and that a whitespace-only chunk is a validation failure with no request while an exhausted retry is an embedding failure (REQ-007, AC-6).

## Out of Scope
- The production changes (seq 01/02); the tests (seq 03); the error-table row (seq 05); the config-owner sentence (seq 06).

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
- **Requirement ID**: `REQ-007` (docs: worker-count owner and outcome vocabulary)
- **Source issue**: issues/20261214-215049_ingestrev005_embedding-service-dead-workers.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-180140_ingestrev005_embedding-service-dead-workers.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-111732
- **Related target files**: `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`
