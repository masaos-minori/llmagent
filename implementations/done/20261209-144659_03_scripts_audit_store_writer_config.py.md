## Goal
Move the Writer configuration's free-disk keys from a percentage to megabytes with the owner-approved defaults, reject the removed percentage keys by name, and validate each threshold pair through the shared direction check while keeping the equal-pair refusal (`REQ-002`, `REQ-005`; AC-2, AC-5).

## Scope
**Release unit**: capacity-vocabulary

- **In scope**: `scripts/audit_store/writer_config.py`.
- **Not in scope**: the shipped TOML (row 4), its tests (row 5), and the thresholds builder in the server (row 6).

## Assumptions
- Release unit `capacity-vocabulary` (rows 1 to 16): this module's field rename breaks `thresholds_from_config` in `scripts/audit_store/writer_server.py` until row 6 lands.
- Only the two free-disk keys are renamed; `store_size_*_mb`, `wal_size_*_mb`, and `sampling_interval_seconds` already carry the unit suffix of the shared vocabulary and stay.
- The shared `check_pair_direction` accepts an equal pair while this loader refuses one today and its tests pin the refusal of a swapped pair, so the loader calls the shared check and keeps the equal-pair refusal; the refusal message keeps the form `{pair} pair must have warning below critical` (or `above`).
- The new defaults are the owner decision of 2026-12-09: 4096 MB (warning) and 1024 MB (critical); the production disk size is UNK-02 of the Plan and is confirmed before deployment, because the values are configuration.

## Design decisions
- Two removed keys are rejected by a helper that runs before the unknown-key check, so the message says the key was removed and names its replacement instead of the generic unknown-key list; the helper keeps `load_writer_config` (cyclomatic complexity C 12) from gaining branches.
- The pair check derives the direction from the shared module (`direction_for`) and validates through the shared `check_pair_direction`, so the loader cannot accept a pair another layer rejects.

## Alternatives considered
- Reuse the shared removed-key helper planned for the legacy-audit cutover: rejected, because it does not exist yet and raises another error type than `WriterConfigError`.
- Accept both the old and the new keys for a transition: rejected by the Issue (never accept both names); the Writer has not been started, so no configuration depends on the old names.

## Implementation
### Target file
`scripts/audit_store/writer_config.py`

### Procedure
1. Replace `DEFAULT_FREE_DISK_WARNING_PERCENT` and `DEFAULT_FREE_DISK_CRITICAL_PERCENT` with `DEFAULT_FREE_DISK_WARNING_MB` (new) = 4096 and `DEFAULT_FREE_DISK_CRITICAL_MB` (new) = 1024 (integers, like the other MB defaults).
2. In `_KEYS`, remove `free_disk_warning_percent` and `free_disk_critical_percent` and add `free_disk_warning_mb` and `free_disk_critical_mb`.
3. Add `_REMOVED_KEYS` (new), a mapping from each removed key name to its replacement, and `_refuse_removed_keys` (new), which raises `WriterConfigError` for the first removed key present in the raw table with a message that names the key, says it was removed, and names the replacement; it never echoes a value. Call it in `load_writer_config` immediately before the unknown-key check.
4. In `WriterConfig`, replace the two percentage fields with `free_disk_warning_mb: int = DEFAULT_FREE_DISK_WARNING_MB` and `free_disk_critical_mb: int = DEFAULT_FREE_DISK_CRITICAL_MB`; delete `_percent`.
5. In `load_writer_config`, read the two free-disk keys with `_positive_int` like the other MB keys and pass them to the `WriterConfig` constructor under the new field names.
6. Rewrite `_check_pair` to take the pair name only: map the pair name to its shared metric (`store_size` to the database-size metric, `wal_size`, `free_disk`), take the direction from `direction_for`, call `check_pair_direction` and convert its `ValueError` to `WriterConfigError` with the existing pair message, and also refuse `warning == critical` with the same message; update the three call sites (drop the `high_water` argument).
7. Add the imports from `shared.capacity_metrics`: `METRIC_DB_SIZE`, `METRIC_FREE_DISK`, `METRIC_WAL_SIZE`, `HIGH_WATER`, `check_pair_direction`, and `direction_for`.

### Method
- Edit in place; keep the other keys, defaults, validators, and `effective_uids`.
- Keep the unknown-key refusal as it is; a name that is neither declared nor in `_REMOVED_KEYS` (new) still fails with the unknown-keys message.

### Details
Message form for a removed key: `configuration key 'free_disk_warning_percent' was removed; use 'free_disk_warning_mb'`. The helper iterates `_REMOVED_KEYS` (new) in declaration order and raises on the first match, so the message names exactly one key; a table carrying both old keys reports the first, and the operator fixes the second on the next load.

The pair message for the free-disk pair stays `free_disk pair must have warning above critical`; the store-size and WAL pairs stay `... warning below critical`. The tests pin `f"{pair} pair"` in the message, so the pair name is part of the contract.

## Compatibility considerations
- Breaking configuration change by design: a Writer configuration that carries `free_disk_warning_percent` or `free_disk_critical_percent` no longer loads. The deployed `/opt/llm/config/audit_writer.toml` carries them; `deploy/deploy.sh` replaces it before the Writer starts and the Writer has not been started, so no running process is affected.
- `WriterConfig` loses two fields and gains two; its only constructor callers are this module, the server's thresholds builder (row 6), and tests (row 5).

## Security considerations
N/A: the error message names a key and its replacement and never echoes a configured value; no path or secret is read.

## Rollback considerations
Revert the commit of the release unit; no persisted state depends on the key names, and the shipped TOML (row 4) reverts with it.

## Validation plan
- `uv run pytest tests/audit_store/test_writer_config.py -v` (row 5) after the unit's last row lands.
- `uv run ruff format scripts/audit_store/writer_config.py && uv run ruff check scripts/audit_store/writer_config.py && uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`.
- `PYTHONPATH=scripts uv run lint-imports`.
- `uv run radon cc scripts/audit_store/writer_config.py -s -n C` shows `load_writer_config` no higher than its baseline (C, 12).

## Completion criteria
- `free_disk_warning_mb` and `free_disk_critical_mb` load as positive integers with defaults 4096 and 1024, and the percentage names appear nowhere in `_KEYS`, `WriterConfig`, or the loader.
- A configuration with either removed key fails with `WriterConfigError` naming the key, saying it was removed, and naming the replacement.
- A swapped or equal pair is refused for each of the three pairs, and the message names the pair.
- The module imports only `shared` beyond `audit_store`.

## Out of Scope
- The shipped TOML (row 4), the tests (row 5), the server thresholds builder (row 6), and any key other than the two free-disk keys.
- A shared removed-key helper for the other servers (the legacy-audit cutover Plan).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261209-150251 | 20261209-153015 | Files: scripts/audit_store/writer_config.py; ruff clean |
| 2 | Add or update tests per Validation plan (row 5 owns `tests/audit_store/test_writer_config.py`) | Completed | 20261209-150251 | 20261209-153015 | tests owned by row 5 (tests/audit_store/test_writer_config.py): 67 passed |
| 3 | Run the validation sequence (`rules/toolchain.md`) after the release unit has landed | Completed | 20261209-150251 | 20261209-153015 | release unit capacity-vocabulary: rows 1 to 16 stays In Progress until the end-of-unit run (release unit capacity-vocabulary) end-of-unit run 2026-12-09: 18630 passed, 22 failed; all 22 are tests/audit_store/test_maintenance_cli.py reading the stale deployed /opt/llm/config/audit_writer.toml (old percentage keys, rejected by the new loader); with AUDIT_WRITER_CONFIG_PATH pointing at no file the 544 audit tests pass; diff-cover 100%; mypy, lint-imports, ruff clean; bandit shows only the 4 pre-existing findings in scripts/db/episodic_retention.py; detect_stale_references flags removed names until archival |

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
- **Requirement ID**: `REQ-002` (MB keys, defaults, removed-key rejection, pair validation), `REQ-005` (shared import only)
- **Source issue**: issues/20261209-134122_auditcap001_audit-capacity-vocabulary-alignment.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261209-135819_auditcap001_audit-capacity-vocabulary-alignment.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-144659
- **Related target files**: `scripts/audit_store/writer_config.py`
