## Goal

Rewrite the `pipeline_utils.py` module summary in `docs/21_rag/rag_02_08_ingestion_pipeline-shared.md` so it no longer credits processed-sentinel checking or names `ChunkJsonRaw` — both deleted by the seq 01 procedure — and instead names what the module actually provides (REQ-004).

## Scope
**Release unit**: N/A: not part of a release unit

- Modify: `docs/21_rag/rag_02_08_ingestion_pipeline-shared.md` only (the `pipeline_utils.py` summary line 42).

## Assumptions

- Adversarial verification (20261218) against HEAD `09c92f60d` confirmed the Plan claim with the current anchor: the summary (line 42) reads "Shared I/O utilities ... reading chunk JSONs with validation, collecting source files, and checking processed sentinels. Provides the `ChunkJsonRaw` TypedDict for raw chunk/crawl JSON payload fields." — `is_already_processed` (the sentinel check) is at `pipeline_utils.py:396` and `ChunkJsonRaw` at `:360`, both deleted by seq 01 in the same batch, so both credits become false (Plan row: "the summary credits processed-sentinel checking and ChunkJsonRaw").
- What the module actually provides after the deletion (verified live): the strict payload TypedDicts (`CrawlJsonPayload`, `ChunkMetadata` after chunkrev007), the strict readers (`read_crawl_json`, `read_chunk_json`), the generation helpers (naming, manifest, pointer, validation, cleanup, temp composition after chunkrev010), source-file collection (`collect_source_files`), and the memo clearing the summary's other sentences describe.
- Cross-plan sequencing: the chunkrev011 procedure (`implementations/20261218-231948_04_...`) edits a different paragraph of this page (the `chunk_japanese.py` overview) earlier; the chunkrev014 Plan also targets this page later. `tools/compute_plan_dependency_order.py` reports this Plan `Ready` at position 12. Sequencing dependency, not a conflict.

## Design decisions

- Replace false credits with the surviving responsibilities at intent level (Plan row: "Module summary of pipeline_utils.py"); no per-function list, no internals (REQ-004).

## Alternatives considered

N/A: keeping the sentinel credit is impossible after the deletion (the function no longer exists); promoting `ChunkJsonRaw` is Plan Out-of-Scope (UNK-01).

## Implementation
### Target file
`docs/21_rag/rag_02_08_ingestion_pipeline-shared.md`

### Procedure
1. Rewrite the `pipeline_utils.py` summary sentence (line 42): the module provides the strict payload TypedDicts, the envelope-validated readers, the generation naming/validation/cleanup helpers, and source-file collection for the ingestion pipeline; remove the processed-sentinel credit and the `ChunkJsonRaw` mention (REQ-004).

### Method

One-sentence (or two-sentence) rewrite of a single summary line; the rest of the page — including the `chunk_japanese.py` overview edited by chunkrev011 — stays intact.

### Details

Wording must agree with the rag_02_03 rewrite (seq 02) and the helper names the chunkrev010 docs sentence introduced on rag_02_07 — one rule, several texts (docs-consistency gate enforces agreement).

## Compatibility considerations

No other page changes; the page's existing module-boundary and contract sentences stay.

## Security considerations

N/A: documentation text only.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run python tools/check_docs_consistency.py --domain rag` and `uv run python tools/check_docs_content_policy.py --strict` — clean (`rules/tool-gates.md` docs row).
- `uv run rg` over `docs/21_rag` shows no remaining `ChunkJsonRaw` mention (AC-3); `uv run python tools/run_validation_gates.py` — green (Plan phase 2-3).

## Completion criteria

AC-3: the page's summary names only mechanisms the module still provides, names no deleted symbol, and the docs gates pass.

## Out of Scope

The deleted definitions themselves (seq 01), the rag_02_03 sentences (seq 02), the `chunk_japanese.py` overview (chunkrev011), a docs-naming-unused-symbols gate (UNK-03), and the chunkrev014 edits to this page later.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261219-120147 | 20261219-120147 | Summary line rewritten, the processed-sentinel credit and the ChunkJsonRaw mention removed, and the surviving responsibilities named at intent level, the strict payload TypedDicts, the envelope-validated readers, the generation naming, validation, and cleanup helpers including the single temp-name composition, and source-file collection, plus one clause stating the chunk payload shape is owned by the writer and reader pair rather than a payload type. Wording agrees with the seq 02 rewrite and the helper names the chunkrev010 sentence introduced on rag_02_07. Citation shift, the line is 43 in the current file, construct verified. |
| 2 | N/A: doc-only row, no tests added | N/A | — | — |  |
| 3 | Run the docs checkers named in the Validation plan (`rules/tool-gates.md`) | Completed | 20261219-120147 | 20261219-120147 | check_docs_quality, check_docs_consistency --domain rag, and check_docs_content_policy --strict clean. AC-3 green, the summary names no deleted symbol. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261219-120147 | 20261219-120147 | This document is the documentation update |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Requirement ID**: `REQ-004` (Documentation Impact: module summary without false credits)
- **Source issue**: issues/20261215-004512_chunkrev012_unused-chunk-vocabulary.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-190300_chunkrev012_unused-chunk-vocabulary.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-232339
- **Related target files**: `docs/21_rag/rag_02_08_ingestion_pipeline-shared.md`
