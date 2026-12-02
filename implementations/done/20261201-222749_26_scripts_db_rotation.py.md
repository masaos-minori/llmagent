# Archive the Session Database and Its Sidecars as One Unit

## Goal

Make archive-and-recreate archive the Session database and its `-wal` and `-shm` sidecars as one unit, and keep the
internal FTS and Vector rebuild behavior that preserves the old index until the replacement completes (`REQ-002`).

## Scope
**Release unit**: Canonical schema with its inventories

- Only `scripts/db/rotation.py` changes: the archive-unit behavior for the session domain.
- The drift refusal that triggers archive-and-recreate is the `scripts/db/create_schema.py` row; the rebuild call is
  the `scripts/agent/memory/store.py` row.

## Assumptions

- `rotation.py` is not a legacy-token owner in the fence inventory, so this document must not name `memory_links`,
  `memory_jsonl_dir`, `JsonlMemoryStore`, or `import_from_jsonl`.
- Sidecar handling is owned by `scripts/db/helper.py` (opens create and unlink the sidecars it created) and the
  quarantine naming recorded in `scripts/db/artifact_retention.py`; this row does not move that ownership.
- A failing archive is left in place for forensics, which is the current verified-recovery-point behavior, so no new
  cleanup step is added.

## Design decisions

- The archive is one unit: the database file and the sidecars that belong to the same checkpoint are copied together,
  so an archive cannot contain a database whose WAL content is not in it.
- A WAL-consistent copy is produced by the Online Backup API, which is what keeps the sidecars from being archived as
  separate recovery points.
- The workflow and rag domains keep their current archive behavior; only the session unit changes.

## Alternatives considered

- Copy the `-wal` file alongside the database: rejected, the backup API already folds the WAL content into the copy,
  and copying it again would create an archive that is not a single recovery point.

## Implementation
### Target file
`scripts/db/rotation.py`

### Procedure

- Extend `_archive_db_file` so the session archive records the sidecars that belong to the same unit
  (`_archive_sidecars` (new)), and keep `_resolve_archive_dir`, `_verify_archive`, `rotate_session_db`,
  `rotate_workflow_db`, `rotate_all_dbs`, and `rotate_db` behavior unchanged.

### Method

- One added step inside the existing archive flow: the backup call stays the copy mechanism, and the verification
  result stays the gate that declares the archive a recovery point.

### Details

- Only sidecars that exist before the open are recorded, which is what keeps a sidecar this process created from
  being archived as part of the unit.
- The archive directory default comes from `DbMaintenanceConfig`, so the module keeps reading no configuration file.
- The internal rebuild operation keeps the old FTS or Vector index until the replacement completes; that behavior is
  asserted through `scripts/agent/memory/store.py`, not through a new helper here.

### Companion test files
- `tests/db/test_db_maintenance.py`
  - Procedure: assert the session archive contains the database and its sidecars as one unit, and add the canonical
    FTS table case, keeping the existing `memories_fts` fixture assertions.
  - Validation: `uv run pytest tests/db/test_db_maintenance.py`, which asserts one archive unit with no partial
    sidecar and that the rebuild keeps the old index until the replacement completes.

## Compatibility considerations

- This row belongs to the same release unit as `scripts/db/schema_sql.py`, `tools/check_db_separation.py`, and
  `deploy/init_db.sh`; a DDL-only commit fails the gate until the inventories land.
- `scripts/db/__init__.py` re-exports the maintenance entry points, so public signatures stay unchanged.

## Security considerations

- N/A: no trust-boundary change; the archive is verified before it is reported as a recovery point.

## Rollback considerations

- N/A: revert the commit; archives already created are left untouched.

## Validation plan

- `uv run pytest tests/db/test_db_maintenance.py`
- Full sequence per `rules/toolchain.md` with `uv run python tools/run_validation_gates.py`.

## Completion criteria

- An old Session database and its sidecars are archived as one unit, and the rebuild operation keeps the old index
  until the replacement completes.

## Out of Scope

- The drift refusal (`create_schema.py`), the rebuild implementation (`store.py`), retention policy (amem005), and
  sidecar quarantine retention (`artifact_retention.py`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `_archive_sidecars` (new) so the session archive is one unit | Completed | 20261202-160332 | 20261202-160332 | Deviation: a second helper, _existing_sidecars (new), was added so existence is resolved before the open in one place and the recorded name keeps the archive copy's stem. Only the session domain records sidecars; the rag and workflow paths are unchanged. Recorded names use the resolved archive name, so a collision suffix stays consistent with the copy. |
| 2 | Add the one-unit and canonical FTS assertions to the companion test | Completed | 20261202-160332 | 20261202-160332 | Deviations (maintainer decision 2026-12-02): the unit assertions are split across the two helpers plus one full-flow case, because the copy path cannot observe a sidecar that the open consumes - SQLite folds the WAL content into the backup copy, so a sidecar is recorded only when it is still present. The session fixture DDL gained the canonical event table and the canonical FTS table so archive verification passes; the existing memories_fts fixture assertions are unchanged. The rebuild assertion named in the Validation line is not in this file: the procedure records the rebuild behavior as asserted through the store row, so this companion covers only the archive unit. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261202-160332 | 20261202-160332 | tests/db/test_db_maintenance.py: 129 passed (6 added in TestSessionArchiveUnit). Impact-selected run: 131 passed. Gates pass; the 2 mypy errors in scripts/agent/commands/memory_data_ops.py remain the recorded allowed state. No docs change: docs/00_index.md has no task-scope row for the rotation/archive scope. |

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
- **Requirement ID**: `REQ-002` (archive-and-recreate with the sidecars archived as one unit)
- **Source issue**: `issues/done/20261127-085931_amem003_episodic-core-recovery.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261201-211818_amem003_episodic-core-recovery.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-222749
- **Related target files**: `scripts/db/rotation.py`, `tests/db/test_db_maintenance.py`
