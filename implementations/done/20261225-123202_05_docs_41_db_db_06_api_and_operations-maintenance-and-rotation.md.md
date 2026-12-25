## Goal
Modify the `purge_old_sessions` and `RetentionConfig` paragraphs.

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: this file.
- Out of scope: see Out of Scope.

## Assumptions
- The source Plan is Frozen; its Assumptions apply.

## Design decisions
- Follow the Design section of the source Plan.

## Alternatives considered
N/A: decided in the source Plan.

## Implementation
### Target file
`docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md`
### Procedure
1. Modify the `purge_old_sessions` and `RetentionConfig` paragraphs.
### Method
They describe the count rule by `created_at` ties.
### Details
- `REQ-004`: the documentation MUST state the new definition of age and limit.

## Compatibility considerations
See the source Plan's Design; no database schema change.

## Security considerations
See the source Plan's Risks.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run python tools/run_validation_gates.py --base HEAD`.

## Completion criteria
- `REQ-004` / `AC-4` satisfied.

## Out of Scope
Everything listed as Out-of-Scope in the source Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-124403 | 20261225-124403 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261225-124403 | 20261225-124403 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-124403 | 20261225-124403 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261225-124403 | 20261225-124403 |  |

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
- **Source issue**: issues/20261224-211811_sess006_session-purge-activity-rule.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-093230_sess006_session-purge-activity-rule.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-123202
- **Related target files**: `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md`
