## Goal

Add the retention keys to the builder value tables, so the startup build is asserted to produce the configured values and the approved defaults when a key is absent (REQ-001; AC-01).

## Scope
**Release unit**: config contract

## Assumptions

- Field names follow procedure 02; non-blocking `Needs confirmation`.
- The module already carries `pytestmark = pytest.mark.contract` (`tests/agent/test_config_builders.py:51`) and its citation, so the classification is unchanged by this row.
- The two tables this module uses for the Memory section are the defaults table `_MEMORY_DEFAULTS` (`tests/agent/test_config_builders.py:195-211`) and the override dict inside `test_every_field_override_is_independently_reflected` (`tests/agent/test_config_builders.py:247-266`). Step 3b correction: the originally cited `148-152` and `177-181` are the Tool-section tables. The Memory defaults table holds literal values; only `SHIPPED_MEMORY_EMBED_URL` comes from `tests/agent/_config_test_defaults.py`, which is Plan row 18.

## Design decisions

- Both tables are extended, because the module asserts the build against each: the defaults table proves the approved default is applied when the key is absent, and the override table proves a supplied value reaches the field.
- The mapping key is carried as a dict value in the tables, matching the `tool_concurrency_limits` precedent (`tests/agent/test_config_builders.py:150`).

## Alternatives considered

- Adding only the defaults-table entries: rejected, the override path is what proves the builder reads the key rather than substituting a default.

## Implementation
### Target file
`tests/agent/test_config_builders.py`

### Procedure
- Add the five keys to the Memory defaults table `_MEMORY_DEFAULTS` (`tests/agent/test_config_builders.py:195-224` after the addition; originally `195-211`) with the approved values.
- Add the five keys to the override dict in `test_every_field_override_is_independently_reflected` (`tests/agent/test_config_builders.py:262-288` after the addition; originally `247-266`) with distinct values so a default cannot satisfy the assertion.

### Method

- Table entries only; the existing assertion loop covers them, so no new test function is needed.
- Values stay the approved defaults in the defaults table and different values in the override table.

### Details

- The override values must be values the validators accept (positive integers, threshold within 0.0 to 1.0), otherwise the build raises and the table assertion reports a validation failure instead of a mapping failure. Folded 2026-12-03: the retention values must also satisfy the cross-field bound `batch_size <= max_rows_per_cycle` (Plan row 4), so the chosen pair 9 and 9 satisfies it.
- The mapping override uses distinct keys from the approved set so the assertion shows the mapping is read as supplied. Folded 2026-12-03: one key from the approved set (`failure`) is enough, because the assertion compares dict equality; the mapping keys are the approved names, not new ones.

## Compatibility considerations

- The tables are read by assertions that iterate the section fields, so adding keys is additive; the assertions stay green only when the builder (Plan row 3) reads the same keys.

## Security considerations

N/A: assertions only.

## Rollback considerations

N/A: revert the commit.

## Validation plan

| Check | Command | Expected outcome |
|---|---|---|
| Builder value tables | `uv run pytest tests/agent/test_config_builders.py` | Pass after Plan row 3 reads the keys |
| Taxonomy classification | `uv run python tools/check_test_taxonomy.py` | Pass; the existing `contract` marker and citation are unchanged |
| Toolchain gates | ruff, mypy, pre-commit (`rules/toolchain.md`) | Pass |

## Completion criteria

Each retention key appears in both tables, and the builder test passes for the default case and the override case.

## Out of Scope

- The builder itself (Plan row 3) and the shared defaults table (Plan row 18).
- The validator rejection cases (Plan row 4).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the five keys to the defaults and override tables | Completed | 20261203-140742 | 20261203-140742 | Re-recorded 2026-12-03: this row was completed at 20261203-123139 before the tables were extended, so that stamp was recorded in error. The five keys are now in _MEMORY_DEFAULTS (tests/agent/test_config_builders.py:196-224) and the override dict (277-288), with values distinct from the approved defaults and satisfying the cross-field bound. Citation folded: the originally cited 148-152 and 177-181 are the Tool-section tables, not the Memory ones. |
| 2 | Run the module test and the taxonomy checker | Completed | 20261203-140742 | 20261203-140742 | Gate run: ruff format and check pass, check_test_taxonomy no findings, module 215 tests pass, including test_every_field_override_is_independently_reflected and the shared-table defaults assertion. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | N/A: no Unknown or Risk issue file is filed for this row | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-001` (the builder value tables assert the retention keys)
- **Source issue**: `issues/done/20261127-085933_amem005_episodic-retention-policy.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261202-235450_amem005_episodic-retention-policy.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-102752
- **Related target files**: `tests/agent/test_config_builders.py`
