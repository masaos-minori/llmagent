## Goal

Add the retention keys to the builder value tables, so the startup build is asserted to produce the configured values and the approved defaults when a key is absent (REQ-001; AC-01).

## Scope
**Release unit**: config contract

## Assumptions

- Field names follow procedure 02; non-blocking `Needs confirmation`.
- The module already carries `pytestmark = pytest.mark.contract` (`tests/agent/test_config_builders.py:51`) and its citation, so the classification is unchanged by this row.
- The two tables this module uses are the defaults table (`tests/agent/test_config_builders.py:148-152`) and the override table (`tests/agent/test_config_builders.py:177-181`); the defaults table values come from `tests/agent/_config_test_defaults.py`, which is Plan row 18.

## Design decisions

- Both tables are extended, because the module asserts the build against each: the defaults table proves the approved default is applied when the key is absent, and the override table proves a supplied value reaches the field.
- The mapping key is carried as a dict value in the tables, matching the `tool_concurrency_limits` precedent (`tests/agent/test_config_builders.py:150`).

## Alternatives considered

- Adding only the defaults-table entries: rejected, the override path is what proves the builder reads the key rather than substituting a default.

## Implementation
### Target file
`tests/agent/test_config_builders.py`

### Procedure
- Add the five keys to the defaults table (`tests/agent/test_config_builders.py:148-152`) with the approved values.
- Add the five keys to the override table (`tests/agent/test_config_builders.py:177-181`) with distinct values so a default cannot satisfy the assertion.

### Method

- Table entries only; the existing assertion loop covers them, so no new test function is needed.
- Values stay the approved defaults in the defaults table and different values in the override table.

### Details

- The override values must be values the validators accept (positive integers, threshold within 0.0 to 1.0), otherwise the build raises and the table assertion reports a validation failure instead of a mapping failure.
- The mapping override uses distinct keys from the approved set so the assertion shows the mapping is read as supplied.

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
| 1 | Add the five keys to the defaults and override tables | Pending | — | — | Plan Phase 4; depends on Plan rows 2, 3, 18 |
| 2 | Run the module test and the taxonomy checker | Pending | — | — | — |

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
