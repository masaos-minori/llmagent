## Goal

Build the session DDL from the mode: the enabled DDL stays byte-identical to today's; the disabled DDL omits `episodic_events_vec` (`REQ-002`).

## Scope
**Release unit**: mode-switch

`build_session_schema_sql()` and the vec fragment of the session template only. The tests for this row live in the creation-test procedure (the test file is named by two rows).

## Assumptions

- Owner decision 2026-12-08 (recorded in the Plan): the vector schema mode is the typed setting `session_vector_enabled`, default `True` (current behavior), independent of the runtime `memory_embed_enabled`; a mode mismatch is the existing fail-closed fingerprint refusal resolved by operator Archive/Recreate, with no migration.
- The vec statement is the last statement of `_SESSION_SCHEMA_TEMPLATE`, so removing it into its own constant and re-appending it reproduces the original text exactly (checked in Step 3).
- Pinned SHA-256 of the current `build_session_schema_sql()` output, computed 2026-12-08: dims 4 `c5ad93810b5195cf790cfb5fbf4c87884a72f9f10f563ff84117cf3f44686a23`, dims 1024 `d5ad2a23d86ca32324d26bc8073b0c7c8e88391f76c3da3abe6c6fee80750990`.
- The `rag` DDL and `build_workflow_schema_sql()` are untouched.

## Design decisions

- `_SESSION_VECTOR_DDL` (new) holds the `CREATE VIRTUAL TABLE IF NOT EXISTS episodic_events_vec USING vec0(...)` statement with the `DIMS` placeholder.
- `build_session_schema_sql(dims, *, vector_enabled=True)` returns the template plus the fragment when enabled, then replaces `DIMS`; the keyword default keeps every existing caller unchanged.

## Alternatives considered

Two full templates (enabled and disabled) were rejected: they can drift. Stripping the vec statement with a regex at call time was rejected: fragile.

## Implementation
### Target file
`scripts/db/schema_sql.py`

### Procedure
- Cut the vec statement (comment line included) from `_SESSION_SCHEMA_TEMPLATE` into `_SESSION_VECTOR_DDL` (new), keeping its exact text and indentation.
- Change `build_session_schema_sql` to `build_session_schema_sql(dims: int, *, vector_enabled: bool = True) -> str` and append the fragment only when enabled.
- Update the module docstring line that lists `build_session_schema_sql(dims)` and the function docstring to state the mode parameter.

### Method
- Concatenate the template and the fragment before `.replace("DIMS", str(dims))` so the replacement covers both.
- No change to `build_rag_schema_sql` or the workflow builder.

### Details
- The consumers found by `tools/scan_change_consumers.py` are `scripts/db/create_schema.py`, `scripts/db/recovery_drill.py`, `scripts/db/session_consistency.py` and `deploy/init_db.sh`; each is its own row and passes the mode explicitly.
- Hash check before editing: `uv run python` computing `hashlib.sha256(build_session_schema_sql(4).encode()).hexdigest()` must equal the pinned value; repeat after editing.

## Compatibility considerations

The default call returns the same bytes as before, so existing session databases keep passing the fingerprint. A database of the other mode is refused by `assert_matches` (extra or missing table).

## Security considerations

N/A: DDL text only; no new input reaches SQL.

## Rollback considerations

N/A: revert the commit; the default output is unchanged so no database is affected.

## Validation plan

- Run `uv run ruff format`, `uv run ruff check`, `uv run mypy` and `uv run bandit` on the changed Python files, then `uv run python tools/run_validation_gates.py` after `git add -N` of new files.
- `uv run pytest tests/db/test_create_schema.py tests/db/test_session_consistency.py` after the dependent rows land; the pin tests are added by the creation-test procedure.

## Completion criteria

- With `vector_enabled=True` the output hashes equal the pinned values for dims 4 and 1024.
- With `vector_enabled=False` the output contains no `episodic_events_vec` and still creates the FTS, event and relation tables.

## Out of Scope

- Callers of the builder (their own rows).
- Pin and mode tests (creation-test procedure).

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
- **Requirement ID**: `REQ-002` (mode-specific session DDL and fingerprint)
- **Source issue**: issues/20261207-160239_memc001_vector-optional-sqlite-invariants.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261208-105236_memc001_vector-optional-sqlite-invariants.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261208-112731
- **Related target files**: `scripts/db/schema_sql.py`
