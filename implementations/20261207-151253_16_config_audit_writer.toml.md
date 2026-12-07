## Goal
- Record the approved retention settings in the shipped Writer configuration so a deployed Writer purges with the owner-approved depth and batch bound (REQ-007, AC-7).

## Scope
**Release unit**: N/A: not part of a release unit

- `config/audit_writer.toml`: the four new key lines and their one-line comments. The existing five keys and the header comment block are not changed.

## Assumptions
- The approved values are `retention_days` 365 and `batch_rows` 1000, recorded as an owner decision of 2026-12-07 in the Plan.
- `startup_verify_events` 100 is this procedure's choice pending owner confirmation, as recorded in the procedure for `scripts/audit_store/writer_config.py`.
- `maintenance_allowed_uids` stays an empty list in the shipped file: the Writer serves its own effective uid until an owner names the operators.

## Design decisions
- One comment line per new key, matching the file's existing style, so no block reaches the 5-comment-line threshold of `tools/check_config_comment_length.py`.
- Values are written as literals, not as the code defaults, so the shipped file is the record of the approved decision even if a default changes later.

## Alternatives considered
- Leave the keys out and rely on the loader defaults: rejected, AC-7 is proved by the shipped file test, and an unrecorded value is not an approved value.

## Implementation
### Target file
`config/audit_writer.toml`
### Procedure
- Append four key blocks in this order, each with one comment line: `retention_days` (new) 365, `batch_rows` (new) 1000, `startup_verify_events` (new) 100, `maintenance_allowed_uids` (new) empty list.
- Keep the header comment block as it is: the file is still read only by the Writer process.
### Method
- Text file edit only; the loader reads the file with `tomllib`, so the values must be TOML literals of the type the loader validates.
### Details
- `maintenance_allowed_uids = []` is written as an inline array, the same shape `allowed_uids` uses.
- The file grows from 668 B; no length gate applies to a configuration file beyond the comment-block rule.

## Compatibility considerations
- `tests/audit_store/test_writer_config.py` reads the shipped file directly, so this row and its test row must land in the same change.
- `deploy.sh` already copies `config/` to the deployment directory (`deploy/deploy.sh:168`), so no deployment change is needed.

## Security considerations
- A narrower allow-list in the shipped file is the safer default: an empty list grants maintenance only to the Writer's own uid.

## Rollback considerations
- Revert the commit. Nothing is deployed, so no running process reads a stale value.

## Validation plan
- `uv run pytest tests/audit_store/test_writer_config.py -q` — the shipped-file test sees the four keys.
- `uv run python tools/check_config_comment_length.py config/audit_writer.toml` — no finding.
- `uv run python tools/run_validation_gates.py` for the changed path.

## Completion criteria
- The shipped file carries the four keys with the approved values, no comment block exceeds 5 lines, and no socket path key appears.

## Out of Scope
- The loader validation, the purge algorithm, and the second socket.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the four key blocks to the shipped configuration | Pending | — | — | |
| 2 | Run the configuration comment-length check and the targeted test | Pending | — | — | |
| 3 | Run the validation gates for the changed path | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | `startup_verify_events` and `maintenance_allowed_uids` have no recorded owner decision; the values here are this procedure's choice | No | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-007` (the approved retention values live in the Writer configuration)
- **Source issue**: `issues/20261207-100130_auditops001_audit-retention-integrity.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-112218_auditops001_audit-retention-integrity.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-151253
- **Related target files**: `config/audit_writer.toml`, `tests/audit_store/test_writer_config.py`, `scripts/audit_store/writer_config.py`
