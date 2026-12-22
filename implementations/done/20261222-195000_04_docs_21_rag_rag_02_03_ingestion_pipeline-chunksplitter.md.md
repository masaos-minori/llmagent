## Goal

- State the code path's dropped-items discard basis in the `rag_02_03` discard-accounting wording with one sentence (REQ-004, the wording gap the issue's Documentation Impact names).

## Scope
**Release unit**: N/A: not part of a release unit

- One sentence added to the discard-accounting wording area (the size-rule/logging paragraphs); no docs page other than this one is touched.

## Assumptions

- `UNK-01` (recommended option, needs owner confirmation): the sentence states the dropped-items basis; if the owner picks the net-of-separators restatement, the wording would change accordingly.
- Step 8b overlap judgment: this file is shared with the frozen plan `plans/20261222-185632_chunkrev001_ja-discard-unrecorded-drop.md`; judged compatible — that plan adds the Japanese first-buffer drop sentence, this document adds the code-path accounting basis; different sentences in the same paragraph family, no contradiction, no dependency order required.

## Design decisions

- N/A: docs-only single-sentence change.

## Alternatives considered

- N/A: docs-only change; the plan's Required Changes name this wording area as the only docs target.

## Implementation
### Target file
`docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md`
### Procedure
- Add one sentence to the discard-accounting wording area stating that on the code path the discarded characters are the dropped items themselves, not a length net of inserted separators.
### Method
- The sentence reflects the behavior implemented by plan 20261222-190235 row 2 (`_chunk_code` recording from the helper-surfaced dropped totals); reference to the behavior, no new claims about other paths.
### Details
- The existing measurement-basis sentence (`docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md:41` (`min_chunk`)) and the logging rule (`docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md:53` (`below_min_chunk`)) are the wording area; the area is currently silent on the code-path basis, which is the gap being closed. Existing wording is not restructured.

## Compatibility considerations

- N/A: prose change only; the docs gates read the result.

## Security considerations

- N/A: docs-only change.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

| Target file | Strategy | Tool / Command | Expected outcome |
|---|---|---|---|
| `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` | Gate run (docs checkers of `rules/tool-gates.md`: `check_docs_quality.py`, `check_docs_structure.py`, `check_docs_content_policy.py --strict`, `check_docs_consistency.py --domain rag`) | `uv run python tools/run_validation_gates.py` | AC-3, clean |
| Structure | Work item structure check | `uv run python tools/check_workitem_structure.py --file implementations/20261222-195000_04_docs_21_rag_rag_02_03_ingestion_pipeline-chunksplitter.md.md` | clean |

## Completion criteria

- The docs page states the code-path dropped-items basis (AC-3) and the docs gates report Pass.

## Out of Scope

- The Japanese first-buffer drop sentence owned by plan 20261222-185632; the code and test changes of rows 1–3; no test for docs prose.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the code-path basis sentence to the discard-accounting wording | Completed | — | 20261222-212300 | wording assumes the `UNK-01` recommended option Changed files: docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md dropped-items basis sentence added after the measurement-basis sentence in the size-rule paragraph; matches the landed _chunk_code callback recording (UNK-01 recommended option) |
| 2 | Run the docs checkers named in `rules/tool-gates.md` (documentation check) | Completed | 20261222-212300 | 20261222-212400 | docs gates Pass (quality, content policy --strict, consistency --domain rag, structure); no other docs page touched |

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
- **Requirement ID**: `REQ-004` (state the code-path discard basis in the discard-accounting wording)
- **Source issue**: issues/20261221-052001_chunkrev002_code-discard-chars-inexact.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261222-190235_chunkrev002_code-discard-chars-inexact.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-195000
- **Related target files**: `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md`
