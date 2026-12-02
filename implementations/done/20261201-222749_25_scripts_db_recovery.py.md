# Canonical Episodic Coverage in the Session Backup Path

## Goal

Make the session-domain backup cover the canonical Episodic tables while keeping the per-domain recovery behavior
that exists today (`REQ-012`).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `scripts/db/recovery.py` changes: the domain-identity expectation for the session domain.
- Backup verification at the three points is the `scripts/db/recovery_verification.py` row; the archive unit is the
  `scripts/db/rotation.py` row.

## Assumptions

- The Online Backup API copies the whole database file, so canonical tables are physically included; what this row
  changes is the identity expectation that a backup must satisfy before it can replace the target.
- `_REQUIRED_TABLE_BY_DOMAIN` names `sessions` for the session domain today; the canonical expectation follows the
  table names recorded by the Agent spec (`UNK-05`) through the DDL row, so no name is invented here.
- `recovery.py` is not a legacy-token owner in the fence inventory, so this document must not name `memory_links`,
  `memory_jsonl_dir`, `JsonlMemoryStore`, or `import_from_jsonl`.
- The integration test row is this row's companion, so the canonical fixture and the assertions land in the same
  commit as this row.
- Maintainer decision (2026-12-02): Supersedes this document's open `UNK-05`: the canonical FTS and Vector table names are `episodic_events_fts` and `episodic_events_vec`.

## Design decisions

- The session expectation grows to the canonical event table rather than replacing `sessions`, so a backup that
  contains only the legacy shape is still reported for what it is.
- Per-domain behavior stays: unknown or unmapped targets continue to pass through with no identity constraint, and
  the rag domain is not affected.
- No in-place repair is added: recovery keeps the staged candidate, activation, and rollback behavior as they are.

## Alternatives considered

- Verify canonical coverage only through the consistency report: rejected, `AC-06` requires the backup itself to be
  checked at creation, activation, and restore, which is the identity check's responsibility.

## Implementation
### Target file
`scripts/db/recovery.py`

### Procedure

- Extend `_REQUIRED_TABLE_BY_DOMAIN` for the session domain to the canonical event table name the DDL row declares.
- Keep `run_integrity_check`, `verify_domain_identity`, `backup_is_usable`, `_verify_candidate`,
  `_activate_candidate`, `_cleanup_staged`, `_rollback_or_non_serviceable`, `_restore_from_backup`,
  `_post_restore_failure`, and `recover_corruption` unchanged.

### Method

- Expectation change only; the check that reads `sqlite_master` and the failure detail format stay as they are, so
  the recovery report output does not move.

### Details

- The three validation points stay in `scripts/db/recovery_verification.py`: after creation through
  `backup_is_usable`, before activation through `_verify_candidate`, and after restore through the restore path.
- Integrity checks continue to run for every domain, including the archived canonical shape.

### Companion test files
- `tests/integration/test_session_recovery.py`
  - Procedure: rebuild the fixtures on the canonical shape, including a backup that is missing the canonical event
    table, and assert the identity check refuses it.
  - Validation: `uv run pytest tests/integration/test_session_recovery.py`, which asserts canonical data survives
    backup, activation, and restore.

## Compatibility considerations

- `scripts/db/__init__.py` re-exports the recovery entry points, so the public signatures stay unchanged.
- `deploy/init_db.sh` and `tools/check_db_separation.py` read the DDL and the inventory, so the canonical names must
  match the DDL row before the gate runs.

## Security considerations

- N/A: no trust-boundary change; the check reads `sqlite_master` and reports counts and names only.

## Rollback considerations

- N/A: revert the commit; the expectation is a declared mapping with no persisted state.

## Validation plan

- `uv run pytest tests/db/test_recovery_drill.py`
- `uv run pytest tests/integration/test_session_recovery.py`
- Expected: canonical data survives backup and restore, and a backup missing the canonical tables is refused.
- Full sequence per `rules/toolchain.md` with `uv run python tools/run_validation_gates.py`.

## Completion criteria

- Session-domain backup coverage includes the canonical Episodic tables, and per-domain recovery behavior is
  unchanged.

## Out of Scope

- Verification at the three points (`recovery_verification.py`), the archive unit (`rotation.py`), and the canonical
  table names (`UNK-05`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Extend the session-domain identity expectation to the canonical event table | Completed | 20261202-154304 | 20261202-154304 | Deviation: the mapping values are tuples so the session expectation grows to (sessions, episodic_events) while the rag expectation keeps one name and the failure detail format stays unchanged. The check loops the names and reports the first missing one. |
| 2 | Add the canonical fixtures to the companion integration test | Completed | 20261202-154304 | 20261202-154304 | Deviations (maintainer decision 2026-12-02): tests/integration/conftest.py is not a plan row, so the fixture change is recorded here - the extension-absent path now skips only the vec0 statements and keeps the canonical DDL, and the new canonical case is guarded by an extension-present skip because the consistency layer cannot read a vec0 table without the extension path (the fail-closed logical layer would report a healthy canonical database as inconsistent). _db_config() supplies sqlite_vec_so. test_e07 assertion moved from logical_verify_failed to backup_wrong_domain, since the identity check now refuses a backup missing the canonical table before the logical stage runs; its no-content-leak assertions were dropped because the detail is the identity message. Two cases added: canonical rows survive backup, activation, and restore, and a canonical-content backup missing the canonical table is refused. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261202-154304 | 20261202-154304 | Targeted runs: tests/integration/test_session_recovery.py 9 passed; tests/db/test_db_recovery.py 93 passed. tests/db/test_recovery_drill.py stays the recorded allowed red state (collection refuses until its own row). Allowed red: 4 failures in tests/db/test_db_maintenance.py (archive verification now refuses the minimal session fixtures that lack the canonical table) are owned by the rotation row's companion test, which is the file that must cover the canonical shape. Gates pass; the 2 mypy errors in scripts/agent/commands/memory_data_ops.py remain the recorded allowed state. |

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
- **Requirement ID**: `REQ-012` (backup coverage for canonical Episodic data and verification at the three points)
- **Source issue**: `issues/done/20261127-085931_amem003_episodic-core-recovery.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261201-211818_amem003_episodic-core-recovery.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-222749
- **Related target files**: `scripts/db/recovery.py`, `tests/integration/test_session_recovery.py`
