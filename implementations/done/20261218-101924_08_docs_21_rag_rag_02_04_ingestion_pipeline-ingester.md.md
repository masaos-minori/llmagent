## Goal

Update `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` intent-level: the stage sequence names the run-scoped reader, and the `RagIngester._read_chunk_json()` wrapper sentence is removed (REQ-007, AC-6).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Re-verified 20261218: the page is unchanged since the evidence revision `632771286`; the wrapper sentence spans `rag_02_04...md:44-48` — "`... of one generation form one group; `RagIngester._read_chunk_json()` (`scripts/rag/ingestion/ingester.py`, calling `read_chunk_json()`) is its wrapper, used within `ingester.py`." (the plan cited `:46-48`; the sentence begins at `:46` mid-line and the wrapper naming occupies `:46-48`).
- Cross-plan check: the page is also targeted by `ingestrev004`/`005`/`009`/`010`/`012` and `chunkrev` pages; each plan's doc row edits different sentences (recorded in each plan's Design; no contradiction found).

## Design decisions
- Docs stay intent-level: name the single per-run read memo (`ChunkReadCache`) as what each stage receives; do not document lock mechanics or cache key composition (implementation detail owned by `rag_02_07`).

## Alternatives considered
- Leave the wrapper sentence and add a note: rejected — REQ-007 explicitly removes the sentence naming the deleted wrapper.

## Implementation
### Target file
`docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`

### Procedure
- Delete the `RagIngester._read_chunk_json()` wrapper clause (`:46-48`) and rejoin the sentence so the grouping-key description ends at "...form one group".
- Add one intent-level sentence to the stage-sequence area: within one `ingest_all` run, the grouping stage, the group check, the embedding step, and the failure-sidecar writer read each chunk file through one run-scoped read memo (`ChunkReadCache`, `scripts/rag/ingestion/pipeline_utils.py`), so each file is validated once per run.

### Method
- Two local edits in the run-flow area; do not touch the journal, routing-status, or summary paragraphs.

### Details
- No line-number or count claims are added to the page.

## Compatibility considerations
- The page is a confirmation target: after seq 01-05 land, the page must describe the shipped shape (single memo, no wrapper).

## Security considerations
N/A: documentation only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` | prose + stale-reference scan | `uv run python tools/detect_stale_references.py docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`; `rg "_read_chunk_json" docs/` | Green; no sentence names the deleted wrapper |

## Completion criteria
- The page contains no reference to `_read_chunk_json` and states the single read memo as the stage-shared reader (AC-6).

## Out of Scope
- Cache mechanics description (rag_02_07, seq 10); sidecar source sentence (rag_02_06, seq 09).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261218-133322 | 20261218-133322 | Files: docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md |
| 2 | N/A: doc-only row | N/A | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261218-133322 | 20261218-134631 | wrapper sentence removed; run-scoped memo sentence added; rg and stale scan green; row 3 closes with the end-of-batch full run |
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
- **Requirement ID**: `REQ-007` (docs update, wrapper sentence removal)
- **Source issue**: issues/20261214-215045_ingestrev001_duplicate-chunk-artifact-parsing.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-175223_ingestrev001_duplicate-chunk-artifact-parsing.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-101924
- **Related target files**: `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`
