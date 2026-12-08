## Goal
- Add the six recovery and read limits to the Writer configuration as validated settings with defaults and unknown-key refusals (REQ-009; AC-1, AC-3, AC-5).

## Scope
**Release unit**: N/A: not part of a release unit

- `scripts/audit_store/writer_config.py`: `_KEYS`, `WriterConfig`, the defaults, and `load_writer_config()`. The existing keys and their validators are not changed.

## Assumptions
- Confirmed (owner decision of 2026-12-08, this cycle): the six key names are `backup_dir`, `backup_generations` (new), `export_dir` (new), `query_row_cap` (new), `query_max_period_days` (new), `maintenance_frame_bytes` (new), and they are pinned by `tests/audit_store/test_writer_config.py`. The owner decisions of 2026-12-08 named the values, not the names. `config/audit_writer.toml` (row 8) and `docs/41_db/db_10_audit_store.md` (docs row 26) must use the same names, and `tools/check_docs_consistency.py --domain db` cross-checks the keys against `scripts/`.
- Corrected (this cycle, owner decision of 2026-12-08): `DEFAULT_MAINTENANCE_FRAME_BYTES` is 1048576, not 524288. The full-cap query reply (1000 rows, 17 fields) measures 651056 B at the realistic maximum row shape, which 524288 B cannot carry; the Plan's REQ-003 was amended in procedure 3.
- `maintenance_frame_bytes` (new) is a second limit for the maintenance socket only; `max_frame_bytes` stays the runtime limit at 16384 (`config/audit_writer.toml:8`), so a runtime frame is never widened.
- The directories are created by the Writer process with owner-only permissions; `deploy/deploy.sh` (row 24) only creates the backup directory.
- Cross-plan overlap: `config/audit_writer.toml` and this module are shared with the executed retention Plan (4 keys) and the capacity Plan (7 keys); this Plan lands after both, so the file is re-read before editing — the current `_KEYS` holds 16 keys, 22 after this change.

## Design decisions
- The limits are configuration, not constants, per REQ-009: the query module and the backup module read them from `WriterConfig` rather than defining their own values.
- New validators reuse the existing helpers (`_positive_int`, `_positive_number`) so a bad value fails at load, as the capacity keys do.

## Alternatives considered
- Keeping the row cap and period as module constants in `scripts/audit_store/maintenance_query.py`: rejected by REQ-009, which names them as configuration keys.
- Reusing `max_frame_bytes` for the maintenance socket: rejected by REQ-003, because the runtime limit must stay unchanged for the append path.

## Implementation
### Target file
`scripts/audit_store/writer_config.py`

### Procedure
- Add the six `DEFAULT_*` constants next to the existing defaults at `scripts/audit_store/writer_config.py:23-38`, with the approved values: /opt/llm/backups/audit, 10, /opt/llm/run/audit_exports, 1000, 90, 1048576 (amended, see Assumptions).
- Add the six names to `_KEYS` at `scripts/audit_store/writer_config.py:40-57`.
- Add the six fields to `WriterConfig` at `scripts/audit_store/writer_config.py:70-87`, after the capacity fields, in the same order as `_KEYS`.

### Method
- In `load_writer_config()` (`scripts/audit_store/writer_config.py:138`), read each new key with the existing default-fallback pattern: `backup_dir` and `export_dir` (new) as non-empty strings, the other four through `_positive_int`.
- The unknown-key refusal at `scripts/audit_store/writer_config.py:152` needs no change: adding the names to `_KEYS` is what makes them accepted.

### Details
- `maintenance_frame_bytes` (new) is compared with `MAX_EVENT_BYTES` (8192) only indirectly: a value below the event limit is refused by the positive-int rule, not by a new cross-key rule; no cross-key rule is added.

## Compatibility considerations
- `tests/audit_store/test_writer_config.py` is not a companion of this document: it is its own Plan row (row 9) and is named in the `Related Tests` cell of two rows, so it fails the companion condition that exactly one other row name it; the cases for this row are written by row 9's document.
- Consumers: `scripts/audit_store/maintenance_query.py`, `scripts/audit_store/maintenance_export.py`, `scripts/audit_store/maintenance_backup.py` and `scripts/audit_store/writer_server.py` read the fields; the frozen dataclass is the only contract they use.
- `docs/41_db/db_10_audit_store.md` lists the configuration keys, so it must state the six names before the docs checkers run.

## Security considerations
- The directories are operator paths from configuration; the loader does not create or resolve them, so no path-traversal behavior is introduced here.

## Rollback considerations
- Revert the commit; the shipped configuration file (row 8) must be reverted with it, otherwise the loader refuses the six keys as unknown.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `scripts/audit_store/writer_config.py` | Unit | `uv run pytest tests/audit_store/test_writer_config.py -q` | Defaults, shipped values and refusals pass |
| Config comment blocks | Static | `uv run python tools/check_config_comment_length.py` | No comment block longer than 5 lines |
| All changed Python files | Static | `uv run ruff format`, `uv run ruff check`, `uv run mypy`, `uv run lint-imports` | No new finding |

## Completion criteria
- The loader accepts exactly the six new names with the approved defaults, refuses an unknown key, refuses a non-positive value, and `WriterConfig` exposes the six fields.

## Out of Scope
- Creating the directories, writing the manifest, and enforcing the row cap and period (rows 10, 12, 14).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261208-101253 | 20261208-101253 | Six keys added; names confirmed by owner 2026-12-08. maintenance_frame_bytes default amended to 1048576 (the full-cap reply measures 651056 B), recorded in the plan Blocker Log. |
| 2 | Add or update tests per Validation plan | Completed | 20261208-101253 | 20261208-101253 | 46 existing tests pass; the key-name pin is added by procedure 9 (this file is its own Plan row, not a companion). |
| 3 | Run the validation sequence (`rules/tool-gates.md`, `rules/toolchain.md`) | Completed | 20261208-101253 | 20261208-101253 | gates pass; ruff and mypy clean; check_docs_consistency --domain db reports no issue with the six names undocumented yet (procedure 26 writes them); end-of-batch full suite pending |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261208-101253 | 20261208-101253 | N/A: the key list is documented by procedure 26 (docs/41_db/db_10_audit_store.md) |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Requirement ID**: `REQ-009` (the recovery and read limits are configuration keys)
- **Source issue**: issues/20261207-100130_auditops003_audit-backup-restore-query.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261208-065410_auditops003_audit-backup-restore-query.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261208-075108
- **Related target files**: `scripts/audit_store/writer_config.py`, `tests/audit_store/test_writer_config.py`
