## Goal

- State the Japanese drop case in the `rag_02_03` size-rule paragraph: retention holds only when at least one chunk already exists; a first-buffer drop is recorded as a discard (REQ-004).

## Scope
**Release unit**: N/A: not part of a release unit

- One sentence added to the size-rule paragraph of the docs page; no docs page other than this one is touched.

## Assumptions

- Step 8b overlap judgment: this file is shared with the frozen plan `plans/20261222-190235_chunkrev002_code-discard-chars-inexact.md`; judged compatible — that plan names the code-path accounting basis in the same paragraph family, this document adds the Japanese first-buffer drop sentence; the two additions do not contradict each other and no dependency order is required.
- The paragraph currently asserts unconditional retention (`docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md:41` (`min_chunk)`), confirmed in Step 2; only the missing drop case is added, existing wording is not restructured.

## Design decisions

- N/A: docs-only single-sentence change.

## Alternatives considered

- N/A: docs-only change; the plan's Required Changes name this paragraph as the only docs target.

## Implementation
### Target file
`docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md`

### Procedure
- Add one sentence to the size-rule paragraph stating the Japanese first-buffer drop: short content is retained by the Japanese merge only when at least one chunk exists; when no chunk exists yet, the final-buffer item is recorded as a discard.

### Method
- The sentence follows the code behavior implemented by plan 20261222-185632 row 1 (`finalize_buffer` empty-`result` branch); reference to the code, no new claims about other paths.

### Details
- N/A: the plan's Requirement text (REQ-004) already states the wording intent; nothing else cannot be inferred.

## Compatibility considerations

- N/A: prose change only; the docs quality and consistency gates read the result.

## Security considerations

- N/A: docs-only change.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

| Target file | Strategy | Tool / Command | Expected outcome |
|---|---|---|---|
| `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` | Gate run (docs checkers of `rules/tool-gates.md`: `check_docs_quality.py`, `check_docs_structure.py`, `check_docs_content_policy.py --strict`, `check_docs_consistency.py --domain rag`) | `uv run python tools/run_validation_gates.py` | AC-3, clean |
| Structure | Work item structure check | `uv run python tools/check_workitem_structure.py --file implementations/20261222-194333_03_docs_21_rag_rag_02_03_ingestion_pipeline-chunksplitter.md.md` | clean |

## Completion criteria

- The size-rule paragraph states the drop-when-no-chunk-exists case (AC-3) and the docs gates report Pass.

## Out of Scope

- The character-total accounting basis owned by plan 20261222-190235; no other docs page; no test for docs prose.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the Japanese drop sentence to the size-rule paragraph | Completed | — | 20261222-212130 | Changed files: docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md sentence added to the size-rule paragraph after the Japanese retention clause, matching the landed finalize_buffer empty-result branch |
| 2 | Run the docs checkers named in `rules/tool-gates.md` (documentation check) | Completed | 20261222-212130 | 20261222-212230 | docs gates Pass (quality, content policy --strict, consistency --domain rag, structure, japanese); no other docs page touched |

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
- **Requirement ID**: `REQ-004` (state the Japanese drop case in the size-rule paragraph)
- **Source issue**: issues/20261221-052000_chunkrev001_ja-discard-unrecorded-drop.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261222-185632_chunkrev001_ja-discard-unrecorded-drop.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-194333
- **Related target files**: `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md`
