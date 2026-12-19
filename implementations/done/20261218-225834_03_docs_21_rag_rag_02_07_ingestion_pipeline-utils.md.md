## Goal

State at the crawl-to-chunk seam of `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md` that the carrier's chunk-only fields are placeholders the splitter does not read (REQ-005), one sentence at intent level.

## Scope
**Release unit**: N/A: not part of a release unit

- Modify: `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md` only.

## Assumptions

- Adversarial verification (20261218) against HEAD `09c92f60d` confirmed the Plan claim after the file's post-freeze change: lines 70-76 describe `read_crawl_json` returning a `CrawlDocument`, the single conversion at the `process_file` seam (`_read_source_data`), and the rest of the splitter operating on a `ChunkDocument`; neither sentence mentions that the chunk-only fields are placeholders — that is the gap this edit closes.
- `docs/21_rag/rag_02_07` is also targeted by the chunkrev008 and chunkrev010 Plans; both Scope Dependencies place their edits after earlier plans, and `tools/compute_plan_dependency_order.py` reports this Plan `Ready`. Sequencing dependency, not a conflict.
- `docs/21_rag/rag_04_dto-models-types.md` (lines 44-47) already documents the `""`-style crawl-stage placeholders; after the seq 01 code edit the code matches it, so rag_04 is read back and left unchanged (REQ-005).

## Design decisions

- One added sentence at the existing seam paragraph; roles and boundary wording only, no field table (REQ-005, Plan row wording).

## Alternatives considered

N/A: Option 2 (a dedicated DTO) is recorded and rejected in the Plan (UNK-01); this row documents Option 1's seam.

## Implementation
### Target file
`docs/21_rag/rag_02_07_ingestion_pipeline-utils.md`

### Procedure
1. After the seam sentences (lines 74-76), add one sentence: the conversion fills the chunk-only fields of the carrier with placeholder values, and the splitter does not read them — it computes the strategy and derives `source_file` itself (intent level, no field list).

### Method
Single-sentence addition in the existing paragraph; keep the page's one-claim-per-sentence pattern.

### Details
Wording must agree with the seq 01 docstring in `scripts/rag/ingestion/chunk_splitter.py` (one rule, two texts).

## Compatibility considerations

No other page changes; rag_04 stays as is because the code edit (seq 01) makes the existing documentation true.

## Security considerations

N/A: documentation text only.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- Read back `docs/21_rag/rag_04_dto-models-types.md` (Plan phase 3) and confirm no change is needed there.
- `uv run python tools/check_docs_consistency.py --domain rag` and `uv run python tools/check_docs_content_policy.py --strict` — clean (`rules/tool-gates.md` docs row).
- `uv run python tools/run_validation_gates.py` — green (AC-4).

## Completion criteria

AC-4: the seam sentence states the placeholder boundary at intent level and the docs gates pass.

## Out of Scope

Option 2, the DTO pages, the reader-side documentation, and the other pages of the rag docs.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261219-084959 | 20261219-084959 | One sentence added at the seam paragraph: the conversion fills the carrier's chunk-only fields with placeholder values the splitter does not read; it computes the strategy and derives source_file itself. |
| 2 | N/A: doc-only row, no tests added | N/A | — | — | Doc-only row, no tests added. |
| 3 | Run the docs checkers named in the Validation plan (`rules/tool-gates.md`) | Completed | 20261219-084959 | 20261219-084959 | rag_04 read back (Plan phase 3): no change needed, the seq 01 code edit makes its placeholder claim true. Docs checkers clean; wording agrees with the seq 01 docstring. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261219-084959 | 20261219-084959 | This document is the documentation update. |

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
- **Requirement ID**: `REQ-005` (Documentation Impact: seam placeholder sentence)
- **Source issue**: issues/20261215-004505_chunkrev005_chunk-document-carrier.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-185636_chunkrev005_chunk-document-carrier.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-225834
- **Related target files**: `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md`
