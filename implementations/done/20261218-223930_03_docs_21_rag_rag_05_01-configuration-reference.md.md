## Goal

State the heading-chunk size exemption and its enforcement point in `docs/21_rag/rag_05_01-configuration-reference.md` (REQ-005: Documentation Impact) so the page states one rule with the code.

## Scope
**Release unit**: N/A: not part of a release unit

- Modify: `docs/21_rag/rag_05_01-configuration-reference.md` only.

## Assumptions

- Adversarial verification (20261218) confirmed the Plan claim after the file's post-freeze change: the page states the fallback threshold (line 47) and the conditional relation enforced in `ChunkSplitter.__init__` (line 48), and says nothing about `max_chunk` being exceeded by heading chunks — that is the gap this edit closes.
- Cross-plan overlap: this page is targeted by 6 Frozen Plans counting this one; each sibling Scope Dependency places its edits after an earlier plan, and `tools/compute_plan_dependency_order.py` reports this Plan first and `Ready`. Sequencing dependency, not a conflict; later plans see this page's added sentence.
- The shipped `md_snippet_max_chars = 600` above `max_chunk = 500` is treated as intentional until the owner says otherwise (Plan UNK-02 recommendation).

## Design decisions

- Add the exemption where the conditional relation is already stated, so the reader meets the rule once; no new section (Plan Design: docs gates read the two pages; no constant or signature re-listing, REQ-005).

## Alternatives considered

N/A: the Plan fixed Option 3 (documentation of the exemption); Options 1 and 2 are owner alternatives out of scope.

## Implementation
### Target file
`docs/21_rag/rag_05_01-configuration-reference.md`

### Procedure
1. Extend the `md_index_enable`/`md_snippet_max_chars` bullet (line 47): `.md`, `.markdown` and `.mdx` sources use heading chunking whatever the flag says, and a heading section up to `md_snippet_max_chars` is written as one chunk even when longer than `max_chunk`.
2. Extend the validation bullet (line 48): state that the `min_chunk <= md_snippet_max_chars <= max_chunk` relation is checked only when `md_index_enable` is true, which is why the shipped 600-versus-500 pair constructs cleanly with the flag off.

### Method
Sentence-level edits in the existing bullets; keep the page's existing wording pattern (one claim per sentence) and do not re-list constants or method signatures (REQ-005).

### Details
The enforcement point named by the Plan is `ChunkSplitter.__init__` in `scripts/rag/ingestion/chunk_splitter.py` (already named on line 48); keep that citation.

## Compatibility considerations

Must state the same rule as the code texts (seq 02) and `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` (seq 04); no wording conditional on `md_index_enable` for the exemption itself (AC-3).

## Security considerations

N/A: documentation text only.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run python tools/check_docs_consistency.py --domain rag` and `uv run python tools/check_docs_content_policy.py --strict` — clean (`rules/tool-gates.md` docs row).
- `uv run python tools/run_validation_gates.py` — green.

## Completion criteria

AC-3: the page states the exemption, the unconditional `.md` path and where the relation is enforced, matching the code texts, and the docs gates pass.

## Out of Scope

Options 1 and 2, config-value decisions (UNK-01, UNK-02), and the other pages of the rag docs.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261219-084959 | 20261219-084959 | Two edits applied: the heading exemption added to the md_snippet_max_chars sentence; the min_chunk/max_chunk/md_snippet_max_chars relation qualified as checked only when md_index_enable is true (explains the shipped 600-vs-500 pair). |
| 2 | N/A: doc-only row, no tests added | N/A | — | — | Doc-only row, no tests added. |
| 3 | Run the docs checkers named in the Validation plan (`rules/tool-gates.md`) | Completed | 20261219-084959 | 20261219-084959 | check_docs_consistency --domain rag and check_docs_content_policy --strict clean (batch run). |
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
- **Requirement ID**: `REQ-005` (Documentation Impact: state the rule)
- **Source issue**: issues/20261215-004501_chunkrev001_heading-chunk-size-bound.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-185253_chunkrev001_heading-chunk-size-bound.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-223930
- **Related target files**: `docs/21_rag/rag_05_01-configuration-reference.md`
