## Goal
- Add the four retention settings to the Writer configuration so the purge depth, batch bound, startup verification depth and the maintenance allow-list are refused when absent or out of range instead of silently weakened (REQ-007, AC-7).

## Scope
**Release unit**: N/A: not part of a release unit

- `_KEYS`, `WriterConfig` and the loader in `scripts/audit_store/writer_config.py` only. The existing five keys, their validation helpers and the path resolution order are not changed.

## Assumptions
- `retention_days` 365 and `batch_rows` (new) 1000 are the owner-approved values recorded in the Plan. `startup_verify_events` (new) and `maintenance_allowed_uids` (new) have no recorded owner value, so this procedure takes `startup_verify_events` (new) default 100 and `maintenance_allowed_uids` (new) default empty, meaning the Writer's own effective uid only, the same rule `allowed_uids` already has. These two defaults need owner confirmation before implementation. Owner decision of 2026-12-07: both defaults are approved as this procedure chose them.
- The maintenance allow-list is separate from the runtime allow-list: a peer allowed to append is not allowed to purge.

## Design decisions
- Reuse the existing helpers `_positive_int` and `_uids` for the new keys, so a bad value is refused by the same code path that refuses the existing ones and the error message still names the key, not the value.
- `maintenance_allowed_uids` (new) is validated by `_uids`, the same shape as `allowed_uids`, so an empty list means the Writer's own uid only.
- `startup_verify_events` (new) is a positive integer bound, not a percentage: the bounded walk must be expressible as a row count for the module that runs it.

## Alternatives considered
- Read the retention settings from `config/agent.toml`: rejected, ADR-018 INV-02 keeps the Writer's settings in its own file and no client process reads it.
- Allow a zero `retention_days` meaning "purge nothing": rejected, `_positive_int` refuses zero today and a zero retention window would delete the evidence the store exists to keep.

## Implementation
### Target file
`scripts/audit_store/writer_config.py`
### Procedure
- Add the four names to `_KEYS` (line 30, five keys today).
- Add the fields to `WriterConfig` with the defaults: `retention_days` (new) 365, `batch_rows` (new) 1000, `startup_verify_events` (new) 100, `maintenance_allowed_uids` (new) empty tuple.
- Extend `load_writer_config` to read the new keys with `_positive_int` for the three integers and `_uids` for the list.
- Keep the docstring statement that unknown keys are refused; no new exception type is introduced.
### Method
- The loader is a key loop over `_KEYS`; adding a key to the set and a field to the dataclass is the whole change, no new branch, so the grade of every block stays as the Plan's baseline records. (Verification 2026-12-07: `load_writer_config` is not a loop, it is one explicit expression per key, so the change adds four expressions. No branch is added, so the grade statement still holds.)
- Defaults live as module-level constants in the file's existing style (`DEFAULT_STORE_PATH`, `DEFAULT_QUEUE_BOUND`), so the empty-file test path keeps working. Implemented as `DEFAULT_RETENTION_DAYS`, `DEFAULT_BATCH_ROWS` and `DEFAULT_STARTUP_VERIFY_EVENTS`; no constant for the uid lists, whose default is the empty tuple on the dataclass field.
### Details
- The file is 4170 B; the addition keeps it well under the 32768 B gate, so no split is needed. 5324 B after the change.
- No socket path key is added: the maintenance socket path is an argument or the shared constant, not a configuration key.
- `_uids` did not take the key name, so both of its messages named `allowed_uids`; the Completion criteria require the error message to name the key, so `_uids` now takes the key as its first argument and the messages name the key that failed. The existing assertions for `allowed_uids` messages still pass.

## Compatibility considerations
- `config/audit_writer.toml` is the shipped file its own Plan row updates; `test_shipped_file_has_the_approved_values` in `tests/audit_store/test_writer_config.py` (the companion below) must be updated in the same change.
- `tools/check_config_comment_length.py` keeps the config file's comment blocks at most 5 lines; no block here changes.

## Security considerations
- Refusal on a missing or out-of-range value is the security property: a typo in `maintenance_allowed_uids` (new) cannot widen the allow-list silently.
- No new capability is granted by this file; capability comes from the maintenance authorizer.

## Rollback considerations
- Revert the commit; the shipped config file and the tests revert together.

## Validation plan
- `uv run pytest tests/audit_store/test_writer_config.py -q` — the four keys, their defaults from an empty file, and the refusals.
- `uv run ruff format`, `uv run ruff check`, `uv run mypy` on this file; `uv run bandit -r scripts/ -c pyproject.toml` reports no new finding.

## Completion criteria
- The four keys are accepted with the approved values, refused when unknown, mistyped or out of range, and the error message names the key (AC-7).

## Out of Scope
- The shipped config file values, the second socket, the purge algorithm, and the operator commands.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-07 | 2026-12-07 | Added the four keys to `_KEYS`, the four fields to `WriterConfig`, and the four expressions to `load_writer_config`. Verification findings recorded in Method and Details: the loader is per-key expressions not a loop; `_uids` now names the failing key so the Completion criteria's "the error message names the key" holds for both lists. |
| 2 | Add or update tests per Validation plan | Completed | 2026-12-07 | 2026-12-07 | No test file in this row: row 20 owns the assertions for the new keys. The existing 22 tests in `tests/audit_store/test_writer_config.py` pass unchanged, including the shipped-file case, so the loader defaults do not break the shipped values before row 16 lands. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-07 | 2026-12-07 | ruff format (reformatted the multi-line `_uids` call) and check pass; mypy clean on this file; bandit on this file reports no finding. lint-imports runs once at the end of the batch. pytest targeted: 22 passed. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | No recorded owner decision for `startup_verify_events` (new) and `maintenance_allowed_uids` (new); the defaults above are this procedure's choice | Yes | 2026-12-07 |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-007` (the Writer's configuration carries the retention settings)
- **Source issue**: `issues/20261207-100130_auditops001_audit-retention-integrity.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-112218_auditops001_audit-retention-integrity.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-151253
- **Related target files**: `scripts/audit_store/writer_config.py`

