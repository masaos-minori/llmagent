# Read the Canonical Memory Key into the Memory Config Dataclass

## Goal

Read the canonical per-session event limit key in the Memory section builder so it lands on the dataclass
field added by the matching row (`REQ-004`, canonical configuration keys).

## Scope
**Release unit**: Canonical schema with its inventories

- Only `scripts/agent/config_section_builders.py` changes: one key read in `_build_memory_config`.
- The key declaration, the dataclass field, the validator, the registry entry, and the policy wiring are
  separate rows of the same unit.

## Assumptions

- The key name follows the name the Agent spec records (`UNK-04`); this document does not choose one.
- The existing Memory key reads and their defaults stay unchanged, including the legacy-retention keys the
  fence inventory enumerates.
- Maintainer decision (2026-12-02): Supersedes this document's open `UNK-04`: the key name is `memory_max_events_per_session` with default 20, and the policy field is `max_events_per_session`.

## Design decisions

- The new key is read with the same primitive the neighboring integer keys use, so the builder keeps one
  read style per type rule.

## Alternatives considered

- Read the key in the reload path separately: rejected, `_build_memory_config` is the single read point both
  entry points share, so a second read would split the contract the parity test asserts.

## Implementation
### Target file
`scripts/agent/config_section_builders.py`

### Procedure
- Read the per-session event limit key in `_build_memory_config` and pass it to the new `MemoryConfig` field.
- Keep the existing key reads and defaults intact.

### Method
- One read line using the integer getter the neighboring Memory keys already use; no new helper.

### Details

- The default is taken from the dataclass field, so the builder does not restate the default value.
- `scripts/agent/services/config_reload.py` reads the field registry generically, so this row needs no change
  there.

### Companion test files
- `tests/agent/test_config_builders.py`
  - Procedure: add the new key to the `_build_memory_config` expectation set that enumerates the Memory keys.
  - Validation: `uv run pytest tests/agent/test_config_builders.py`, which asserts the builder resolves the new
    key and leaves the existing key results unchanged.

## Compatibility considerations

- The field name in `scripts/agent/config_dataclasses.py` and the key name in `config/agent.toml` must match
  this read within the same unit.

## Security considerations

- N/A: no trust-boundary change.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

- `uv run pytest tests/agent/test_config_builders.py`
- Full sequence per `rules/toolchain.md` with `uv run python tools/run_validation_gates.py`.

## Completion criteria

- The builder resolves the per-session event limit key to the dataclass field, and the pinned builder field
  set includes it.

## Out of Scope

- Value validation of the key (`scripts/agent/services/config_validators.py`) and the policy wiring
  (`scripts/agent/factory.py`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Read the new key in `_build_memory_config` | Completed | 20261202-075231 | 20261202-075256 | Files: scripts/agent/config_section_builders.py |
| 2 | Add the key to the companion builder expectation set | Completed | 20261202-172541 | 20261202-172541 | tests/agent/test_config_builders.py: `memory_max_events_per_session` added to `_MEMORY_DEFAULTS`, the enumerated Memory key set this row names; 113 passed. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261202-172541 | 20261202-172541 | ruff/mypy/lint-imports/bandit/module-size pass; targeted tests 544 passed + builders 113 passed. Unit A end-of-unit run: 35 failed / 17372 passed / 4 skipped, diff-cover 95% (allowed red attributed to row 47 and the recorded flaky case). Gates pass. |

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
- **Related target files**: `scripts/agent/config_section_builders.py`, `tests/agent/test_config_builders.py`
