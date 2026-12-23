## Goal
- Modify: add a characterization test for `purge_corrupt_archives` with both rules active across the rag and session databases.

## Scope
**Release unit**: N/A: not part of a release unit
- One file: `tests/db/test_db_maintenance.py`.

## Assumptions
- `Path.unlink` is passed as the delete callable for corrupt archives; the artifact sweeps keep `_unlink_candidate` and `_rmtree_candidate`.
- The general age rule sorts by mtime before filtering; with `min_keep=0` it deletes the same set as the corrupt-archive loop.
- A disabled rule now evaluates the glob before the guard returns; globbing has no side effect.
- Overlap judgment: the dbref001 and dbref002 Plans also target `scripts/db/maintenance.py`; sequencing dependency (recorded as `Depends on`), the designs do not contradict.

## Design decisions
- Path B (new module). Consumers of the changed names (`rg`, checked in Step 3): `maintenance.py` and `artifact_retention.py` only, both target rows; no test imports them.
- Architecture: `db.retention` is stdlib-only, so `maintenance -> retention` and `artifact_retention -> maintenance, retention` add no cycle.
- Signatures: `retention_guard(value: int, key: str) -> bool`; `delete_by_age(candidates, max_age_days, key, min_keep, delete) -> int`; `delete_beyond_limit(candidates, max_files, key, delete) -> int`.
- Key names passed by the corrupt sweep stay `sqlite_corrupt_archive_max_age_days` and `sqlite_corrupt_archive_max_files`.
- Call order per database stays age then count, each with a fresh glob. The two log calls move next to the calls, on the `db.maintenance` logger as before, emitted only when the count is positive.
- Fallout: both modules shrink; no generated block, tool inventory or schema change. History: see `Affected areas`.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`tests/db/test_db_maintenance.py`
### Procedure
- Add the characterization test to `tests/db/test_db_maintenance.py` and run it on the unchanged code (REQ-001).
### Method
- No existing case combines both rules or asserts the log lines.
### Details
- No existing case combines both rules or asserts the log lines.
- `REQ-001`: Before the replacement, a characterization test pins the corrupt-archive sweep: age then count, per database, surviving files, counts and both log lines.

## Compatibility considerations
N/A: no public interface change

## Security considerations
N/A: no new input or privilege

## Rollback considerations
N/A: revert the commit

## Validation plan
- AC-2 `rg`
- `uv run pytest tests/db -q`
- `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`
- `PYTHONPATH=scripts uv run lint-imports`
- `rules/toolchain.md` section 7
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- `AC-1` (REQ-001): The new characterization test passes before and after the replacement.

## Out of Scope
- Retention limits, the artifact sweeps' file selection, session retention SQL, `episodic_retention.py`, and the other private cross-imports (dbref004).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-164917 | 20261223-164917 | Implemented; validation gates and tests passed |
| 2 | Add or update tests per Validation plan | Completed | 20261223-164917 | 20261223-164917 | Implemented; validation gates and tests passed |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-164917 | 20261223-164917 | Implemented; validation gates and tests passed |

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
- **Source issue**: issues/20261223-004402_dbref003_retention-delete-duplication.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-022556_dbref003_retention-delete-duplication.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-163206
- **Related target files**: `tests/db/test_db_maintenance.py`
