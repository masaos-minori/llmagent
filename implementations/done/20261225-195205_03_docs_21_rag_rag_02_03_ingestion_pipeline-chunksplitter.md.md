## Goal
Remove the test-only `ChunkSplitter.process_all()` entry point.

## Scope
**Release unit**: N/A: not part of a release unit
- Modify: drop `process_all` from the error handling sentence.

## Assumptions
N/A: none

## Design decisions
- Keep `run_all()` as the one batch entry point and move the tests to it.

## Alternatives considered
N/A: refactor without contract impact.

## Implementation
### Target file
`docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md`
### Procedure
Modify: drop `process_all` from the error handling sentence.
### Method
Edit in place; no behavior change.
### Details
Names a removed method.

## Compatibility considerations
N/A: behavior is unchanged.

## Security considerations
Each moved test still asserts the written files.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run python tools/run_validation_gates.py`; ruff, mypy, `uv run lint-imports`, `uv run python tools/run_validation_gates.py --base HEAD`.

## Completion criteria
`rg -n -w process_all scripts tests docs` returns nothing. `tests/rag/ingestion` passes.

## Out of Scope
Chunking rules and artifact format.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation | Completed | 20261225-195236 | 20261225-195236 | Implemented and verified |
| 2 | Add or update tests per Validation plan | Completed | 20261225-195236 | 20261225-195236 | Implemented and verified |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-195236 | 20261225-195236 | Implemented and verified |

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
- **Requirement ID**: REQ-001
- **Source issue**: issues/20261225-170229_chunkrun001_remove-test-only-process.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-195158_chunkrun001_remove-test-only-process.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-195205
- **Related target files**: `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md`
