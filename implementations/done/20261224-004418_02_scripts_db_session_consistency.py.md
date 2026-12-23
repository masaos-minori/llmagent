## Goal
- Modify: delete the legacy initializers, constructor arguments, the predicate clause, and the docstring mentions.

## Scope
**Release unit**: change
- One target file: `scripts/db/session_consistency.py`.

## Assumptions
- `check_session_consistency`, `is_consistent` (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`scripts/db/session_consistency.py`
### Procedure
- Modify: delete the legacy initializers, constructor arguments, the predicate clause, and the docstring mentions.
### Method
- Direct edit of the file.
### Details
- `REQ-001`: `memories`, `orphaned_memory_link_count`, and `affected_orphaned_memory_link_pairs` are removed.

## Compatibility considerations
N/A: see the Plan's Risks section.

## Security considerations
N/A: see the Plan's Risks section.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- Targeted tests of the changed module, then the repository validation gates.

## Completion criteria
- `rg 'orphaned_memory_link|orphan_mem_links' scripts tests` returns nothing and the DB tests pass.

## Out of Scope
- Every other file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261224-024307 | 20261224-024307 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261224-024307 | 20261224-024307 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261224-024307 | 20261224-024307 |  |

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
- **Source issue**: issues/done/20261224-000124_db002_remove-legacy-report-fields.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-003107_db002_remove-legacy-report-fields.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-004418
- **Related target files**: `scripts/db/session_consistency.py`
