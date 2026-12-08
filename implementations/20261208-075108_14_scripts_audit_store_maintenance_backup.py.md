## Goal
- Create the audit store's backup path: staging through the SQLite online backup API, verification of the copy, the manifest, generation retention, and the audited run (REQ-005, REQ-006, REQ-008; AC-1, AC-2, AC-6).

## Scope
**Release unit**: N/A: not part of a release unit

- `scripts/audit_store/maintenance_backup.py` (new): `run_backup()`, the copy verification, the manifest writer, and the generation-retention step. `scripts/audit_store/identity.py`, `scripts/audit_store/integrity.py`, `scripts/audit_store/ddl.py` and `scripts/shared/schema_fingerprint.py` are read as authorities and MUST NOT be modified.

## Assumptions
- Only a verified generation enters the backup directory (AC-1); a failed verification leaves the staging file outside it and the run answers a typed refusal.
- The marker rule is not applied to a copy: `marker_path()` is one marker in the live store's parent directory (`scripts/audit_store/identity.py:78`), so a generation under /opt/llm/backups/audit would read the wrong marker. Identity for a generation is established by comparing its `store_meta` row with the live store's stamped identity (the Plan's corrected design finding).
- `Connection.backup()` issues no authorizer callback (probe of 2026-12-08, `sqlite3` 3.53.4), so the copy is produced through the denied connection; the new `store_meta` read grant (row 5) is needed only to read the copy's identity row. `VACUUM INTO` issues callbacks and is refused, so it is not a usable path.
- The manifest fields are `backup_id`, `store_uuid`, `generation`, `user_version`, `schema_fingerprint`, `row_count` (new), `verified_at` (new), `source_store_path_hash` (new); this list is this procedure's choice and must be pinned by the test in the same change.
- Cross-plan overlap: `config/audit_writer.toml` and `scripts/audit_store/writer_config.py` are shared with the retention and capacity Plans, both executed; the six keys this Plan adds (`backup_dir`, `backup_generations`) must not collide with the keys those plans added.

## Design decisions
- Verification happens before acceptance, so the directory only ever holds verified generations; retention then removes the oldest verified generations beyond `backup_generations` (10), never a generation whose manifest is unreadable.
- The manifest is written after verification and is the record a restore candidate is validated against, which keeps restore independent of the Writer.
- Retention is performed by the Writer, not by a cron or a shell wrapper (owner decision of 2026-12-08).

## Alternatives considered
- `VACUUM INTO` for the copy: rejected, it is refused by the maintenance authorizer and would require DDL grants.
- File copy with `shutil`: rejected, a hot file copy is not a consistent snapshot; the online backup API is the consistency mechanism.
- Applying `verify_identity()` to the copy: rejected by the marker rule (see Assumptions).

## Implementation
### Target file
`scripts/audit_store/maintenance_backup.py` (new)

### Procedure
- Define `MANIFEST_FIELDS (new)` and `GENERATION_NAME (new)` naming rule: `<backup_id>.sqlite` and `<backup_id>.manifest.json` inside `config.backup_dir`.
- `run_backup(store, maintenance, append, config, request)`: open a staging connection, call `maintenance.connection.backup(dest)`, then verify.
- Verification steps, in order: read the copy's `store_meta` identity row and compare `store_uuid`, `generation`, `PRAGMA user_version` and the stored `schema_fingerprint` with `maintenance.identity`; run `integrity.verify_all()` on the copy and require no finding; compare each `audit_stream_heads` row (`last_event_seq`, `last_record_hash`) with the live store's.
- Only after all three pass, move the staged file into `config.backup_dir`, write the manifest, and then apply the generation retention rule.

### Method
- The module takes the connections the worker owns (`scripts/audit_store/writer_server.py:_execute`) and appends its record through the passed `append` callable, as `scripts/audit_store/retention.py:193` does.

### Details
- Record fields: `op="backup"`, `backup_id` (the run id), `rows_returned` set to the copy's row count, `path_hash` as sha256 of the generation path through `carry_value()`, `format` empty, `truncated` empty.
- The copy is never treated as a live store: no identity stamping, no marker write, no `assert_matches` call against a different DDL.

### Companion test files
- `tests/audit_store/test_maintenance_backup.py` (new)
  - Procedure: cases for verification before acceptance, the identity comparison without the marker rule, the manifest contents, the copy path through an authorizer that denies `store_meta` for write, and generation retention at the configured count. Models: `tests/audit_store/test_identity.py` for the refusal states, `tests/audit_store/test_integrity.py` for the walk.
  - Validation: `uv run pytest tests/audit_store/test_maintenance_backup.py -q`.

## Compatibility considerations
- The drill (row 23) and the integration roundtrip (row 22) call this module through the Writer, so its signature is the contract the worker routes.
- `scripts/db/recovery_drill.py` must not gain the audit store in its store map: the audit drill is this Plan's own integration test.

## Security considerations
- The backup directory is owner-only; the manifest carries no raw path, only a hashed source path.

## Rollback considerations
- Revert the commit. A generation already in the backup directory is evidence and is not deleted by the rollback; the retention rule is the only removal path for generations.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `scripts/audit_store/maintenance_backup.py` | Unit | `uv run pytest tests/audit_store/test_maintenance_backup.py -q` | Verification-before-acceptance, identity, manifest, copy path and retention cases pass |
| Layer contract | Static | `uv run lint-imports` | `audit-store-is-leaf` holds |
| All changed Python files | Static | `uv run ruff format`, `uv run ruff check`, `uv run mypy`, `uv run bandit -r scripts/ -c pyproject.toml` | No new finding |

## Completion criteria
- A backup enters the backup directory only after identity, chain and stream-head verification pass; the manifest describes that verified generation; no generation beyond the configured count remains; and one `maintenance_op` record is appended per run.

## Out of Scope
- The restore sequence (row 16), the deployment directory creation (row 24), and the `store_meta` read grant itself (row 5).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Manifest field list is this procedure's choice, needs confirmation |
| 2 | Add or update tests per Validation plan | Pending | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | Docs rows 26, 27, 28 state the backup policy; not this document's target |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Requirement ID**: `REQ-005` (backup through the online backup API with retained generations), `REQ-006` (verification of the copy), `REQ-008` (the audited run)
- **Source issue**: issues/20261207-100130_auditops003_audit-backup-restore-query.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261208-065410_auditops003_audit-backup-restore-query.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261208-075108
- **Related target files**: `scripts/audit_store/maintenance_backup.py`, `tests/audit_store/test_maintenance_backup.py`
