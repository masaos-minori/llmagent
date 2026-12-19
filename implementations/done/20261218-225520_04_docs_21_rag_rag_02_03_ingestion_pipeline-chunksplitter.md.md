## Goal

Make `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` state the per-path scope of `chunk_overlap`, the English oversized-sentence rule, and the min_chunk coverage of sentence-derived chunks (REQ-003), so the page no longer reads as a blanket rule.

## Scope
**Release unit**: N/A: not part of a release unit

- Modify: `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` only.

## Assumptions

- Adversarial verification (20261218) against HEAD `09c92f60d` confirmed the Plan claim: section 3.1.2 (line 41) states "text exceeding max_chunk is split" and "`chunk_overlap` prepends that many trailing characters of the next" as blanket sentences covering all paths; the sentence path applies neither without qualification (code at `chunk_english.py:105-118` has no overlap call and keeps oversized sentences whole).
- The min_chunk sentence in the same paragraph already says the discard applies "by the English and heading paths" — after this edit it must also cover sentence-derived English chunks, which the post-filter in `_chunk_english` already enforces on the stripped length (Plan Background correction: the Issue's "no min_chunk rule" claim was wrong; the deviation is only overlap and the whole-sentence cap exemption).
- Landing order: the chunkrev001 procedure (`implementations/20261218-223930_04_...`) adds the heading-exemption text to section 3.1.1 of this page first; this procedure then edits section 3.1.2 after it. The oversized-sentence rule is a second `max_chunk` exemption alongside the heading exemption, and the two sections must not contradict each other. Cross-plan overlap: this page is targeted by six Frozen Plans counting this one; `tools/compute_plan_dependency_order.py` reports this Plan `Ready`, and each sibling Scope Dependency places its edits after an earlier plan. Sequencing dependency, not a conflict.

## Design decisions

- Edit the existing 3.1.2 paragraph in place, qualifying each blanket sentence per path at intent level; no new section and no method table (REQ-003, Plan row wording).

## Alternatives considered

N/A: Option 2 (behavior change) is recorded and rejected in the Plan (UNK-01 recommendation, Option 1 taken).

## Implementation
### Target file
`docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md`

### Procedure
1. In the 3.1.2 paragraph (line 41), qualify the size sentence: on the English path a single sentence longer than `max_chunk` is kept whole, so a sentence-derived chunk may exceed `max_chunk` (the second exemption alongside the heading exemption stated in 3.1.1).
2. Qualify the overlap sentence: `chunk_overlap` applies to the code merge, the English paragraph merge and the Japanese merge; the English sentence split does not apply it between pieces.
3. Confirm the min_chunk sentence of the same paragraph reads as covering sentence-derived English chunks (dropped after merging, on the stripped length); qualify it if the existing wording would exclude them.

### Method
Sentence-level edits in 3.1.2 only; one claim per sentence; intent-level wording, no method names beyond what the page already cites (REQ-003).

### Details
Keep consistency with 3.1.1 (heading exemption, chunkrev001 text) and 3.1.4 (the Fits/Oversized/Undersized paths of the heading section): the new wording names existing behavior, not new behavior.

## Compatibility considerations

Must agree with the two docstrings (seq 02, 03) written by the same Plan: one rule in three texts (AC-1, AC-2).

## Security considerations

N/A: documentation text only.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run python tools/check_docs_consistency.py --domain rag` and `uv run python tools/check_docs_content_policy.py --strict` — clean (`rules/tool-gates.md` docs row).
- `uv run python tools/run_validation_gates.py` — green (AC-2).

## Completion criteria

AC-2: the page states the overlap scope per path and the oversized-sentence rule, matching the docstrings, and the docs gates pass.

## Out of Scope

Behavior changes (Option 2), sections 3.1.1 and 3.1.4 except where they would contradict the new 3.1.2 wording, the Japanese sentence rules, and the other pages of the rag docs.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261219-084959 | 20261219-084959 | 3.1.2 paragraph edited in place: the size sentence qualified with the sentence-path second exemption; the overlap sentence qualified per path (code merge, English paragraph merge, Japanese merge; not between sentence-split pieces); the min_chunk sentence confirms sentence-derived English chunks are dropped after merging on the stripped length. |
| 2 | N/A: doc-only row, no tests added | N/A | — | — | Doc-only row, no tests added. |
| 3 | Run the docs checkers named in the Validation plan (`rules/tool-gates.md`) | Completed | 20261219-084959 | 20261219-084959 | check_docs_consistency --domain rag and check_docs_content_policy --strict clean; wording agrees with the seq 02 and seq 03 docstrings. |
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
- **Requirement ID**: `REQ-003` (Documentation Impact: overlap scope per path and sentence rule)
- **Source issue**: issues/20261215-004504_chunkrev004_english-loop-duplication.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-185537_chunkrev004_english-loop-duplication.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-225520
- **Related target files**: `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md`
