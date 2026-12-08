## Goal
- Create the controlled export writer: the three formats, owner-only permissions, CSV formula escaping, reuse of the contract's value rules, and the audited run (REQ-004, REQ-008; AC-4, AC-6).

## Scope
**Release unit**: N/A: not part of a release unit

- `scripts/audit_store/maintenance_export.py` (new): the format writers, the export-root and file permission rules, the CSV escaping rule, and `run_export()`. The value rules it reuses are read from `scripts/audit_store/events.py` and are not redefined here. The bounded-read authority in `scripts/audit_store/maintenance_query.py` was made public in the same cycle (see Assumptions); no other file is modified.

## Assumptions
- Confirmed (owner decision of 2026-12-08, this cycle): the escape marker is a single leading apostrophe before a cell whose first character is `=`, `+`, `-`, `@`, tab or carriage return, and `tests/audit_store/test_maintenance_export.py` pins both the marker and the character set.
- Confirmed (owner decision of 2026-12-08, this cycle): the `json` format writes the whole file as one JSON array document of row objects; `jsonl` writes one object per line.
- Resolved by the owner this cycle: the two statements in this document conflicted — the export reuses the query read path, but this document also said no other file is modified. The single authority for the bounded read is now `scripts/audit_store/maintenance_query.py`, whose period resolution, row cap, and row read are public (`resolve_period()`, `resolve_row_cap()`, `read_rows()`) and whose statement builder takes the projection. Row 10's module and its test were changed in the same cycle for that, so the bounds are not duplicated here.
- The exported `details_json` is the stored canonical JSON string, not decoded into an object: the export writes stored values as they are.
- Confirmed (owner decision of 2026-12-08, this batch): the run id is the job id the Writer worker assigns and passes in as `run_id`, as `retention.py` receives its own, so the file name and the record's run identity are the Writer's, not a value invented here; no caller-supplied name reaches the filesystem, and a run id carrying a traversal segment is refused before the write.
- Both modes are set explicitly (`os.chmod` for the root, `os.fchmod` for the file) because `os.makedirs` and `os.open` apply the process umask, so the mode argument alone does not guarantee `0700` and `0600`.
- The export root and the files are created by the Writer process, `0700` and `0600` (the Plan's Assumptions); `deploy/deploy.sh` creates only the backup directory.
- `details_json` is included in export output but not in the query reply (owner decision of 2026-12-08, `UNK-01`).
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
- `json` writes the file as one JSON array document of row objects with the projection fields plus `details_json`; `jsonl` writes one object per line; `csv` writes a header row of the same fields.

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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261208-103650 | 20261208-103650 | Module created. Findings recorded in Assumptions: escape marker confirmed as a single leading apostrophe (owner, 2026-12-08); json is one JSON array document (owner, 2026-12-08); the read-path conflict (reuse vs no modification) resolved by making maintenance_query resolve_period/resolve_row_cap/read_rows public in the same cycle, so the bounds have one authority; run id is generated here because maintenance_op has no run_id detail key and the record event_id carries it; modes set explicitly because umask applies to os.open and os.makedirs. |
| 2 | Add or update tests per Validation plan | Completed | 20261208-103650 | 20261208-103650 | 27 tests pass. Pins: root 0700 and file 0600, the closed format set, each format shape with details_json, the escape marker and character set, non-leading formula character not escaped, export-root refusal for a traversal name, no file and no record for a refused run, record appended after the file, file name is the run id. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261208-103650 | 20261208-103650 | gates pass; ruff and mypy clean; bandit 0 findings on the two modules; lint-imports 10 kept; tests/audit_store/ 448 passed; end-of-batch full suite pending |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261208-103650 | 20261208-103650 | N/A: the export boundary is documented by procedure 26 |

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
