## Goal

Rewrite the two sentences in `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` that name `ChunkJsonRaw` so they name the mechanism that really enforces the chunk payload shape — the writer and reader pair and the field contract table with the drift gate (REQ-003) — after the symbol's deletion by the seq 01 procedure.

## Scope
**Release unit**: N/A: not part of a release unit

- Modify: `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` only (the payload-shapes sentence at line 33 and the section 3.4 sentence at line 93).

## Assumptions

- Adversarial verification (20261218) against HEAD `09c92f60d` confirmed the Plan claims with current anchors: line 33 ends with the payload-shapes sentence naming `CrawlJsonPayload`, `ChunkJsonRaw` and `ChunkMetadata` in `pipeline_utils.py`, and line 93 states "The exact output JSON shape is `ChunkJsonRaw` ... the field contract is in 3.4a"; `ChunkJsonRaw` exists at `pipeline_utils.py:360` today and is deleted by seq 01 in the same batch, so both sentences would name a nonexistent symbol if left as is.
- Cross-plan sequencing: the chunkrev007 procedure (`implementations/20261218-230437_04_...`) adds the grouping-key ownership sentence to the same section 3.1 paragraph, and the chunkrev010 procedure (`implementations/20261218-231510_04_...`) edits the sibling rag_02_07 page earlier; the Plan's Scope Dependency places this Plan's doc edits after chunkrev007's (payload shape owners after `ChunkMetadata` moves). `tools/compute_plan_dependency_order.py` reports this Plan `Ready` at position 12. Sequencing dependency, not a conflict.
- The page already names `read_chunk_json()` in section 3.4a (lines 101, 123-129) and carries the 13-key field contract table; the rewritten sentences point at what exists instead of the deleted type (Plan row: "two sentences name the real shape owners").

## Design decisions

- Point at mechanisms, not types (Plan recommendation): the chunk payload shape is owned by `pipeline_utils._build_chunk_payload()` and `read_chunk_json()` pinned by `tools/check_contract_drift.py` and the 3.4a table — naming the deleted TypedDict would be a stale claim (REQ-003, UNK-03 incidental finding about a gate for exactly this failure mode).

## Alternatives considered

N/A: promoting `ChunkJsonRaw` to the payload type and keeping the sentences is recorded in the Plan (UNK-01) and rejected.

## Implementation
### Target file
`docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md`

### Procedure
1. Rewrite the payload-shapes sentence at the end of the section 3.1 paragraph (line 33): the crawl payload shape stays defined by `CrawlJsonPayload` (with the chunk grouping keys owned by `ChunkMetadata`, as the chunkrev007 sentence states); drop `ChunkJsonRaw` from the list and state that the written chunk payload shape is enforced by the writer and reader pair and pinned by the field contract in 3.4a (REQ-003).
2. Rewrite the section 3.4 sentence (line 93): the exact output JSON shape is written by `pipeline_utils._build_chunk_payload()` and enforced by `read_chunk_json()` per the 3.4a field contract; keep the `source_file` sentence untouched (REQ-003).

### Method

Two in-place sentence rewrites; the rest of both paragraphs — including the generation, publish-order, skip and ownership sentences added by earlier plans — stays intact.

### Details

Read back after the seq 01 deletion lands: no sentence on the page may name `ChunkJsonRaw` (AC-3 pairs with AC-1's `rg` check). Wording must agree with the rag_02_08 summary rewrite (seq 03) — one rule, two texts.

## Compatibility considerations

The 3.4a table, its 13-key contract and the drift-gate sentences stay unchanged (Plan Out-of-Scope); the chunkrev001/004/007/008 sentences elsewhere on the page stay intact.

## Security considerations

N/A: documentation text only.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run python tools/check_docs_consistency.py --domain rag` and `uv run python tools/check_docs_content_policy.py --strict` — clean (`rules/tool-gates.md` docs row).
- `uv run rg` over `docs/21_rag` shows no remaining `ChunkJsonRaw` mention (AC-3); `uv run python tools/run_validation_gates.py` — green (Plan phase 2-3).

## Completion criteria

AC-3: neither sentence names `ChunkJsonRaw`; both name the writer/reader pair and the field contract (or the surviving TypedDict for the crawl payload); the docs gates pass.

## Out of Scope

The 3.4a table itself, the reader's validation, `CrawlJsonPayload`, `ChunkMetadata` attribution (chunkrev007), a docs-naming-unused-symbols gate (UNK-03), and the rag_02_08 page (seq 03).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261219-120147 | 20261219-120147 | Both sentences rewritten in place, the rest of both paragraphs kept byte-identical including the chunkrev007 ownership sentence, whose "that ChunkMetadata" reference still resolves because ChunkMetadata stays in the list. Line 33 names CrawlJsonPayload and ChunkMetadata and states the written chunk payload shape is enforced by the writer and reader pair and pinned by the 3.4a field contract; line 93 names pipeline_utils._build_chunk_payload() and read_chunk_json() per the 3.4a contract, the source_file sentence untouched. Read back after the seq 01 deletion, no sentence on the page names ChunkJsonRaw. |
| 2 | N/A: doc-only row, no tests added | N/A | — | — |  |
| 3 | Run the docs checkers named in the Validation plan (`rules/tool-gates.md`) | Completed | 20261219-120147 | 20261219-120147 | check_docs_quality, check_docs_consistency --domain rag, and check_docs_content_policy --strict clean. AC-3 green, rg over docs shows no ChunkJsonRaw mention anywhere in docs. |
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
- **Requirement ID**: `REQ-003` (Documentation Impact: sentences name the real shape owners)
- **Source issue**: issues/20261215-004512_chunkrev012_unused-chunk-vocabulary.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-190300_chunkrev012_unused-chunk-vocabulary.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-232339
- **Related target files**: `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md`
