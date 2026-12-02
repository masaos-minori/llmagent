# Add the Dataclass Field for the Canonical Memory Key

## Goal

Add the `MemoryConfig` field that carries the configurable per-session event limit, so the key declared in
`config/agent.toml` has a typed destination (`REQ-004`, canonical configuration keys).

## Scope
**Release unit**: Canonical schema with its inventories

- Only `scripts/agent/config_dataclasses.py` changes: one field on `MemoryConfig`.
- The builder, validator, and field-registry rows of the same unit read that field.

## Assumptions

- The field name and default follow the key name the Agent spec records (`UNK-04`); no value is invented
  here.
- `tests/agent/test_config_dataclasses.py` pins the `MemoryConfig` field set, so the field set changes only
  through that row, not through this document.
- Maintainer decision (2026-12-02): Supersedes this document's open `UNK-04`: the key name is `memory_max_events_per_session` with default 20, and the policy field is `max_events_per_session`.

## Design decisions

- The field is added to the existing `MemoryConfig`, not to a new section dataclass, so the pinned field set
  grows by one entry.

## Alternatives considered

- Express the limit as a policy constant instead of a configuration field: rejected, `REQ-006` requires the
  per-session event limit to be configurable.

## Implementation
### Target file
`scripts/agent/config_dataclasses.py`

### Procedure
- Add the per-session event limit field to `MemoryConfig` with the default the Agent spec records.
- Do not change the existing fields, including the legacy-retention fields the fence inventory enumerates.

### Method
- Field declaration plus the comment block the class already uses for each Memory field.

### Details

- Current `MemoryConfig` size is 18072 B against the 24576 B module gate (6504 B headroom), so one field is
  inside the gate; a growth beyond it would be a split-row candidate, not a silent crossing.
- Validation of the field's value stays in `scripts/agent/services/config_validators.py`, which is a
  separate row; no range check is added here.

### Companion test files
N/A: no companion for this row; the field-set test row (seq 37,
tests/agent/test_config_dataclasses.py) has its own document.
## Compatibility considerations

- `scripts/agent/services/config_field_registry.py` must reference the same key name in the same unit, or the
  key is reported as unregistered.

## Security considerations

- N/A: no trust-boundary change.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

- `uv run pytest tests/agent/test_config_dataclasses.py`
- `uv run python tools/check_module_size.py scripts/agent/config_dataclasses.py`
- Expected: the field resolves with the validated default; the module stays under the size gate.

## Completion criteria

- `MemoryConfig` carries the per-session event limit field, and the pinned field-set test names it.

## Out of Scope

- Reading the key from the raw config dict (`scripts/agent/config_section_builders.py`) and validating its
  value (`scripts/agent/services/config_validators.py`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the per-session event limit field to `MemoryConfig` | Completed | 20261202-075231 | 20261202-075256 | Files: scripts/agent/config_dataclasses.py |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261202-172541 | 20261202-172541 | ruff/mypy/lint-imports/bandit/module-size pass; targeted tests 544 passed. Unit A end-of-unit run: 35 failed / 17372 passed / 4 skipped, diff-cover 95% (allowed red attributed to row 47 and the recorded flaky case). Gates pass. The pinned field-set assertion this row's plan row names does not exist in tests/agent/test_config_dataclasses.py; that assertion is row 37's and is recorded there. |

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
- **Requirement ID**: `REQ-004` (canonical configuration keys for the per-session event limit)
- **Source issue**: `issues/done/20261127-085931_amem003_episodic-core-recovery.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261201-211818_amem003_episodic-core-recovery.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-222749
- **Related target files**: `scripts/agent/config_dataclasses.py`
