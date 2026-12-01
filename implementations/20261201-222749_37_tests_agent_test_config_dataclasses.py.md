# Include the New Canonical Memory Key in the Pinned Field Set

## Goal

Make the pinned `MemoryConfig` field-set assertions include the new canonical Memory key for the per-session event
limit (`REQ-013`).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `tests/agent/test_config_dataclasses.py` changes.
- The field itself is the `scripts/agent/config_dataclasses.py` row; the key declaration and the builder read are
  separate rows of the same release unit.

## Assumptions

- The field name follows the key name the Agent spec records (`UNK-04`); the test asserts the name the dataclass row
  declares rather than inventing one.
- `tests/` is not a scan root of the fence inventory test, so no fence enumeration changes, and the legacy-key
  assertions stay because the existing keys remain declared.
- The default asserted in the test is the default the dataclass row declares; no value is invented here.

## Design decisions

- The pinned field set grows by one entry instead of being rewritten, so the existing Memory field assertions continue
  to describe the current shape.

## Alternatives considered

- Assert the new key only through the builder test: rejected, the field set is the record that pins the dataclass
  shape, and the reload parity test depends on that record.

## Implementation
### Target file
`tests/agent/test_config_dataclasses.py`

### Procedure

- Add the per-session event limit field to the pinned `MemoryConfig` field set and to the default assertion.
- Keep the existing Memory field assertions, including the retention and pin fields.

### Method

- Assertion additions only; the fixture and the helper that enumerates the field set stay unchanged.

### Details

- The test also pins that no unexpected field appears, so the added entry must match the dataclass row exactly.

### Companion test files
- N/A: this row is its own implementation row.

## Compatibility considerations

- `scripts/agent/services/config_field_registry.py` and `tests/agent/services/test_config_reload_parity.py` must name
  the same key in the same unit.

## Security considerations

- N/A: test assertions only.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

- `uv run pytest tests/agent/test_config_dataclasses.py`
- Full sequence per `rules/toolchain.md` with `uv run python tools/run_validation_gates.py`.

## Completion criteria

- The pinned field set includes the new canonical key with the declared default, and the existing assertions still
  pass.

## Out of Scope

- The dataclass field definition (`scripts/agent/config_dataclasses.py`), the key name and default (`UNK-04`), and the
  parity contract.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the new key to the pinned `MemoryConfig` field set | Pending | — | — | Key name is `UNK-04` |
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
- **Related target files**: `tests/agent/test_config_dataclasses.py`
