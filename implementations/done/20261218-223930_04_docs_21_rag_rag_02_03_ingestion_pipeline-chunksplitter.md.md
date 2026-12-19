## Goal

State the heading-chunk size exemption in section 3.1.1 of `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` (REQ-005: Documentation Impact) so the page states one rule with the code and with `docs/21_rag/rag_05_01-configuration-reference.md`.

## Scope
**Release unit**: N/A: not part of a release unit

- Modify: `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` only.

## Assumptions

- Adversarial verification (20261218) confirmed the Plan claim at current HEAD: section 3.1.1 (line 37) says `md_snippet_max_chars` "bounds one heading section" before fallback, sections 3.1.2-3.1.4 describe the Fits/Oversized/Undersized paths (lines 51-54), and nowhere does the page say a Fits heading chunk may exceed `max_chunk` — that is the gap.
- Section 3.1.2 (line 41) states "min_chunk and max_chunk bound chunk size" in general terms; after the 3.1.1 edit the executor must confirm the two sections do not read as contradicting each other (the qualifier belongs in 3.1.1 per the Plan row, keep 3.1.2's text-splitting wording).
- Cross-plan overlap: this page is targeted by 6 Frozen Plans counting this one; `tools/compute_plan_dependency_order.py` reports this Plan first and `Ready`, and each sibling Scope Dependency places its page edits after an earlier plan. Sequencing dependency, not a conflict.

## Design decisions

- State the exemption in 3.1.1, the page's configuration section, rather than in 3.1.4, which already describes the three section paths accurately (Plan row: "Section 3.1.1 states the exemption").

## Alternatives considered

N/A: the Plan fixed Option 3 (documentation of the exemption); Options 1 and 2 are owner alternatives out of scope.

## Implementation
### Target file
`docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md`

### Procedure
1. In section 3.1.1, after the sentence on line 37, state: `.md`, `.markdown` and `.mdx` sources use heading chunking whatever `md_index_enable` is, and a heading section that fits within `md_snippet_max_chars` is written as one chunk even when it is longer than `max_chunk`.
2. Add to the same section that the `min_chunk`/`max_chunk`/`md_snippet_max_chars` relation is validated only when `md_index_enable` is true (the enforcement point is `ChunkSplitter.__init__`), so the exemption is not a configuration error.

### Method
Sentence-level edits in 3.1.1 only; one claim per sentence; do not re-list constants or method signatures (REQ-005). Do not restate `max_chunk` as a global ceiling anywhere on the page (AC-3).

### Details
Keep consistency with 3.1.3 (unconditional `.md` detection, line 45) and 3.1.4 (Fits bullet, line 51): the new text names the same behavior, not a new one.

## Compatibility considerations

Must state the same rule as the code texts (seq 02) and `docs/21_rag/rag_05_01-configuration-reference.md` (seq 03); no wording conditional on `md_index_enable` for the exemption itself (AC-3).

## Security considerations

N/A: documentation text only.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run python tools/check_docs_consistency.py --domain rag` and `uv run python tools/check_docs_content_policy.py --strict` — clean (`rules/tool-gates.md` docs row).
- `uv run python tools/run_validation_gates.py` — green.

## Completion criteria

AC-3: 3.1.1 states the exemption, the unconditional `.md` path and the conditional validation, matching the code texts and rag_05_01, and the docs gates pass.

## Out of Scope

Options 1 and 2, config-value decisions (UNK-01, UNK-02), sections 3.1.2-3.1.4 wording except where it would contradict the new 3.1.1 text, and the other pages of the rag docs.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261219-084959 | 20261219-084959 | 3.1.1 edit applied (heading exemption + construction-time validation note). The same page's 3.1.2 was edited by the chunkrev004 procedure in the same batch; the two sections agree. |
| 2 | N/A: doc-only row, no tests added | N/A | — | — | Doc-only row, no tests added. |
| 3 | Run the docs checkers named in the Validation plan (`rules/tool-gates.md`) | Completed | 20261219-084959 | 20261219-084959 | Docs checkers clean (batch run). |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261219-085200 | 20261219-085200 | This document is the documentation update. |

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
- **Related target files**: `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md`
