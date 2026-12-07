## Goal
- Cover the four new configuration keys, their defaults and their refusals, so the shipped values and the loader agree with the approved decision (REQ-007, AC-7).

## Scope
**Release unit**: N/A: not part of a release unit

- `tests/audit_store/test_writer_config.py`: the shipped-file case, the empty-file defaults case, and the refusal cases for the new keys. The existing assertions for the five current keys are not changed.

## Assumptions
- The production row (`scripts/audit_store/writer_config.py`, the row before this one) lands first and defines the field names and the defaults this test asserts.
- The shipped file read by `test_shipped_file_has_the_approved_values` (line 29) is `config/audit_writer.toml`, a target row of this Plan, so the two rows land in the same change.

## Design decisions
- The shipped-file test asserts values, not merely presence, because AC-7 is about the approved numbers being recorded in the file.
- The refusal cases follow the parametrized `test_invalid_values_are_refused` shape already in the file (line 64), so no new fixture is introduced.
- `test_shipped_file_has_no_socket_key` (line 37) stays unchanged: no socket key is added by this Plan.

## Alternatives considered
- Assert the defaults only through the empty-file path: rejected, the shipped file is the record of the owner decision and must be asserted separately.

## Implementation
### Target file
`tests/audit_store/test_writer_config.py`
### Procedure
- Extend `test_shipped_file_has_the_approved_values` with the four new keys: 365, 1000, the verification depth, and an empty maintenance allow-list.
- Extend `test_defaults_apply_to_an_empty_file` (line 44) with the four defaults.
- Add the refusal cases to the parametrized list: `retention_days` zero and negative, `batch_rows` a float, `startup_verify_events` a string, `maintenance_allowed_uids` a scalar instead of a list, and a negative uid in that list.
- Add one case proving the maintenance allow-list is independent of `allowed_uids`: a config with `allowed_uids = [1]` and `maintenance_allowed_uids = []` yields the two different tuples.
### Method
- Test-only change; the production loader is not touched by this row.
- Reuse `WriterConfigError` matching on the key name, which keeps `test_error_message_names_the_key_not_the_value` (line 72) as the model for the new cases.
### Details
- The new assertions use the module constants for defaults rather than literals where the constant exists, so a default change moves one place.

## Compatibility considerations
- `tools/check_config_comment_length.py` covers the config file, not this test; no interaction.
- The diff-coverage gate counts the changed lines of `scripts/audit_store/writer_config.py`, so this file must cover every new branch it adds.

## Security considerations
- `N/A: no production behavior change.`

## Rollback considerations
- Revert the commit; the test and the loader revert together.

## Validation plan
- `uv run pytest tests/audit_store/test_writer_config.py -q` — all cases pass.
- `uv run ruff format`, `uv run ruff check`, `uv run mypy` on this test file.

## Completion criteria
- Every new key has an approved-value assertion, a default assertion and at least one refusal assertion, and the independence of the two allow-lists is proven (AC-7).

## Out of Scope
- The loader implementation, the shipped configuration file, and the second socket.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the new key cases | Pending | — | — | |
| 2 | Run the targeted test and the validation sequence (`rules/toolchain.md`) | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Requirement ID**: `REQ-007` (the configuration keys, defaults and refusals are covered by tests)
- **Source issue**: `issues/20261207-100130_auditops001_audit-retention-integrity.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-112218_auditops001_audit-retention-integrity.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Workflow phase**: plan-to-implementation-procedure
- **Generated at**: 20261207-151253
- **Related target files**: `tests/audit_store/test_writer_config.py`
