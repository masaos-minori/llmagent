## Goal
- Modify: delete the trailing `except sqlite3.Error` clause of `purge_corrupt_archives`.

## Scope
**Release unit**: N/A: not part of a release unit
- One file: `scripts/db/maintenance.py`.

## Assumptions
- `sqlite3` stays imported: `checkpoint_wal`, `vacuum_db` and `purge_old_sessions` use it.

## Design decisions
- Path A: one file, no interface change. `_stopped_or_error` keeps its other callers (`vacuum_db`, `purge_old_sessions`). Fallout check: the file shrinks; no module-size baseline row is involved.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`scripts/db/maintenance.py`
### Procedure
- Delete the `except sqlite3.Error` clause in `scripts/db/maintenance.py` (REQ-001).
- Run the Validation plan commands for `scripts/db/maintenance.py` (REQ-001).
- Hand off deployment to `skills/deploy/SKILL.md` for `scripts/db/maintenance.py` after commit and push; deploying is the user's decision.
### Method
- It is unreachable.
### Details
- It is unreachable.
- `REQ-001`: Remove the `except sqlite3.Error` clause from `purge_corrupt_archives`; `OSError` behavior in STRICT and BEST_EFFORT modes is unchanged.

## Compatibility considerations
N/A: no public interface change

## Security considerations
N/A: no new input or privilege

## Rollback considerations
N/A: revert the commit

## Validation plan
- `rg -n 'prune"' scripts/db/maintenance.py`
- `uv run pytest tests/db -q`
- `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`
- `PYTHONPATH=scripts uv run lint-imports`
- `rules/toolchain.md` section 7
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- `AC-1` (REQ-001): `rg -n 'prune"' scripts/db/maintenance.py` returns nothing, and `purge_corrupt_archives` has exactly one `except` clause, for `OSError`.
- `AC-2` (REQ-001): `uv run pytest tests/db` passes unchanged, including the STRICT and BEST_EFFORT cases of `purge_corrupt_archives`.

## Out of Scope
- Retention logic, the `OSError` handling, and the `sqlite3.Error` handlers of `vacuum_db` and `purge_old_sessions`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-164451 | 20261223-164451 | Implemented; validation gates and tests passed |
| 2 | Add or update tests per Validation plan | Completed | 20261223-164451 | 20261223-164451 | Implemented; validation gates and tests passed |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-164451 | 20261223-164451 | Implemented; validation gates and tests passed |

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
- **Source issue**: issues/20261223-004400_dbref001_purge-archives-dead-except.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-022432_dbref001_purge-archives-dead-except.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-163130
- **Related target files**: `scripts/db/maintenance.py`
