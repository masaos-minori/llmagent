## Goal
- Add the capacity thresholds and the sampling interval to `WriterConfig` and the loader so the approved values arrive as validated fields (REQ-002; AC-2).

## Scope
**Release unit**: N/A: not part of a release unit

- `scripts/audit_store/writer_config.py`: the seven new fields, the key set, and the loader validation for them. The nine existing fields (the five of this Plan's baseline plus the four the retention row added) and their validation are not changed.

## Assumptions
- This row lands after the retention Plan's procedure for the same file (`implementations/done/20261207-151253_15_scripts_audit_store_writer_config.py.md`, committed in commit 485816540), so `_KEYS` already carries the four retention keys and becomes sixteen members, not twelve; the re-read before implementing is the Plan's dependency rule. Verification 2026-12-07: `git show --stat 485816540` shows this file changed by the prior batch, so the baseline citation below is the post-retention state.
- The key names are this procedure's choice pending the owner decision recorded in the Plan's Blocker Log, because `scripts/shared/capacity_metrics.py` names its metrics `db_size`, `wal_size` and `free_disk` with canonical MB units and excludes the filesystem percentage as a metric. The names here follow that spelling so a later decision to reuse the shared vocabulary changes only the percent pair.
- The test file for this row is its own Plan row (row 9), so this document carries no companion; the assertions for the new keys live in that row's document.

## Design decisions
- Reuse the existing `_positive_int` helper for the size and interval keys, so a bad value is refused by the same path that refuses the existing keys and the message names the key, not the value.
- Add one helper for the percentage pair that refuses a value outside the open interval 0 to 100, so a threshold of 0 or 100 cannot silently mean "never" or "always".
- Enforce the threshold direction in the loader, the way `scripts/shared/capacity_metrics.py` does: the size pair must have warning below critical and the free-space pair warning above critical, so a swapped pair is refused at load time rather than producing a state that never fires.

## Alternatives considered
- Read the thresholds from `scripts/db/config.py`: rejected, `audit.sqlite` has no `DbConfig` path key and the Writer owns its own configuration file.
- Accept the thresholds as floats for the sizes: rejected, `_positive_int` already covers integer values and the approved values are integers.

## Implementation
### Target file
`scripts/audit_store/writer_config.py`
### Procedure
- Add seven fields to `WriterConfig` (Verification 2026-12-07: line 54 in commit 485816540; line 46 was the pre-retention position): `sampling_interval_seconds` (new), `free_disk_warning_percent` (new), `free_disk_critical_percent` (new), `store_size_warning_mb` (new), `store_size_critical_mb` (new), `wal_size_warning_mb` (new), `wal_size_critical_mb` (new), with the approved defaults 10, 20, 5, 1024, 4096, 64 and 256.
- Add the same seven names to `_KEYS` (Verification 2026-12-07: line 34-46 in commit 485816540; line 30-38 was the pre-retention position), which becomes sixteen members.
- Validate each in `load_writer_config`: integers through `_positive_int`, the interval through the existing float path used by `request_timeout_seconds`, and the percentage pair through the new helper `_percent` (new).
- After the values are read, compare each pair for the direction and raise `WriterConfigError` naming the pair when it contradicts.

### Method
- Loader change only; no I/O and no new dependency.
### Details
- The defaults are the approved values, so an empty file loads the approved thresholds; the shipped file still records them explicitly.
- The module is 4170 B in the Plan's baseline record; it is 5589 B in commit 485816540 after the retention row landed, and the change keeps it well under the 32768 B gate.

## Compatibility considerations
- `tests/audit_store/test_writer_config.py` is a primary row of this Plan, so the shipped-file test that reads `config/audit_writer.toml` must see the seven keys in the same change.
- The retention Plan's test for the same file asserts its four keys; both passes must be read together so the key set is not duplicated.
- `tools/check_config_comment_length.py` reads the shipped file, not this module, so no gate change here.

## Security considerations
- A threshold of 0 free space or 100 percent is refused at load, so a mistyped value cannot make a full disk look healthy (AC-2, fail closed).

## Rollback considerations
- Revert the commit; nothing is deployed and no running Writer reads a stale file.

## Validation plan
- `uv run pytest tests/audit_store/test_writer_config.py -q` — the new keys, their defaults, their refusals and the direction check.
- `uv run ruff check`, `uv run mypy`, `uv run lint-imports` — no new finding.

## Completion criteria
- `_KEYS` carries sixteen names, the seven fields exist with the approved defaults, a swapped pair is refused, and the assertions for the existing nine keys still pass.

## Out of Scope
- The classification itself, the sampler task, and the shipped values in `config/audit_writer.toml`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the seven fields, the key set and the validation | Completed | 20261207-232149 | 20261207-232149 | Seven fields, seven names in _KEYS (now sixteen members), _percent for the open interval 0-100, _check_pair for the severity direction. Step 3b corrections applied: the baseline is nine existing fields not five, and the citation lines are 54 and 34-46 in commit 485816540. |
| 2 | Run the configuration test named in Validation plan (its own Plan row) | Completed | 20261207-232149 | 20261207-232149 | Executed with row 9, whose assertions landed in the same change: 46 passed. The key names stay the procedure's choice pending the owner decision on the canonical vocabulary. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261207-232149 | 20261207-232149 | ruff format and check pass; mypy clean on this file. lint-imports runs once at the end of the batch. End of batch run: full suite 18079 passed, 6 skipped; coverage run with the section 7 filter 17962 passed, 4 skipped, diff coverage 97 percent over 248 changed lines, above the 90 gate. Two failures in that parallel run (tests/eventbus/test_eventbus_health.py, tests/audit_store/test_retention.py) did not reproduce in isolation or in a repeated parallel run and match no member's changed-file list, so they are recorded as load-dependent flaky, not as batch failures. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | The key names and the percentage unit are procedure choices pending the owner decision on the canonical vocabulary | No | — |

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
- **Related target files**: `scripts/audit_store/writer_config.py`
