## Goal
- Cover the seven capacity keys, their defaults and their refusals, so the shipped values and the loader agree with the approved decision (REQ-002; AC-2).

## Scope
**Release unit**: N/A: not part of a release unit

- `tests/audit_store/test_writer_config.py`: the shipped-file case, the empty-file defaults case, and the refusal cases for the new keys. The existing assertions for the five current keys and the four retention keys are not changed.

## Assumptions
- The loader row (`scripts/audit_store/writer_config.py`, row 3) lands first and defines the field names and the defaults this test asserts.
- `test_shipped_file_has_the_approved_values` (line 29) reads `config/audit_writer.toml`, which is row 4 of this Plan, so the two rows land in the same change. Verification 2026-12-07: the four retention keys are already asserted here, so this row extends that case rather than creating it.
- The direction check the loader adds is asserted here, so the test names the pair, not a single value.

## Design decisions
- Assert the values, not merely the presence, because AC-2 is about the approved numbers being recorded in the file.
- Follow the parametrized `test_invalid_values_are_refused` shape already in the file for the new refusals, so no new test class is introduced. Verification 2026-12-07: the anchors moved when the retention row landed — the parametrized refusal test is at line 80, the empty-file case at 48, the no-socket-key case at 41; line 64 was the pre-retention position.

## Alternatives considered
- `N/A: test-only row with no production contract of its own. Verification 2026-12-07: the module is 6040 B in commit 485816540, under the 32768 B gate.`

## Implementation
### Target file
`tests/audit_store/test_writer_config.py`
### Procedure
- Extend `test_shipped_file_has_the_approved_values` (line 29, unchanged) with the seven approved values.
- Extend `test_defaults_apply_to_an_empty_file` (line 48, was 44) so an empty file still equals the dataclass defaults.
- Add cases to the parametrized refusal test (line 80, was 64): a percentage outside the open interval 0 to 100, a non-integer size, a zero interval, and each swapped pair (warning above critical for the sizes, warning below critical for free space).
- Keep `test_shipped_file_has_no_socket_key` (line 41, was 37) unchanged.
### Method
- Test file change only; the stand-in file writer helper `_write` already exists in the module.
### Details
- The module stays under the 32768 B gate.

## Compatibility considerations
- `N/A: no production code reads this file.`

## Security considerations
- `N/A: the refusal cases are the evidence that a mistyped threshold cannot report a full disk as healthy.`

## Rollback considerations
- Revert the commit.

## Validation plan
- `uv run pytest tests/audit_store/test_writer_config.py -q` passes.
- `uv run ruff check`, `uv run mypy` on the test file — no new finding.

## Completion criteria
- Every new key is asserted at its approved value, each refusal named in the Plan raises `WriterConfigError`, and the assertions for the existing keys are unchanged.

## Out of Scope
- The loader implementation and the shipped configuration file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the shipped-file, defaults and refusal cases | Completed | 20261207-232149 | 20261207-232149 | Shipped-file case extended with the seven approved values, the empty-file case with the seven defaults, and the parametrized refusals with the out-of-interval percentage, the non-integer size, the zero interval and each swapped pair; a case asserts the refusal names the pair. Anchors corrected by Step 3b: 29 unchanged, 48/41/80. |
| 2 | Run the targeted test | Completed | 20261207-232149 | 20261207-232149 | 46 passed. Row executed with rows 3 and 4 because the procedure's compatibility note requires the shipped file, the loader and these assertions to land in the same change. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | The key names asserted here depend on the owner decision recorded in the Plan's Blocker Log | No | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-002` (the capacity keys, defaults and refusals are covered by test)
- **Source issue**: `issues/20261207-100130_auditops002_audit-capacity-health.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-112511_auditops002_audit-capacity-health.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-160457
- **Related target files**: `tests/audit_store/test_writer_config.py`
