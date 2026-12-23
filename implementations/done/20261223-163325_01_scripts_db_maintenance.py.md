## Goal
- Modify: rename `_handle_maintenance_error` to `handle_maintenance_error` (new) and update the docstrings that name it and `db.rotation._resolve_archive_dir`.

## Scope
**Release unit**: rename
- One file: `scripts/db/maintenance.py`.

## Assumptions
- The public names are the old names without the leading underscore; none of them exists yet (`rg -nw` returns nothing).
- Correction to the Issue: `db_06` also names `_resolve_archive_dir`, so it is a target; the Issue's acceptance criterion requires it.
- Overlap judgment: the dbref001-003 Plans also target `maintenance.py`, `artifact_retention.py` and `test_db_maintenance.py`; sequencing dependency through the `Depends on` chain, the rename does not contradict them.
- Overlap judgment: the dbref011 Plan also targets `db_06`; compatible, it corrects the workflow recreate command and this Plan renames one function mention in section 7.

## Design decisions
- Path B. Consumers (`rg`, checked in Step 3) of `_handle_maintenance_error`, `_resolve_archive_dir`, `_archive_db_file`: every hit in `scripts/`, `deploy/`, `tests/` and `docs/` is a target row. `tools/` has none. Rename in place rather than a new module: each helper already sits with its owner.
- Architecture: no new import edge, so no cycle and no import-contract change.
- Compatibility: `deploy/init_db.sh` and `scripts/` ship together through the repository; the script falls back to a default archive dir when the heredoc fails, so a partial deploy would be silent. Deploy both from one commit.
- Operational: no schema, process or lock change. History: see `Affected areas`.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`scripts/db/maintenance.py`
### Procedure
- Rename in `scripts/db/maintenance.py` and `scripts/db/rotation.py` (REQ-001, REQ-003).
### Method
- Imported by `artifact_retention`.
### Details
- Imported by `artifact_retention`.
- `REQ-001`: The three helpers are renamed, with no alias and no behavior change; `artifact_retention`, `recovery_drill` and the `init_db.sh` heredoc import no private name from `maintenance`, `rotation` or `retention`.
- `REQ-003`: `db_06`, `db_07` and code docstrings name the new names.

## Compatibility considerations
N/A: no public interface change

## Security considerations
N/A: no new input or privilege

## Rollback considerations
N/A: revert the commit

## Validation plan
- `rg -nw '_handle_maintenance_error|_resolve_archive_dir|_archive_db_file|_retention_guard' scripts deploy tests docs`
- `uv run pytest tests/db -q`
- `bash -n deploy/init_db.sh`
- `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`
- `PYTHONPATH=scripts uv run lint-imports`
- `rules/toolchain.md` section 7
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- `AC-1` (`REQ-001`, `REQ-003`): `rg -nw '_handle_maintenance_error|_resolve_archive_dir|_archive_db_file|_retention_guard' scripts deploy tests docs` returns nothing.

## Out of Scope
- Private imports inside one split module family (`recovery` with `recovery_*`, `rag_consistency` with `rag_consistency_queries`), aliases for old names, and behavior changes.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-165036 | 20261223-165036 | Implemented; validation gates and tests passed |
| 2 | Add or update tests per Validation plan | Completed | 20261223-165036 | 20261223-165036 | Implemented; validation gates and tests passed |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-165036 | 20261223-165036 | Implemented; validation gates and tests passed |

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
- **Requirement ID**: `REQ-001`, `REQ-003`
- **Source issue**: issues/20261223-004403_dbref004_private-helper-cross-imports.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-022631_dbref004_private-helper-cross-imports.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-163325
- **Related target files**: `scripts/db/maintenance.py`
