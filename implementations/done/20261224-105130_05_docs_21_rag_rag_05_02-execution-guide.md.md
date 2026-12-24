## Goal
- Modify: state the skip rule and `--force`.

## Scope
**Release unit**: N/A: not part of a release unit
- One target file: `docs/21_rag/rag_05_02-execution-guide.md`.

## Assumptions
- `rg 'chunk_splitter' docs/21_rag` (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`docs/21_rag/rag_05_02-execution-guide.md`
### Procedure
- Modify: state the skip rule and `--force`.
### Method
- Direct edit of the file.
### Details
- `REQ-002`: A missing or changed file causes a re-chunk, and `--force` re-chunks every source.

## Compatibility considerations
N/A: see the Plan's Risks section.

## Security considerations
N/A: see the Plan's Risks section.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- Targeted tests of the changed module, then the repository validation gates.

## Completion criteria
- Deleting one registered file makes the next run re-chunk that source; `--force` re-chunks all, including ingested sources whose files are in `registered/`.

## Out of Scope
- Every other file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261224-110153 | 20261224-110153 |  |
| 2 | Run the documentation checkers (`uv run python tools/run_validation_gates.py`) | Completed | 20261224-110153 | 20261224-110153 |  |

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
- **Requirement ID**: `REQ-002`
- **Source issue**: issues/20261224-095525_ragchunk001_decide-source-resplit.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-104543_ragchunk001_decide-source-resplit.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-105130
- **Related target files**: `docs/21_rag/rag_05_02-execution-guide.md`
