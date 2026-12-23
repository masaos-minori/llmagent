## Goal
- Modify: repoint `db.create_schema.build_*_schema_sql` patches to `db.schema_sql`, and add a `canonical_ddl` test.

## Scope
**Release unit**: selector-and-patches
- One file: `tests/db/test_create_schema.py`.

## Assumptions
- `canonical_ddl` calls the builders through module globals, so a patch of `db.schema_sql.build_*` still controls what `create_schema` executes.
- `tests/deploy` and `tools/check_db_separation.py` call builders directly and need no change.
- Overlap judgment: the dbref004 and dbref006 Plans also target `recovery_drill.py` and `init_db.sh`; sequencing dependency, they rename helpers and move the pass rule without touching DDL selection.

## Design decisions
- Path B (new public function, more than 3 files). Consumers of the three builders (`rg`, checked in Step 3): the seven `scripts/` and `deploy/` sites above are target rows; `agent/services/workflow_schema.py` and `deploy/setup_services.sh` are reference rows; `tools/check_db_separation.py` and direct builder calls in tests are not affected.
- Architecture: `schema_sql -> store_protocols -> shared`; no cycle.
- Persisted schema (`rules/persisted-schema-change.md`): no DDL text, version or migration changes, so fingerprints and existing databases are unaffected.
- Shared sequence: `_create(db_config, target, ddl, label)` opens with `write_mode=True`, runs `_refuse_existing_drift`, then `_execute_schema_ddl`; each public function keeps its own success log line.
- Deploy: `init_db.sh` imports from the rsynced `scripts/`; ship both from one commit.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`tests/db/test_create_schema.py`
### Procedure
- Update `tests/db/test_create_schema.py` and `tests/db/test_schema_validation_per_database.py` (REQ-004, REQ-001).
### Method
- The patched names leave `create_schema`.
### Details
- The patched names leave `create_schema`.
- `REQ-001`: `schema_sql.canonical_ddl(domain, *, vector_enabled=True)` returns the DDL of `rag`, `session` or `workflow` with `get_embedding_dims()` applied, and raises `ValueError` for any other domain.
- `REQ-004`: Tests patch the builders where they are now looked up.

## Compatibility considerations
N/A: no public interface change

## Security considerations
N/A: no new input or privilege

## Rollback considerations
N/A: revert the commit

## Validation plan
- `rg -ln 'build_(rag|session|workflow)_schema_sql' scripts deploy`
- `uv run pytest tests/db tests/deploy tests/shared/test_schema_fingerprint.py tests/mcp_servers/rag_pipeline -q`
- `uv run python tools/check_db_separation.py`
- `bash -n deploy/init_db.sh`
- `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`
- `PYTHONPATH=scripts uv run lint-imports`
- `rules/toolchain.md` section 7
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- `AC-3` (REQ-001): `uv run pytest tests/db tests/deploy tests/shared/test_schema_fingerprint.py tests/mcp_servers/rag_pipeline` passes, with no change to a fingerprint or DDL assertion.
- `AC-4` (REQ-004): `rg -n 'db\.create_schema\.(build_|\{builder)' tests` returns nothing.

## Out of Scope
- Any DDL text or schema change, and the workflow-only sites that take no parameter (`agent/services/workflow_schema.py`, `deploy/setup_services.sh`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-165357 | 20261223-165357 | Implemented; validation gates and tests passed |
| 2 | Add or update tests per Validation plan | Completed | 20261223-165357 | 20261223-165357 | Implemented; validation gates and tests passed |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-165357 | 20261223-165357 | Implemented; validation gates and tests passed |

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
- **Requirement ID**: `REQ-001`, `REQ-004`
- **Source issue**: issues/20261223-004406_dbref007_canonical-ddl-selection.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-022912_dbref007_canonical-ddl-selection.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-163832
- **Related target files**: `tests/db/test_create_schema.py`
