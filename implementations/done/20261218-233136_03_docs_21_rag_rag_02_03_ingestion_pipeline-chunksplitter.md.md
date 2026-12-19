## Goal

Correct the sentinel name in the Japanese non-empty-content sentence of `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` from the pre-generation `{stem}-0000.json` to the generation-scoped sentinel, with the sentence's argument unchanged (REQ-004).

## Scope
**Release unit**: N/A: not part of a release unit

- Modify: `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` only (the sentence at line 59).

## Assumptions

- Adversarial verification (20261218) against HEAD `09c92f60d` confirmed the Plan claim on the current file: the Japanese oversized-sentence rule paragraph (line 59) names `{stem}-0000.json` as "the completeness sentinel published last" — the code publishes `{stem}-{generation_id}-0000.json` last (publish order documented on this same page in section 3.1 and at `chunk_splitter.py:581`), so the name is stale (Plan row: "the sentence names {stem}-0000.json").
- Cross-plan overlap: this page is targeted by six Frozen Plans counting this one; the chunkrev001, chunkrev004, chunkrev007, chunkrev008 and chunkrev012 procedures edit other sentences of the page earlier (section 3.1 paragraph, 3.1.1, 3.1.2, the ownership sentence, the skip sentence, and the section 3.4 and payload-shapes rewrites). The Plan's Scope Dependency places this edit after chunkrev012's (neighbouring sentences of the same page). `tools/compute_plan_dependency_order.py` reports this Plan `Ready` at position 14. Sequencing dependency, not a conflict.
- The name-shape wording must agree with the seq 01 docstring and the seq 02 stage table (one rule, three texts); `rg -n "{stem}-0000.json" docs` must show nothing after this edit and the seq 02 edit (REQ-006).

## Design decisions

- Rename only, keep the argument (Plan row: "the sentinel name in one sentence"): the non-empty-content and rerun-loop argument of the sentence is correct and stays untouched (REQ-004).

## Alternatives considered

N/A: the Plan fixed the single-name change; reworking the sentence's argument is out of scope.

## Implementation
### Target file
`docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md`

### Procedure
1. In the Japanese non-empty-content sentence (line 59), replace `{stem}-0000.json` with the generation-scoped sentinel name `{stem}-{generation_id}-0000.json`, keeping the parenthetical "the completeness sentinel published last" and the rest of the sentence byte-identical (REQ-004).

### Method

One name replacement inside one sentence; no rewording of the rule's argument.

### Details

The name must match the pattern the seq 01 docstring and the seq 02 stage table state (stem, generation id, zero-padded index); the sentinel semantics (published last, marks a complete set) already exist on this page and are not re-explained.

## Compatibility considerations

The sentences this page gained from chunkrev001/004/007/008/012 stay intact; no other line on the page changes.

## Security considerations

N/A: documentation text only.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run rg -n "{stem}-0000.json" docs` shows nothing (REQ-006).
- `uv run python tools/check_docs_consistency.py --domain rag` and `uv run python tools/check_docs_content_policy.py --strict` — clean (`rules/tool-gates.md` docs row).

## Completion criteria

AC-2: the sentence names the generation-scoped sentinel, its argument is unchanged, no old sentinel name remains in `docs/`, and the docs gates pass.

## Out of Scope

The Japanese rule itself (UNCHANGED), the other sentences of this page (earlier plans), the rag_01 table cell (seq 02), and the module docstring (seq 01).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261219-120152 | 20261219-120152 | Name replaced inside the sentence at line 59, verified on the current file, the rest of the sentence and paragraph byte-identical, the parenthetical kept, the rule argument unchanged. Name matches the shapes of the seq 01 docstring and the seq 02 stage table, and the publish order already documented on this page. |
| 2 | N/A: doc-only row, no tests added | N/A | — | — |  |
| 3 | Run the docs checkers named in the Validation plan (`rules/tool-gates.md`) | Completed | 20261219-120152 | 20261219-120152 | check_docs_quality, check_docs_consistency --domain rag, and check_docs_content_policy --strict clean. REQ-006 green, rg over docs shows no old sentinel name after this edit and the seq 02 edit. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261219-120152 | 20261219-120152 | This document is the documentation update |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Requirement ID**: `REQ-004` (Documentation Impact: generation-scoped sentinel name), supports `REQ-006` (rg evidence)
- **Source issue**: issues/20261215-004514_chunkrev014_stale-module-docstring.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-190433_chunkrev014_stale-module-docstring.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-233136
- **Related target files**: `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md`
