## Goal

Make the recovery drill build the canonical DDL and open isolated session copies with the configured mode (`REQ-004`).

## Scope
**Release unit**: mode-switch

`_canonical_ddl`, `_schema_drift_error`, `_verify_rag_session` and their call sites in this module.

## Assumptions

- Owner decision 2026-12-08 (recorded in the Plan): the vector schema mode is the typed setting `session_vector_enabled`, default `True` (current behavior), independent of the runtime `memory_embed_enabled`; a mode mismatch is the existing fail-closed fingerprint refusal resolved by operator Archive/Recreate, with no migration.
- Overlap judgment (compatible): the consistency-probe Plan (ragrem003) edits the verification block of this module for overall-state reporting; this change only adds the mode.
- `recovery_drill.py` is 15013 B, under the 32768 B gate.

## Design decisions

- `_canonical_ddl(domain, vector_enabled=True)` passes the flag to `build_session_schema_sql` for the session domain.
- `_schema_drift_error(domain, isolated, vector_enabled=True)` forwards it.
- `_verify_rag_session(domain, isolated, sqlite_vec_so, session_vector_enabled=True)`: for the session domain open with `sqlite_vec_so=""` when disabled and call `check_session_consistency(db, vector_enabled=session_vector_enabled)`.
- The drill loop passes `db_config.session_vector_enabled` at both call sites.

## Alternatives considered

Reading the mode inside each helper from a global was rejected: the drill is configured by the typed `DbConfig`.

## Implementation
### Target file
`scripts/db/recovery_drill.py`

### Procedure
- Add the keyword parameters with defaults and thread them as in Design decisions.
- Pass `db_config.session_vector_enabled` where `_verify_rag_session` and `_schema_drift_error` are called in the per-domain drill.

### Method
- The `rag` domain keeps passing the real `sqlite_vec_so`; the session domain passes an empty path only in the disabled mode.

### Details
- The `__main__` entry already builds `DbConfig` via `build_db_config`, so the mode reaches the drill without further change.

### Companion test files
- `tests/db/test_recovery_drill.py`
  - Procedure: Add a drill run on a vector-disabled session database (built with the disabled DDL, `session_vector_enabled=False`) that passes without sqlite-vec for the session domain, and a mismatch case where the session copy has the other mode and `schema_matches` is false.
  - Validation: `uv run pytest tests/db/test_recovery_drill.py` passes.

## Compatibility considerations

Defaults keep the enabled-mode drill identical.

## Security considerations

N/A: the drill works on isolated copies; the live database is never touched (unchanged).

## Rollback considerations

N/A: revert the commit.

## Validation plan

- Run `uv run ruff format`, `uv run ruff check`, `uv run mypy` and `uv run bandit` on the changed Python files, then `uv run python tools/run_validation_gates.py` after `git add -N` of new files.
- `uv run pytest tests/db/test_recovery_drill.py`.

## Completion criteria

- The drill passes for a healthy database of each mode and reports `schema_matches` false for a database of the other mode.

## Out of Scope

- RAG drill behavior.
- Artifact format changes.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261208-124705 | 20261208-124705 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261208-124705 | 20261208-124705 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261208-124705 | 20261208-124705 |  |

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
- **Requirement ID**: `REQ-004` (the drill follows the mode)
- **Source issue**: issues/20261207-160239_memc001_vector-optional-sqlite-invariants.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261208-105236_memc001_vector-optional-sqlite-invariants.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261208-112731
- **Related target files**: `scripts/db/recovery_drill.py`, `tests/db/test_recovery_drill.py`
