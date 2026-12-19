## Goal

Add one sentence to `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` naming the module that owns the chunk grouping keys and stating that a missing key fails instead of being ignored (REQ-006), without restating the key list.

## Scope
**Release unit**: N/A: not part of a release unit

- Modify: `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` only.

## Assumptions

- Adversarial verification (20261218) against HEAD `09c92f60d` confirmed the Plan claim: the section 3.1 paragraph (line 33) already states the payload shapes `CrawlJsonPayload`, `ChunkJsonRaw` and `ChunkMetadata` are in `scripts/rag/ingestion/pipeline_utils.py` — false today (the type is in `chunk_splitter.py:118-132`) and made true by the seq 01/02 code edits, so no rewording of that sentence is needed (Plan Step 2 correction); what is missing is the ownership statement for the grouping keys and the strict-lookup behavior — that is this sentence.
- Cross-plan overlap: this page is targeted by six Frozen Plans counting this one; the chunkrev001 procedure (`implementations/20261218-223930_04_...`) and the chunkrev004 procedure (`implementations/20261218-225520_04_...`) edit other sections of the page earlier. `tools/compute_plan_dependency_order.py` reports this Plan `Ready` at position 7. Sequencing dependency, not a conflict.
- The key list is deliberately not restated on the page (REQ-006), and the key set itself is an owner question the Plan leaves open (UNK-02).

## Design decisions

- One added sentence in the same paragraph as the payload-shape attribution, so the reader meets ownership once; intent-level wording, no field table (REQ-006).

## Alternatives considered

N/A: the Plan fixed the move-then-document route (UNK-01 recommendation); keeping the type local would have required rewording the existing sentence instead.

## Implementation
### Target file
`docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md`

### Procedure
1. After the payload-shapes sentence (line 33), add one sentence: the chunk grouping keys are owned by `ChunkMetadata` in `scripts/rag/ingestion/pipeline_utils.py`, the generation-id digest is derived from its declaration order, and a metadata mapping missing one of the keys raises instead of hashing a placeholder (REQ-006).

### Method
Single-sentence addition; keep the page's one-claim-per-sentence pattern; do not list the key names (REQ-006).

### Details
Read back after the seq 01/02 code edits land: the existing payload-shapes sentence must then match the code (it becomes true), and this new sentence must agree with the seq 01 docstring wording.

## Compatibility considerations

No other page changes; the rag_02_03 sentences from chunkrev001 (3.1.1) and chunkrev004 (3.1.2) stay intact — this edit only appends to the section 3.1 paragraph.

## Security considerations

N/A: documentation text only.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run python tools/check_docs_consistency.py --domain rag` and `uv run python tools/check_docs_content_policy.py --strict` — clean (`rules/tool-gates.md` docs row).
- `uv run python tools/run_validation_gates.py` — green (AC-5).

## Completion criteria

AC-5: the page names the owner of the grouping keys and the fail-loud behavior at intent level, the key list is not restated, and the docs gates pass.

## Out of Scope

The key set and order (UNCHANGED), the other pages of the rag docs, and sections of this page edited by earlier plans.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261219-093841 | 20261219-093841 | One sentence added after the payload-shapes sentence in the section 3.1 paragraph: the grouping keys are owned by `ChunkMetadata`, the digest takes them in declaration order, and a mapping missing one raises instead of hashing a placeholder. No key names listed. Read back after the seq 01/02 edits: the existing attribution sentence is now true against the code. |
| 2 | N/A: doc-only row, no tests added | Completed | 20261219-093841 | 20261219-093841 | N/A: doc-only row, nothing added. |
| 3 | Run the docs checkers named in the Validation plan (`rules/tool-gates.md`) | Completed | 20261219-093841 | 20261219-093841 | `check_docs_consistency.py --domain rag` and `check_docs_content_policy.py --strict` clean; the full gate run for the run unit green. Sentences added by chunkrev001 (3.1.1) and chunkrev004 (3.1.2) intact. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261219-093841 | 20261219-093841 | This document is the documentation update; the sentence is the update itself. |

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
- **Requirement ID**: `REQ-006` (Documentation Impact: grouping-key ownership sentence)
- **Source issue**: issues/20261215-004507_chunkrev007_chunk-metadata-key-duplication.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-185816_chunkrev007_chunk-metadata-key-duplication.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-230437
- **Related target files**: `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md`
