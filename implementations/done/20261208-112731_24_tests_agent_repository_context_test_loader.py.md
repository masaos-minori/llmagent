## Goal

Prove that loading a Repository Context snapshot creates no database rows and no files (ADR-008 INV-20); the secret-rejection half already exists (`REQ-006`).

## Scope
**Release unit**: N/A: not part of a release unit

New cases in `tests/agent/repository_context/test_loader.py`.

## Assumptions

- Owner decision 2026-12-08 (recorded in the Plan): the vector schema mode is the typed setting `session_vector_enabled`, default `True` (current behavior), independent of the runtime `memory_embed_enabled`; a mode mismatch is the existing fail-closed fingerprint refusal resolved by operator Archive/Recreate, with no migration.
- The secret-rejection case `test_secret_hit_rejects_the_whole_candidate` already covers the second half of INV-20; it is cited, not duplicated.
- `build_candidate(config, root)` and `swap` are the public entries (`scripts/agent/repository_context/loader.py`).

## Design decisions

- Snapshot the file listing of the temporary root and of the process working directory before and after `build_candidate` + `swap`; assert the temporary root gains no new file and no `*.sqlite` or `*.db` appears.
- Patch `sqlite3.connect` to fail the test if called during a load.

## Alternatives considered

Scanning the whole filesystem was rejected: a bounded before/after listing is deterministic.

## Implementation
### Target file
`tests/agent/repository_context/test_loader.py`

### Procedure
- Add `TestInv20NoPersistence` (new) with the two cases.
- Reuse `_write`, `_config` and `_entry` helpers.

### Method
- `unittest.mock.patch("sqlite3.connect", side_effect=AssertionError)` around the load.

### Details
- Do not edit the loader module.

## Compatibility considerations

Test-only.

## Security considerations

N/A: temporary directories.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- Run `uv run ruff format`, `uv run ruff check`, `uv run mypy` and `uv run bandit` on the changed Python files, then `uv run python tools/run_validation_gates.py` after `git add -N` of new files.
- `uv run pytest tests/agent/repository_context/test_loader.py`.

## Completion criteria

- The new cases pass; the ADR can cite them for INV-20 together with the secret-rejection case.

## Out of Scope

- Loader changes.
- Selector tests.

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
- **Requirement ID**: `REQ-006` (INV-20 first half: Repository Context creates no DB rows or files)
- **Source issue**: issues/20261207-160239_memc001_vector-optional-sqlite-invariants.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261208-105236_memc001_vector-optional-sqlite-invariants.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261208-112731
- **Related target files**: `tests/agent/repository_context/test_loader.py`
