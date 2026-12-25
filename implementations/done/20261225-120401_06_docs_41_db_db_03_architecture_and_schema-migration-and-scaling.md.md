## Goal
db_03 gives the operator step and the backup note (REQ-004).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: this document.
- Out of scope: other documents.

## Assumptions
- The Plan is Frozen; the maintainer approved the ADR-020 DD-09 exception on 2026-12-25.

## Design decisions
- ADR-020 owns the rule; the pages refer to it.

## Alternatives considered
N/A: decided in the Plan's Assumptions (D-1 to D-4).

## Implementation
### Target file
`docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md`
### Procedure
1. Update sections 8, 8e and 9.
### Method
Text edit.
### Details
English only.

## Compatibility considerations
The session fingerprint moves; an existing file needs the one operator statement of D-1.

## Security considerations
N/A: no security surface.

## Rollback considerations
N/A: revert the commit; `DROP INDEX idx_messages_session` on an upgraded file.

## Validation plan
`uv run python tools/run_validation_gates.py --base HEAD`.

## Completion criteria
- AC-4.

## Out of Scope
Unrelated text.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-121745 | 20261225-121745 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261225-121745 | 20261225-121745 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-121745 | 20261225-121745 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261225-121745 | 20261225-121745 |  |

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
- **Requirement ID**: REQ-004
- **Source issue**: issues/20261224-211810_sess005_messages-session-index.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-092826_sess005_messages-session-index.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-120401
- **Related target files**: `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md`
