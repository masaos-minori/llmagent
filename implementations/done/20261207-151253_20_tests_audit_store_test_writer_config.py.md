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
| 1 | Add the new key cases | Completed | 2026-12-07 | 2026-12-07 | Implemented in tests/audit_store/test_writer_config.py: the shipped-file case now asserts the four approved values (365, 1000, 100, empty list); the empty-file case asserts each default through the module constant where one exists; the parametrized refusal list gained `retention_days = 0`, `retention_days = -5`, `batch_rows = 1.5`, `startup_verify_events = "100"`, `maintenance_allowed_uids = 1000`, and `maintenance_allowed_uids = [-1]`; and one case proves the two allow-lists are separate through `allowed_uids = [1]` with `maintenance_allowed_uids = []`. Verification findings: (1) the procedure's independence case says "the two different tuples", so the assertion compares the loaded tuples, not the resolved sets, because `effective_uids` on an empty list resolves to the process's own uid, which the existing `test_maintenance_list_uses_the_same_rule` already covers. (2) `DEFAULT_MAINTENANCE_ALLOWED_UIDS` does not exist in `scripts/audit_store/writer_config.py`: the field default is the empty tuple literal, so that one assertion uses the literal and the other three use the constants, as the Details line allows. (3) Line references re-verified against the file at the evidence revision: 29, 37, 44, 64, 72 are as cited. (4) The existing assertion `load_writer_config(_write(tmp_path, "")) == mod.WriterConfig()` was kept, since the procedure says the existing assertions are not changed; the per-default assertions were added alongside it. |
| 2 | Run the targeted test and the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-07 | 2026-12-07 | ruff format and check pass, mypy clean on this test file (`--no-namespace-packages`). pytest: 31 passed for this file, 307 passed for tests/audit_store. `check_workitem_structure.py` reports no findings, `detect_stale_references.py` reports no stale reference, `check_test_taxonomy.py` reports no findings, `check_db_separation.py` exits 0, `uv run lint-imports` keeps the layer contract. `check_config_comment_length.py` reports only the pre-existing grandfathered warning on `config/tool_catalog.toml`, unrelated to this row. diff-cover runs once at the end of the batch. |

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
