## Goal
- Create the controlled export writer: the three formats, owner-only permissions, CSV formula escaping, reuse of the contract's value rules, and the audited run (REQ-004, REQ-008; AC-4, AC-6).

## Scope
**Release unit**: N/A: not part of a release unit

- `scripts/audit_store/maintenance_export.py` (new): the format writers, the export-root and file permission rules, the CSV escaping rule, and `run_export()`. The value rules it reuses are read from `scripts/audit_store/events.py` and are not redefined here.

## Assumptions
- Needs confirmation (non-blocking): the escape mechanism is a single leading apostrophe inserted before a cell whose first character is `=`, `+`, `-`, `@`, tab or carriage return. This is this procedure's choice; the Plan requires escaping, not a specific marker, so the test must pin the chosen marker before the rule is treated as settled.
- The export root and the files are created by the Writer process, `0700` and `0600` (the Plan's Assumptions); `deploy/deploy.sh` creates only the backup directory.
- `details_json` is included in export output but not in the query reply (owner decision of 2026-12-08, `UNK-01`).
- Export runs on the worker that owns the maintenance connection, so it uses the same granted connection as the query module through `scripts/audit_store/maintenance_query.py`'s read path, which is a reference dependency, not a modification target.
- Cross-plan overlap: the append path and the value rules belong to the executed retention Plan; this module calls them.

## Design decisions
- No new redaction rule: the store already holds hashed values, so the export writes the stored values as they are; a path or URL cannot appear because `validate_event()` refused it at append time (`scripts/audit_store/events.py:291`).
- The audit record names the export path as `path_hash`, since an absolute path cannot enter `details_json`; the file itself is the evidence, not the record.

## Alternatives considered
- Writing the export through the client and letting an agent process create the file: rejected, the Writer process owns the store and the export root, and a client cannot write inside the export root without widening its boundary.
- Quoting CSV cells only: rejected, quoting does not stop a spreadsheet from evaluating a formula-leading cell.

## Implementation
### Target file
`scripts/audit_store/maintenance_export.py` (new)

### Procedure
- Define `EXPORT_FORMATS (new)` as `json`, `jsonl`, `csv` and refuse any other value before a file is created.
- Create the export root with `0700` if it does not exist, refuse a path outside it, and write each file with `0600` through `os.open(..., 0o600)` rather than a default-umask write.
- Add `escape_csv_cell (new)`, the formula-leading-character rule above, and apply it to every cell.

### Method
- `run_export(conn, append, config, request)` takes the same shape as `scripts/audit_store/maintenance_query.py`'s run: bounded period, bound parameters, and the completion record appended through the normal append path after the file is written.
- The record carries `op="export"`, `format`, `rows_returned`, `truncated`, `path_hash` (sha256 of the written path through `carry_value()`), and an empty `backup_id`.

### Details
- The file name is the run id the Writer assigns, as `run_id` is for a purge; no caller-supplied name reaches the filesystem.
- `json` writes one object per row with the projection fields plus `details_json`; `jsonl` writes one object per line; `csv` writes a header row of the same fields.

### Companion test files
- `tests/audit_store/test_maintenance_export.py` (new)
  - Procedure: cases for directory `0700` and file `0600`, each format, the escaping of a formula-leading cell, the export-root refusal for a path outside the root, and the audited record. Model: `tests/audit_store/test_events.py` for the path and URL refusal.
  - Validation: `uv run pytest tests/audit_store/test_maintenance_export.py -q`.

## Compatibility considerations
- `scripts/audit_store/maintenance_protocol.py` defines `format` as a typed string argument; the format vocabulary stays in this module, so the protocol does not need a format enum.
- The layer contract `audit-store-is-leaf` holds: this module imports `audit_store` and `shared` only.

## Security considerations
- Owner-only permissions on both the directory and the file, and no formula-leading cell leaves the escaping rule; no secret, raw URL or absolute path can appear in the output because the stored values are already hashed.

## Rollback considerations
- Revert the commit; exported files are operator artifacts, not persisted store state.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `scripts/audit_store/maintenance_export.py` | Unit | `uv run pytest tests/audit_store/test_maintenance_export.py -q` | Permissions, formats, escaping, refusal and the record pass |
| Static security | Static | `uv run bandit -r scripts/ -c pyproject.toml` | No new finding (baseline Low 43, Medium 4, High 0) |
| All changed Python files | Static | `uv run ruff format`, `uv run ruff check`, `uv run mypy`, `uv run lint-imports` | No new finding |

## Completion criteria
- An export runs only inside the configured root, creates `0700`/`0600` paths, escapes formula-leading cells, emits the three formats, writes no unhashed value, and appends one `maintenance_op` record per run.

## Out of Scope
- The query projection and bounds (row 10), the backup manifest (row 14), the socket routing (row 18).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Escape marker is this procedure's choice, needs confirmation |
| 2 | Add or update tests per Validation plan | Pending | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | Docs row 26 states the export boundary; not this document's target |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Requirement ID**: `REQ-004` (the controlled export writer), `REQ-008` (the audited run)
- **Source issue**: issues/20261207-100130_auditops003_audit-backup-restore-query.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261208-065410_auditops003_audit-backup-restore-query.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261208-075108
- **Related target files**: `scripts/audit_store/maintenance_export.py`, `tests/audit_store/test_maintenance_export.py`
