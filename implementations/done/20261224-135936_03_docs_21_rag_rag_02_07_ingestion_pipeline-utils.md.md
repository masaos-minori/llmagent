## Goal
Remove `previously` from the `accumulate_items` paragraph (`REQ-001`).

## Scope
**Release unit**: N/A: not part of a release unit
- The `accumulate_items` paragraph (line 58).

## Assumptions
- Read the target passage and its owner document before editing.

- The Plan was frozen and its evidence re-verified at HEAD b85a53c50.

## Design decisions
- Minimal edit confined to the passages named in Procedure.

## Alternatives considered
- Leaving the history sentences: rejected (the documentation policy removes earlier-implementation descriptions).

## Implementation
### Target file
`docs/21_rag/rag_02_07_ingestion_pipeline-utils.md`

### Procedure
- Replace `The three chunkers previously encoded the same min/max/overlap intent with divergent oversized-item, short-tail, and end-of-stream rules; the collaborator keeps one loop and takes each path's divergent decisions as explicit strategy callbacks` by: `The three chunkers share one min/max/overlap loop and supply each path's divergent decisions as explicit strategy callbacks`; keep the parenthesized list and the rest of the paragraph unchanged.

### Method
- Use Edit anchored on `previously encoded`; the sentence continues with `(fits test, ...)`, so keep that tail.

### Details
- Do not change the second paragraph.

## Compatibility considerations
- Documentation only; no identifier, anchor, or numbered heading changes.

## Security considerations
N/A: documentation only; no approval text is written.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_structure.py "docs/21_rag/*.md"`
- `uv run python tools/check_docs_consistency.py --domain rag`
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- No `previously` wording remains in the paragraph.

## Out of Scope
- Other paragraphs.

- Any file not named as a target of the Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | done |
| 2 | Run the validation checks named in the Validation plan | Completed | — | — | done |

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
- **Requirement ID**: `REQ-001`
- **Source issue**: issues/20261224-133552_ragdoc002_rag-docs-history-narrative.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-134746_ragdoc002_rag-docs-history-narrative.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-135936
- **Related target files**: `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md`
