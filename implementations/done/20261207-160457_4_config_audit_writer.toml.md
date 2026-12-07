## Goal
- Record the approved capacity thresholds and the sampling interval in the shipped Writer configuration so a deployed Writer classifies with the owner-approved values (REQ-002; AC-2).

## Scope
**Release unit**: N/A: not part of a release unit

- `config/audit_writer.toml`: the seven new key lines and their one-line comments. The existing five keys, the header comment block, and the four retention keys added by the retention Plan are not changed.

## Assumptions
- The approved values are free space 20 and 5 percent, store size 1024 and 4096 MB, WAL size 64 and 256 MB, and a 10 second interval, recorded as owner decisions of 2026-12-07 in the Plan.
- The key names match the loader row (`scripts/audit_store/writer_config.py`) and are pending the same owner decision recorded in the Plan's Blocker Log.
- The file is written after the retention Plan's procedure for this file (`implementations/done/20261207-151253_16_config_audit_writer.toml.md`), which landed and is committed in commit 485816540, so the new keys are appended after its four. Verification 2026-12-07: the shipped file now has nine keys, each with one comment line; the seven new blocks make sixteen.

## Design decisions
- One comment line per new key, matching the file's existing style, so no comment block reaches the 5-comment-line threshold of `tools/check_config_comment_length.py`.
- Values are written as literals, not as the loader defaults, so the shipped file is the record of the approved decision.
- The unit is written into the key name (`_mb`), following the canonical unit convention of `scripts/shared/capacity_metrics.py`, so a reader can tell which pair the number belongs to.

## Alternatives considered
- Keep the thresholds out of the file and rely on the defaults: rejected, AC-2 is proved by the shipped-file test and an unrecorded value is not an approved value.

## Implementation
### Target file
`config/audit_writer.toml`
### Procedure
- Append seven key blocks in this order, each with one comment line: `sampling_interval_seconds` (new) 10, `free_disk_warning_percent` (new) 20, `free_disk_critical_percent` (new) 5, `store_size_warning_mb` (new) 1024, `store_size_critical_mb` (new) 4096, `wal_size_warning_mb` (new) 64, `wal_size_critical_mb` (new) 256.
- Do not add a socket key and do not change the header comment block.
### Method
- Text file edit only; the values must be TOML literals of the type the loader validates.
### Details
- The file grows from 668 B; the only gate on a configuration file is the comment-block rule.

## Compatibility considerations
- `tests/audit_store/test_writer_config.py` line 29 reads the shipped file directly, so this row and that row land in the same change.
- `deploy.sh` already copies `config/` (`deploy/deploy.sh:168`), so no deployment change is needed; deploying remains the owner's decision.

## Security considerations
- A tighter threshold is the safer default: the loader refuses a pair that contradicts the severity direction, so a mistyped value cannot report a full disk as healthy.

## Rollback considerations
- Revert the commit; nothing is deployed, so no running process reads a stale value.

## Validation plan
- `uv run pytest tests/audit_store/test_writer_config.py -q` — the shipped-file test sees the seven keys.
- `uv run python tools/check_config_comment_length.py config/audit_writer.toml` — no finding.
- `uv run python tools/run_validation_gates.py` for the changed path.

## Completion criteria
- The shipped file carries the seven keys with the approved values, no comment block exceeds five lines, and no socket path key appears.

## Out of Scope
- The loader validation, the classification, and the sampler task.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the seven key blocks to the shipped configuration | Completed | 20261207-232149 | 20261207-232149 | Seven key blocks appended after the four retention keys, each with one comment line, in the stated order. No socket key, header unchanged. |
| 2 | Run the configuration comment-length check and the targeted test | Completed | 20261207-232149 | 20261207-232149 | check_config_comment_length: 0 errors, 0 warnings. Targeted test (row 9 landed with this row): the shipped-file case sees the seven values, 46 passed. |
| 3 | Run the validation gates for the changed path | Completed | 20261207-232149 | 20261207-232149 | run_validation_gates: every gate passes for this path; detect_stale_references reports new_target_exists only for procedure 1, whose declared new file now exists after implementation. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | The key names depend on the owner decision recorded in the Plan's Blocker Log; the values themselves are approved | No | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-002` (the approved values live in the Writer configuration)
- **Source issue**: `issues/20261207-100130_auditops002_audit-capacity-health.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-112511_auditops002_audit-capacity-health.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-160457
- **Related target files**: `config/audit_writer.toml`
