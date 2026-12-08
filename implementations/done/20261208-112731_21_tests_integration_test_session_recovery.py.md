## Goal

Prove end to end that a vector-disabled session database is recovered only from a verified SQLite backup, and that an invalid backup is rejected (`REQ-006`, ADR-008 INV-21).

## Scope
**Release unit**: N/A: not part of a release unit

New integration cases in this file using `recover_corruption(db_config=..., backup_path=..., target="session")`.

## Assumptions

- Owner decision 2026-12-08 (recorded in the Plan): the vector schema mode is the typed setting `session_vector_enabled`, default `True` (current behavior), independent of the runtime `memory_embed_enabled`; a mode mismatch is the existing fail-closed fingerprint refusal resolved by operator Archive/Recreate, with no migration.
- The existing E-tests use a placeholder backup and assert `bad_backup`; the new cases use a real backup built with the disabled DDL and a `DbConfig` with `session_vector_enabled=False` and `sqlite_vec_so` unusable, so the cases run without the extension.
- The exact `action` value of a successful restore is read from `scripts/db/recovery.py` at implementation time (`Needs confirmation`, non-blocking).

## Design decisions

- Case 1: corrupt live database + valid disabled-mode backup -> restored and logically verified, with sqlite-vec not loaded.
- Case 2: the same with an invalid backup file -> rejected, live database untouched (INV-21 verified-backup rule).

## Alternatives considered

Mocking the verification was rejected: the point is the real fail-closed path.

## Implementation
### Target file
`tests/integration/test_session_recovery.py`

### Procedure
- Add `_disabled_mode_config(tmp_path, session_db_path)` returning a `DbConfig` with `session_vector_enabled=False` (reuse the shape of `_db_config`).
- Build the backup with `apply_session_schema(conn, build_session_schema_sql(4, vector_enabled=False))` and the corrupt live file as `corrupt_wal_db` does.
- Add the two cases and assert the recovery result and that the live file is unchanged for the invalid backup.

### Method
- Use the existing `tests.integration.conftest` helpers; do not edit the conftest.

### Details
- `apply_session_schema` skips the vector statement when the extension is missing; with an explicit disabled DDL no skipping is needed.

## Compatibility considerations

Test-only.

## Security considerations

N/A: temporary files.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- Run `uv run ruff format`, `uv run ruff check`, `uv run mypy` and `uv run bandit` on the changed Python files, then `uv run python tools/run_validation_gates.py` after `git add -N` of new files.
- `uv run pytest tests/integration/test_session_recovery.py`.

## Completion criteria

- Both cases pass without sqlite-vec.

## Out of Scope

- Production recovery code (other rows).
- conftest changes.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261208-124705 | 20261208-124705 |  |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261208-124705 | 20261208-124705 |  |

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
- **Requirement ID**: `REQ-006` (INV-21 recovery half)
- **Source issue**: issues/20261207-160239_memc001_vector-optional-sqlite-invariants.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261208-105236_memc001_vector-optional-sqlite-invariants.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261208-112731
- **Related target files**: `tests/integration/test_session_recovery.py`
