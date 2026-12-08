## Goal

Create one test module that proves a vector-disabled session database works FTS-only without sqlite-vec and that Episodic tables exist only in `session.sqlite` (`REQ-005`, `REQ-006`).

## Scope
**Release unit**: N/A: not part of a release unit

New file `tests/db/test_session_vector_mode.py` (new). It runs on hosts without the extension.

## Assumptions

- Owner decision 2026-12-08 (recorded in the Plan): the vector schema mode is the typed setting `session_vector_enabled`, default `True` (current behavior), independent of the runtime `memory_embed_enabled`; a mode mismatch is the existing fail-closed fingerprint refusal resolved by operator Archive/Recreate, with no migration.
- Disabled-mode `DbConfig` uses `sqlite_vec_so` set to a path that does not exist, so any attempted extension load fails the test.
- This procedure runs after the production rows and after the creation-test procedure.

## Design decisions

- Fixture builds a disabled-mode `DbConfig` in `tmp_path` and calls `create_session_schema`.
- Cases: create/open/read; `save_event` with an embedding stores canonical and FTS rows; retention deletes eligible rows; consistency report is consistent; restore verification passes; both modes reject an incompatible schema (disabled DDL against an enabled config raises) ; INV-21 ownership: `episodic_events`, `episodic_relations`, `episodic_events_fts` appear in the session DDL and in no `rag` or `workflow` DDL.

## Alternatives considered

Extending existing files was rejected: the matrix is one cross-module concern.

## Implementation
### Target file
`tests/db/test_session_vector_mode.py` (new)

### Procedure
- Create the module with a module docstring citing ADR-008 INV-21 and the schema-mode decision.
- Add the fixture and the cases listed in Design decisions.
- Use `build_rag_schema_sql` and `build_workflow_schema_sql` for the ownership assertions.

### Method
- Call production functions (`create_session_schema`, `save_event`, `run_retention`, `check_session_consistency`) with a real `SQLiteHelper` so a stray vector statement raises.

### Details
- Mark enabled-mode counterparts with the repository's existing sqlite-vec skip convention.

## Compatibility considerations

Test-only.

## Security considerations

N/A: temporary databases.

## Rollback considerations

N/A: delete the new file.

## Validation plan

- Run `uv run ruff format`, `uv run ruff check`, `uv run mypy` and `uv run bandit` on the changed Python files, then `uv run python tools/run_validation_gates.py` after `git add -N` of new files.
- `uv run pytest tests/db/test_session_vector_mode.py` on a host without sqlite-vec.

## Completion criteria

- The module passes without the extension and fails if any vector SQL runs in the disabled mode.

## Out of Scope

- Production changes.
- RAG behavior.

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
- **Requirement ID**: `REQ-005`, `REQ-006` (mode matrix without sqlite-vec; INV-21 table ownership)
- **Source issue**: issues/20261207-160239_memc001_vector-optional-sqlite-invariants.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261208-105236_memc001_vector-optional-sqlite-invariants.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261208-112731
- **Related target files**: `tests/db/test_session_vector_mode.py`
