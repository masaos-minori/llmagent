## Goal
- State the six approved recovery and read values in the shipped Writer configuration (REQ-009; AC-1, AC-3, AC-5).

## Scope
**Release unit**: N/A: not part of a release unit

- `config/audit_writer.toml`: six new keys with the owner-approved values. The existing 16 keys, including `max_frame_bytes = 16384` at `config/audit_writer.toml:8`, are not changed.

## Assumptions
- Confirmed this cycle: the key names come from row 7's procedure (`backup_dir`, `backup_generations`, `export_dir`, `query_row_cap`, `query_max_period_days`, `maintenance_frame_bytes`), confirmed by the owner on 2026-12-08; the loader refuses an unknown key, so both files changed in the same change (row 7 landed first, this file matches it).
- Values are the owner decisions of 2026-12-08: /opt/llm/backups/audit, 10 generations, /opt/llm/run/audit_exports, 1000 rows, 90 days, 1048576 B (the frame value amended from 524288 B on 2026-12-08 during procedure 3; see the plan Blocker Log).

## Design decisions
- The maintenance frame limit is written as its own key rather than raising `max_frame_bytes`, so the runtime limit stays as the pinned value its test asserts.

## Alternatives considered
- N/A: the values and the fact that they are configuration are owner decisions, so no alternative shape is open here.

## Implementation
### Target file
`config/audit_writer.toml`

### Procedure
- Append the six keys after the existing capacity block, one comment line each, keeping every comment run at or below 5 lines (`tools/check_config_comment_length.py`, `THRESHOLD_LINES = 5`).
- Do not add a comment block that restates the requirement text; state the value's meaning in one line.

### Method
- N/A: the file is data read by `load_writer_config()`; no code is in this row.

### Details
- Keep the header comment's "Initial values approved 2026-12-07" line unchanged and add the 2026-12-08 decisions as a separate line, per `docs/00_governance/governance_01_documentation-policy.md` current-behavior wording.

## Compatibility considerations
- `tests/audit_store/test_writer_config.py` reads the shipped file at `tests/audit_store/test_writer_config.py:29` and `:37`, so the shipped values must match the assertions added by row 7's companion.
- `deploy/deploy.sh` already copies this file (`deploy/deploy.sh:168`); no deployment change is needed for these keys.

## Security considerations
- N/A: configuration values only; the paths are operator-owned directories.

## Rollback considerations
- Revert the commit with row 7; a key present in the file but not in `_KEYS` makes the loader refuse the file.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `config/audit_writer.toml` | Unit | `uv run pytest tests/audit_store/test_writer_config.py -q` | The shipped-file case reads the six approved values |
| Config comment blocks | Static | `uv run python tools/check_config_comment_length.py` | Pass |

## Completion criteria
- The file parses, the six keys carry the approved values, no comment block exceeds 5 lines, and the existing 16 keys are unchanged.

## Out of Scope
- The key names' validation rules (row 7), directory creation (row 24).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261208-101339 | 20261208-101339 | Six keys appended, one comment line each; maintenance_frame_bytes written as 1048576 (amended value), the runtime key stays 16384. Header gained the 2026-12-08 decisions line. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261208-101339 | 20261208-101339 | check_config_comment_length 0 errors 0 warnings; 46 existing tests pass; end-of-batch full suite pending |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Requirement ID**: `REQ-009` (the approved values are shipped in configuration)
- **Source issue**: issues/20261207-100130_auditops003_audit-backup-restore-query.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261208-065410_auditops003_audit-backup-restore-query.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261208-075108
- **Related target files**: `config/audit_writer.toml`
