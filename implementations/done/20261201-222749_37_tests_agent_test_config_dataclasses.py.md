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
- Maintainer decision (2026-12-02): Supersedes this document's open `UNK-04`: the key name is `memory_max_events_per_session` with default 20, and the policy field is `max_events_per_session`.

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
- Step 3b verification finding (2026-12-02, maintainer decision): this file does not pin a `MemoryConfig` field set — it
  asserts individual defaults and rejections, so the Plan's evidence claim that the Memory field set is asserted here
  does not hold against the source. Only the default assertion is added. The enumerated Memory field sets that do exist
  are the builder expectation set in `tests/agent/test_config_builders.py` (the row 38 target, updated with the row 6
  builder read) and the registered-field sets in `tests/agent/services/test_config_reload.py` (recorded as a row 8
  deviation). No new pinned field-set case is added here.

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
| 1 | Add the new key to the pinned `MemoryConfig` field set | Completed | 20261202-173038 | 20261202-173038 | Files: tests/agent/test_config_dataclasses.py (test_defaults_valid gains the default assertion for the new key). Deviation: no pinned MemoryConfig field-set assertion exists in this file, so only the default assertion was added per the verification finding recorded in Details; the enumerated field sets are the builder expectation set in tests/agent/test_config_builders.py (row 38, updated with row 6) and the registered-field sets in tests/agent/services/test_config_reload.py (row 8 deviation). |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261202-173038 | 20261202-173038 | tests/agent/test_config_dataclasses.py + tests/agent/test_config_builders.py: 214 passed (1 assertion added). ruff format/check pass, check_docstrings pass, validation gates pass. Not part of a release unit, so no end-of-unit coverage run; the unit's earlier run already covered this scope. |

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
