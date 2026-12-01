# Run the New Canonical Key Through the Reload Parity Value Table

## Goal

Include the per-session event limit in the Memory value table that both configuration entry points are run through,
so the parity contract covers the new key (`REQ-013`).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `tests/agent/services/test_config_reload_parity.py` changes.
- The validator and the registry entry are separate rows of the same release unit.

## Assumptions

- The key name follows the name the Agent spec records (`UNK-04`); the test asserts the name the registry row declares.
- The flag asserted for the new key is `hot_reloadable = False`, which is what the registry row declares, because the
  extraction policy is built once at startup.
- `allow_empty` is not asserted for this key: the value is an integer, so the existing string rule does not apply.
- `tests/` is not a scan root of the fence inventory test, so no fence enumeration changes.

## Design decisions

- The new key is added to the existing Memory value table rather than to a new table, so the same parity loop covers
  both entry points without a second contract.
- The reported category asserted is the startup-only category, not the unregistered category, which is what the registry
  entry makes true.

## Alternatives considered

- Assert the new key only through the builder field-set test: rejected, the parity contract is what pins that the
  validator and the registry entry reference the same rule object.

## Implementation
### Target file
`tests/agent/services/test_config_reload_parity.py`

### Procedure

- Add the per-session event limit to the Memory value table with a valid value and an out-of-range value.
- Assert the startup-only category for the new key and keep the existing Memory field assertions.

### Method

- Value-table and assertion additions only; the parity loop and the fixture shape stay unchanged.

### Details

- The out-of-range case asserts the same rejection message text the validator produces, so both entry points report
  identically.

### Companion test files
- N/A: this row is its own implementation row.

## Compatibility considerations

- `tests/agent/test_config_dataclasses.py` and `scripts/agent/services/config_field_registry.py` must name the same key
  in the same unit, or the parity run reports the key as unregistered.

## Security considerations

- N/A: test assertions only.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

- `uv run pytest tests/agent/services/test_config_reload_parity.py`
- Full sequence per `rules/toolchain.md` with `uv run python tools/run_validation_gates.py`.

## Completion criteria

- The Memory value table includes the new key, and both entry points accept a valid value and reject an out-of-range
  value with the same message.

## Out of Scope

- The validator implementation (`scripts/agent/services/config_validators.py`), the registry entry
  (`scripts/agent/services/config_field_registry.py`), and the key name (`UNK-04`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the new key to the Memory value table and the startup-only assertion | Pending | — | — | Key name is `UNK-04` |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |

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
- **Requirement ID**: `REQ-013` (test coverage of the canonical shape and the new canonical keys)
- **Source issue**: `issues/done/20261127-085931_amem003_episodic-core-recovery.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261201-211818_amem003_episodic-core-recovery.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-222749
- **Related target files**: `tests/agent/services/test_config_reload_parity.py`
