## Goal

Extend `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md` to name which stages call the strict reader and how the run-scoped memo relates to it (REQ-007, AC-6).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Re-verified 20261218: the page is `changed:` since the evidence revision `632771286` (the crawlrev batch), but the cited passage still reads as the plan describes: `read_chunk_json` is described at `:72-75` ("`read_chunk_json(path)` validates a chunk JSON file and returns a `ChunkDocument`...") without naming its callers.
- Cross-plan check: `chunkrev007`/`010`/`012` target other sentences of this page (generation vocabulary, manifest helpers); this edit adds to the reader paragraph only (compatible, recorded in the plan's Design overlap notes).

## Design decisions
- One addition after the `read_chunk_json` description: `ChunkReadCache` (same module) is the run-scoped memo the ingestion stages — grouping (`ChunkGroupingStrategy.group`), the group check (`RagIngester.ingest_url_group`), the embedding step (`EmbeddingService.embed_and_store`), and `FileRouter`'s sidecar and move-failure lookups — call instead of `read_chunk_json` directly; the writer-side `validate_generation` keeps calling `read_chunk_json` directly.
- Mechanics stated minimally: key is path plus file identity, memo cleared at the start and end of each `ingest_all` run; no lock or code detail.

## Alternatives considered
- A new section for the cache: rejected — one sentence at the existing reader paragraph keeps the page's flow (the plan's row is "which stages call the strict reader and the run-scoped memo").

## Implementation
### Target file
`docs/21_rag/rag_02_07_ingestion_pipeline-utils.md`

### Procedure
- Immediately after the `read_chunk_json`/`ChunkDocument` paragraph (`:72-75`), add a short paragraph per Design decisions naming `ChunkReadCache` and the four reader-side stages, the writer-side exception (`validate_generation`), and the per-run lifetime.

### Method
- One additive edit; leave the envelope, generation-helper, and pointer sentences above untouched.

### Details
- Matches `docs/00_index.md` mapping for the ingestion-utils page; no other docs page is edited by this row.

## Compatibility considerations
- After seq 01-05 land, the page must describe the shipped call sites exactly; if a later ingestrev plan (008/009/010/012) re-shapes a named stage, that plan's own doc row updates the page.

## Security considerations
N/A: documentation only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md` | prose + stale-reference scan | `uv run python tools/detect_stale_references.py docs/21_rag/rag_02_07_ingestion_pipeline-utils.md` | Green |

## Completion criteria
- The page names the four ingestion reader stages and the run-scoped memo, and keeps `validate_generation` on the direct reader (AC-6).

## Out of Scope
- Stage-sequence prose (rag_02_04, seq 08); sidecar source sentence (rag_02_06, seq 09).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261218-133508 | 20261218-133508 | Files: docs/21_rag/rag_02_07_ingestion_pipeline-utils.md |
| 2 | N/A: doc-only row | N/A | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261218-133508 | 20261218-134631 | ChunkReadCache paragraph added after the reader paragraph; stale scan + gates green; row 3 closes with the end-of-batch full run |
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
- **Requirement ID**: `REQ-007` (reader callers and run-scoped memo)
- **Source issue**: issues/20261214-215045_ingestrev001_duplicate-chunk-artifact-parsing.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-175223_ingestrev001_duplicate-chunk-artifact-parsing.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-101924
- **Related target files**: `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md`
