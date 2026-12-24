## Goal
- Modify: add moved-files, missing-file, force, and re-ingest cases.

## Scope
**Release unit**: N/A: not part of a release unit
- One target file: `tests/rag/ingestion/test_chunk_splitter.py`.

## Assumptions
- existing splitter tests (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`tests/rag/ingestion/test_chunk_splitter.py`
### Procedure
- Modify: add moved-files, missing-file, force, and re-ingest cases.
### Method
- Direct edit of the file.
### Details
- `REQ-001`: A source whose active generation is complete across `chunk/` and `registered/` is skipped without a warning.
- `REQ-002`: A missing or changed file causes a re-chunk, and `--force` re-chunks every source.
- `REQ-003`: The re-ingest procedures pass `--force` to the splitter.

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
- The documented re-ingest procedure produces chunk files and ingestion replaces the URL.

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003`
- **Source issue**: issues/20261224-095525_ragchunk001_decide-source-resplit.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-104543_ragchunk001_decide-source-resplit.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-105130
- **Related target files**: `tests/rag/ingestion/test_chunk_splitter.py`
