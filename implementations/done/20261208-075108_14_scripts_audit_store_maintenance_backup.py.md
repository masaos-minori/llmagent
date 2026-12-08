## Goal
- Create the audit store's backup path: staging through the SQLite online backup API, verification of the copy, the manifest, generation retention, and the audited run (REQ-005, REQ-006, REQ-008; AC-1, AC-2, AC-6).

## Scope
**Release unit**: N/A: not part of a release unit

- `scripts/audit_store/maintenance_backup.py` (new): `run_backup()`, the copy verification, the manifest writer, and the generation-retention step. `scripts/audit_store/identity.py`, `scripts/audit_store/integrity.py`, `scripts/audit_store/ddl.py` and `scripts/shared/schema_fingerprint.py` are read as authorities and MUST NOT be modified.

## Assumptions
- Only a verified generation enters the backup directory (AC-1); a failed verification leaves nothing inside it and the run answers a typed refusal.
- Staging is the system temporary directory, `tempfile.mkdtemp(prefix="audit-backup-")`, which is never the configured root (owner decision of 2026-12-08): `deploy.sh` creates only the backup root, so nothing else needs a configured directory. The run removes its own staging directory at the end, in success and in refusal, so a refused verification leaves nothing behind anywhere; the companion test pins that no `audit-backup-*` directory remains in the temporary root after a refused run. `shutil.move` rather than `os.rename`, because the staging root and the backup root can sit on different filesystems where rename raises EXDEV.
- The marker rule is not applied to a copy: `marker_path()` is one marker in the live store's parent directory (`scripts/audit_store/identity.py:78`), so a generation under /opt/llm/backups/audit would read the wrong marker. Identity for a generation is established by comparing its `store_meta` row with the live store's stamped identity (the Plan's corrected design finding).
- `Connection.backup()` issues no authorizer callback (probe of 2026-12-08, `sqlite3` 3.53.4), so the copy is produced through the denied connection; the new `store_meta` read grant (row 5) is needed only to read the copy's identity row. `VACUUM INTO` issues callbacks and is refused, so it is not a usable path.
- The manifest fields are `backup_id`, `store_uuid`, `generation`, `user_version`, `schema_fingerprint`, `row_count` (new), `verified_at` (new), `source_store_path_hash` (new); confirmed by the owner on 2026-12-08 and pinned by the companion test in the same change.
- Probe of 2026-12-08 (`sqlite3` 3.53.4, `.venv` Python 3.13): `pages` is keyword-only on `Connection.backup()`, a positional `0` raises `TypeError`; the copy preserves `PRAGMA user_version = 2`, the `store_meta` identity row, and the stream heads; `integrity.verify_all()` returns no finding through the granted copy connection, where a `store_meta` read is granted and a write is refused.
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
- `run_backup(maintenance, *, append, config, request, run_id)`: open a staging connection, call `maintenance.connection.backup(copy)`, then verify.
  - Finding (2026-12-08): the planned `store` argument is not needed. The record goes through the caller's `append` callable and the identity comes from `maintenance.identity`, so the module has no reason to hold the runtime store; the signature matches `retention.run_purge` in that respect. `run_id` is the job id the Writer worker assigns (owner decision of 2026-12-08, the same decision as procedure 12).
- Verification steps, in order: read the copy's `store_meta` identity row and compare `store_uuid`, `generation`, `PRAGMA user_version` and the stored `schema_fingerprint` with `maintenance.identity`; run `integrity.verify_all()` on the copy and require no finding; compare each `audit_stream_heads` row (`last_event_seq`, `last_record_hash`) with the live store's.
- Only after all three pass, move the staged file into `config.backup_dir`, write the manifest, and then apply the generation retention rule.

### Method
- The module takes the connections the worker owns (`scripts/audit_store/writer_server.py:_execute`) and appends its record through the passed `append` callable, as `scripts/audit_store/retention.py:193` does.

### Details
- Record fields: `op="backup"`, `backup_id` (the run id), `rows_returned` set to the copy's row count, `path_hash` as sha256 of the generation path through `carry_value()`, `format` empty, `truncated` empty.
- The copy is never treated as a live store: no identity stamping, no marker write, no `assert_matches` call against a different DDL.
- The generation file's mode is set again after `shutil.move`, because the staged file carries the mode the copy connection created it with; every file inside the root must be `0600` and the root `0700`, set explicitly rather than through the mode argument alone since the process umask applies (`os.chmod`, `os.fchmod`).
- Retention orders generations by the manifest's `verified_at` and `backup_id`, and a generation whose manifest cannot be read is neither removed nor counted.
- The stream-head comparison is exact rather than a prefix check: the single worker thread owns both connections (`scripts/audit_store/writer_server.py:6`), so no append can move a live head during the run.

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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261208-111529 | 20261208-111529 | Implemented as run_backup(maintenance, *, append, config, request, run_id); the planned store argument is unnecessary because identity comes from maintenance.identity and the record goes through the caller's append callable, as run_purge does. run_id is the job id the Worker assigns (owner decision of 2026-12-08, the same as procedure 12). |
| 2 | Add or update tests per Validation plan | Completed | 20261208-111529 | 20261208-111529 | 19 cases pass: verification before acceptance, the identity comparison without the marker rule, the manifest contents pinned as the confirmed field set, the copy path through the denying authorizer, the modes, the staging rule, and retention at the configured count. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261208-111529 | 20261208-111529 | Targeted run 19 passed; ruff, ruff format, mypy, bandit and lint-imports clean. detect_stale_references.py reports new_target_exists, which is the completed-procedure state (Blocker Log). |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261208-111529 | 20261208-111529 | Docs rows 26, 27, 28 state the backup policy; not this document's target |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | Manifest field list and the staging location were this procedure's choice and needed confirmation. | Confirmed by the owner: the manifest fields as written, and staging in the system temporary directory removed at the end of the run; the run id is the job id the Worker assigns, as procedure 12. | 2026-12-08 |
| 3 | `detect_stale_references.py` reports `new_target_exists` for the target file. | Not a defect: the file was declared new by this procedure and now exists, which is the state a completed procedure is in. Recorded here rather than rewritten. | 2026-12-08 |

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
