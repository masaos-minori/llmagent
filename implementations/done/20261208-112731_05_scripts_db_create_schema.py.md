## Goal

Create and drift-check `session.sqlite` with the DDL of the configured mode (`REQ-002`).

## Scope
**Release unit**: mode-switch

`create_session_schema()` only.

## Assumptions

- Owner decision 2026-12-08 (recorded in the Plan): the vector schema mode is the typed setting `session_vector_enabled`, default `True` (current behavior), independent of the runtime `memory_embed_enabled`; a mode mismatch is the existing fail-closed fingerprint refusal resolved by operator Archive/Recreate, with no migration.
- `SQLiteHelper("session", ...)` already skips sqlite-vec in the disabled mode (helper procedure), so the write-mode open succeeds without the extension.
- The `main` entry builds `DbConfig` through `build_db_config`, so it receives the mode from `config/agent.toml`.

## Design decisions

- `ddl = build_session_schema_sql(dims, vector_enabled=db_config.session_vector_enabled)`; `_refuse_existing_drift` and `_execute_schema_ddl` stay as they are and so refuse a database of the other mode.
- The success log line names the mode.

## Alternatives considered

Passing the mode through a new parameter was rejected: `db_config` is already the parameter.

## Implementation
### Target file
`scripts/db/create_schema.py`

### Procedure
- Change the DDL construction in `create_session_schema` as in Design decisions.
- Update the docstring to say the DDL depends on `session_vector_enabled`.

### Method
- No change to `create_rag_schema`, `create_workflow_schema` or `create_schema`.

### Details
- `LOAD_VEC_SANCTIONED` in `tools/check_db_separation.py` lists this module for explicit `load_vec=True`; the file has none today and gains none.

## Compatibility considerations

Default mode output is byte-identical, so existing databases pass `_refuse_existing_drift`. An existing database of the other mode is refused with the archive-and-recreate guidance.

## Security considerations

N/A: no input handling changes.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- Run `uv run ruff format`, `uv run ruff check`, `uv run mypy` and `uv run bandit` on the changed Python files, then `uv run python tools/run_validation_gates.py` after `git add -N` of new files.
- `uv run pytest tests/db/test_create_schema.py` (cases added by the creation-test procedure).

## Completion criteria

- `create_session_schema` builds the DDL for the configured mode and refuses a mismatched existing database.

## Out of Scope

- Tests (creation-test procedure).
- Rag and workflow creation.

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
- **Requirement ID**: `REQ-002` (schema creation uses the mode DDL)
- **Source issue**: issues/20261207-160239_memc001_vector-optional-sqlite-invariants.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261208-105236_memc001_vector-optional-sqlite-invariants.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261208-112731
- **Related target files**: `scripts/db/create_schema.py`
