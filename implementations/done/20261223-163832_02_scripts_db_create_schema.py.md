## Goal
- Modify: build each domain's DDL with `canonical_ddl` through one shared create helper, and remove the workflow `commit()`.

## Scope
**Release unit**: selector-and-patches
- One file: `scripts/db/create_schema.py`.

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
`scripts/db/create_schema.py`
### Procedure
- Change `scripts/db/create_schema.py` (REQ-002, REQ-003).
### Method
- Three copies of one sequence.
### Details
- Three copies of one sequence.
- `REQ-002`: Every parameterized selection site uses it, and the DDL text is byte-identical.
- `REQ-003`: The public `create_*` functions keep their names and behavior through one shared sequence; the workflow-only `commit()` is removed.

### Companion test files
- `tests/db/test_schema_validation_per_database.py`
  - Procedure: Modify: repoint the two `db.create_schema.build_*` patches to `db.schema_sql`.
  - Validation: `uv run pytest tests/db/test_schema_validation_per_database.py` passes.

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
- `AC-1` (REQ-002): `rg -ln 'build_(rag|session|workflow)_schema_sql' scripts deploy` lists only `scripts/db/schema_sql.py`, `scripts/agent/services/workflow_schema.py` and `deploy/setup_services.sh`.
- `AC-2` (REQ-003): `rg -n 'db\.commit\(\)' scripts/db/create_schema.py` returns nothing.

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
- **Requirement ID**: `REQ-002`, `REQ-003`
- **Source issue**: issues/20261223-004406_dbref007_canonical-ddl-selection.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-022912_dbref007_canonical-ddl-selection.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-163832
- **Related target files**: `scripts/db/create_schema.py`, `tests/db/test_schema_validation_per_database.py`
