## Goal
- Update the three `PipelineRunResult` mock constructions in `tests/rag/test_rag_quality_regression.py` for the new required field (REQ-004: mocks state the block explicitly).

## Scope
**Release unit**: augment-block-producer

## Assumptions
- The three constructions are at `:270`, `:311`, `:352` (verified at HEAD 146f02001), each passing `reranked=[]` with keyword arguments; the `pipeline.py:245-246` guard short-circuits before the block is read, so only the argument lists change.

## Design decisions
- N/A (lightweight row): pass `augment_result=""` like the other mock updates; no design decision of its own.

## Alternatives considered
- N/A: the Plan fixes the change (REQ-004).

## Implementation
### Target file
`tests/rag/test_rag_quality_regression.py`

### Procedure
1. Add `augment_result=""` after `reranked=[]` in the three `PipelineRunResult(...)` constructions at `:270`, `:311`, `:352` (REQ-004); change nothing else.

### Method
- Mechanical keyword-argument addition; keep every existing assertion and the `fixed_hits` fixtures unchanged.

### Details
- `search_results=[fixed_hits]` with `reranked=[]` stays: these tests assert quality behavior downstream of the mocked run, not the block.

## Compatibility considerations
- The file only type-checks once seq 01 adds the field (release unit `augment-block-producer`).

## Security considerations
- N/A: test-only change.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/test_rag_quality_regression.py -q`: green after seq 01-03 land.
- `rg -n "PipelineRunResult(" tests/rag`: all eight constructions pass `augment_result=` (Plan AC-4).

## Completion criteria
- All three constructions carry `augment_result=""` and the file's existing assertions pass unchanged.

## Out of Scope
- Source-side changes (seq 01-03), the other test files (seq 04-05), docs pages (seq 07-10).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `augment_result=""` to the three constructions | Pending | — | — | REQ-004 |
| 2 | Run the validation sequence (`rules/toolchain.md`) after seq 01-03 land (release unit) | Pending | — | — | Plan AC-4 |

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
- **Requirement ID**: REQ-004 (mock constructions state the block)
- **Source issue**: issues/20261214-204001_piprev001_augment-stage-output-unread.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-070915_piprev001_augment-stage-output-unread.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-212855
- **Related target files**: `tests/rag/test_rag_quality_regression.py`
