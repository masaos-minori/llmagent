## Goal
Modify `_backup_step`; add `_backup_refusal` (new).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- None beyond the Plan.

## Design decisions
- See the Plan Design section.

## Alternatives considered
N/A: small change.

## Implementation
### Target file
`scripts/agent/wal_checkpoint_manager.py`
### Procedure
Modify `_backup_step`; add `_backup_refusal` (new).
### Method
Direct edit.
### Details
REQ-001: `_backup_refusal(db_path, deadline, stop)` computes the resolved path and backup directory itself; `_backup_step` calls it inside the existing `try`, so exceptions are handled as before. All four refusals already have tests in the two related modules.

## Compatibility considerations
N/A: behavior is unchanged.

## Security considerations
N/A: no control is removed or weakened.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/test_wal_checkpoint_manager.py tests/agent/test_repl.py -q`

## Completion criteria
- REQ-001 holds and the validation passes.

## Out of Scope
- `_publish_backup`, `_checkpoint_step`, `_is_db_path_allowed`, the backup file name.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change | Completed | 20261225-222007 | 20261225-222007 | implemented and validated |
| 2 | Run the validation | Completed | 20261225-222007 | 20261225-222007 | implemented and validated |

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
- **Source issue**: issues/20261225-210328_walbak001_split-wal-backup-refusals.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-221256_walbak001_split-wal-backup-refusals.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-221341
- **Related target files**: `scripts/agent/wal_checkpoint_manager.py`
