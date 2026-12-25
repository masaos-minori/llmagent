## Goal
Give the three artifact sweeps one age-then-count routine.

## Scope
**Release unit**: N/A: not part of a release unit
- Modify: add the shared routine and remove the two wrappers.

## Assumptions
N/A: none

## Design decisions
- Add `_sweep_age_then_count(candidates, *, max_age_days, age_key, max_files, files_key, min_keep, delete, noun, label)`; the three `_sweep_*` keep their names and candidate factories and pass `Path.unlink` or `shutil.rmtree`.

## Alternatives considered
N/A: refactor without contract impact.

## Implementation
### Target file
`scripts/db/artifact_retention.py`
### Procedure
Modify: add the shared routine and remove the two wrappers.
### Method
Edit in place; no behavior change.
### Details
Add `_sweep_age_then_count(candidates, *, max_age_days, age_key, max_files, files_key, min_keep, delete, noun, label)`; the three `_sweep_*` keep their names and candidate factories and pass `Path.unlink` or `shutil.rmtree`.

### Companion test files
- `tests/db/test_db_maintenance.py`
  - Procedure: Modify: repoint the two patch strings and add a log-text test.
  - Validation: `uv run pytest tests/db/test_db_maintenance.py -q`

## Compatibility considerations
N/A: behavior is unchanged.

## Security considerations
The log-text test is run against the old code first.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/db -q`; ruff, mypy, `uv run lint-imports`, `uv run python tools/run_validation_gates.py --base HEAD`.

## Completion criteria
One call site each. Sweep tests pass, including a log-text test written first.

## Out of Scope
`purge_corrupt_archives`, `_sweep_stale_work_files`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation | Completed | 20261225-193008 | 20261225-193008 | Implemented and verified |
| 2 | Add or update tests per Validation plan | Completed | 20261225-193008 | 20261225-193008 | Implemented and verified |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-193008 | 20261225-193008 | Implemented and verified |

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
- **Requirement ID**: REQ-001, REQ-002
- **Source issue**: issues/20261225-165433_dbsweep001_share-the-age-then.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-192909_dbsweep001_share-the-age-then.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-192916
- **Related target files**: `scripts/db/artifact_retention.py`, `tests/db/test_db_maintenance.py`
