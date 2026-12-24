## Goal
- Modify: let `validate_generation` take an optional directory for moved files.

## Scope
**Release unit**: N/A: not part of a release unit
- One target file: `scripts/rag/ingestion/pipeline_utils.py`.

## Assumptions
- `def validate_generation` (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`scripts/rag/ingestion/pipeline_utils.py`
### Procedure
- Modify: let `validate_generation` take an optional directory for moved files.
### Method
- Direct edit of the file.
### Details
- `REQ-001`: A source whose active generation is complete across `chunk/` and `registered/` is skipped without a warning.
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
- After ingestion, a second splitter run writes nothing and logs no `not valid` warning.
- Deleting one registered file makes the next run re-chunk that source; `--force` re-chunks all, including ingested sources whose files are in `registered/`.

## Out of Scope
- Every other file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261224-110153 | 20261224-110153 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261224-110153 | 20261224-110153 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261224-110153 | 20261224-110153 |  |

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
- **Requirement ID**: `REQ-001`, `REQ-002`
- **Source issue**: issues/20261224-095525_ragchunk001_decide-source-resplit.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-104543_ragchunk001_decide-source-resplit.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-105130
- **Related target files**: `scripts/rag/ingestion/pipeline_utils.py`
