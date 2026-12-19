## Goal

Name `build_sudachi_tokenizer` as the construction seam in the `chunk_japanese.py` module overview of `docs/21_rag/rag_02_08_ingestion_pipeline-shared.md` (REQ-006), one sentence, no internals.

## Scope
**Release unit**: N/A: not part of a release unit

- Modify: `docs/21_rag/rag_02_08_ingestion_pipeline-shared.md` only.

## Assumptions

- Adversarial verification (20261218) confirmed the Plan claim after the freshness check reported this file unchanged since the evidence revision: the `chunk_japanese.py` overview (line 34) describes SplitMode.C-based chunking with no construction seam named — that is the gap this sentence closes.
- No other memo2-plan targets this page, so no cross-plan sequencing applies here. `tools/compute_plan_dependency_order.py` reports this Plan `Ready` at position 11.

## Design decisions

- One sentence appended to the existing module-overview paragraph (Plan row: "Name the factory in the module overview"): the seam is named as behavior ("tokenizer construction goes through `build_sudachi_tokenizer()`") with no dictionary, resolver or Protocol detail (REQ-006).

## Alternatives considered

N/A: the Plan fixed the single-sentence scope; describing the Protocol or dictionary resolution is out of scope.

## Implementation
### Target file
`docs/21_rag/rag_02_08_ingestion_pipeline-shared.md`

### Procedure
1. In the `chunk_japanese.py` overview paragraph (line 34), add one sentence: the Sudachi tokenizer is built once through `build_sudachi_tokenizer()`, the single chunk-side construction seam, so tests can substitute a tokenizer without patching Sudachi internals (REQ-006).

### Method

Single-sentence addition; keep the page's one-claim-per-sentence pattern.

### Details

Wording must agree with the seq 01 factory name and the seq 02 one-call-per-construction contract — one rule, two texts.

## Compatibility considerations

No other page changes; other sections of the page stay intact.

## Security considerations

N/A: documentation text only.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run python tools/check_docs_consistency.py --domain rag` and `uv run python tools/check_docs_content_policy.py --strict` — clean (`rules/tool-gates.md` docs row).
- `uv run python tools/run_validation_gates.py` — green (AC-5).

## Completion criteria

AC-5: the page names the factory as the construction seam at intent level, with no internals, and the docs gates pass.

## Out of Scope

SplitMode.C mechanics, dictionary resolution details, the Protocol signature, and the query-side wrapper (UNK-02).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261219-120145 | 20261219-120145 | One sentence added to the chunk_japanese overview, the tokenizer is built once through build_sudachi_tokenizer, the single chunk-side construction seam, so tests can substitute a tokenizer without patching Sudachi internals. Wording agrees with the seq 01 factory name and the one-call-per-construction contract. |
| 2 | N/A: doc-only row, no tests added | N/A | — | — |  |
| 3 | Run the docs checkers named in the Validation plan (`rules/tool-gates.md`) | Completed | 20261219-120146 | 20261219-120146 | check_docs_consistency --domain rag and check_docs_content_policy --strict clean. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261219-120146 | 20261219-120146 | This document is the documentation update |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Requirement ID**: `REQ-006` (Documentation Impact: factory named as the construction seam)
- **Source issue**: issues/20261215-004511_chunkrev011_sudachi-vocabulary-split.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-190209_chunkrev011_sudachi-vocabulary-split.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-231948
- **Related target files**: `docs/21_rag/rag_02_08_ingestion_pipeline-shared.md`
