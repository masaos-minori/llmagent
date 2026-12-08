## Goal

Prove the mode-specific session DDL: byte-identical enabled DDL, vector-free disabled DDL, creation without sqlite-vec, and fail-closed refusal of a database of the other mode (`REQ-002`, `REQ-005`).

## Scope
**Release unit**: N/A: not part of a release unit

New cases in `tests/db/test_create_schema.py` for `build_session_schema_sql` (schema row) and `create_session_schema` (creation row). No production code.

## Assumptions

- Owner decision 2026-12-08 (recorded in the Plan): the vector schema mode is the typed setting `session_vector_enabled`, default `True` (current behavior), independent of the runtime `memory_embed_enabled`; a mode mismatch is the existing fail-closed fingerprint refusal resolved by operator Archive/Recreate, with no migration.
- Pinned SHA-256 of the current builder output, computed 2026-12-08 before the change: dims 4 `c5ad93810b5195cf790cfb5fbf4c87884a72f9f10f563ff84117cf3f44686a23`, dims 1024 `d5ad2a23d86ca32324d26bc8073b0c7c8e88391f76c3da3abe6c6fee80750990`.
- The file already skips vec0 cases when `_has_vec_extension()` is false; enabled-mode creation cases follow that convention, disabled-mode cases run everywhere.
- This procedure runs after the schema and creation procedures.

## Design decisions

- Group the new cases in `TestSessionVectorMode` (new) so they can be selected with `-k`.
- Use `_make_db_config` (existing helper) with `dataclasses.replace(cfg, session_vector_enabled=False)` for the disabled mode.

## Alternatives considered

Putting the cases in the new mode-matrix file was rejected: this file already owns the builder and creation tests that the ADR cites.

## Implementation
### Target file
`tests/db/test_create_schema.py`

### Procedure
- Add a hash-pin test: `hashlib.sha256(build_session_schema_sql(d).encode()).hexdigest()` equals the pinned value for dims 4 and 1024 (default and `vector_enabled=True`).
- Add a test that `build_session_schema_sql(1024, vector_enabled=False)` has no `episodic_events_vec` and still defines `episodic_events`, `episodic_events_fts` and `episodic_relations`.
- Add a test that `create_session_schema` with `session_vector_enabled=False` on a host without sqlite-vec creates the tables and no vector table.
- Add cross-mode refusal tests: a database created in one mode is refused (`RuntimeError`, archive-and-recreate guidance) when `create_session_schema` runs in the other mode; the direction that needs sqlite-vec is skipped when the extension is absent.

### Method
- Compare table names with the existing `_table_names` helper.
- Assert the refusal text with `pytest.raises(RuntimeError, match=...)` using the guidance phrase from `shared.schema_fingerprint`.

### Details
- Do not weaken existing cases; the existing `session_tmp_db` fixture keeps its enabled-mode semantics.

## Compatibility considerations

Test-only.

## Security considerations

N/A: temporary databases under `tmp_path`.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- Run `uv run ruff format`, `uv run ruff check`, `uv run mypy` and `uv run bandit` on the changed Python files, then `uv run python tools/run_validation_gates.py` after `git add -N` of new files.
- `uv run pytest tests/db/test_create_schema.py -k VectorMode`, then the whole file.

## Completion criteria

- The new cases pass; the hash pins fail if the enabled DDL text changes.

## Out of Scope

- Production changes.
- Mode matrix (separate procedure).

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
- **Requirement ID**: `REQ-002`, `REQ-005` (mode DDL, fingerprint and cross-mode refusal tests)
- **Source issue**: issues/20261207-160239_memc001_vector-optional-sqlite-invariants.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261208-105236_memc001_vector-optional-sqlite-invariants.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261208-112731
- **Related target files**: `tests/db/test_create_schema.py`
