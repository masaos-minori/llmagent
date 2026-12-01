# Register the Canonical Per-Session Event Limit in the Field Registry

## Goal

Add the per-session event limit to `CONFIG_FIELD_REGISTRY` so `/reload` reports it as a startup-only field
instead of an unregistered key (`REQ-004`, canonical configuration keys).

## Scope
**Release unit**: Canonical schema with its inventories

- Only `scripts/agent/services/config_field_registry.py` changes: one registry entry.
- The validator it references is a separate row of the same unit.

## Assumptions

- The key name follows the name the Agent spec records (`UNK-04`).
- The flag is `hot_reloadable = False`, because the extraction policy is built once from configuration at
  startup; a change stays pending until restart. The parity test row pins this flag.
- The existing Memory entries stay registered, including the retention and pin entries the fence inventory
  enumerates.

## Design decisions

- The entry composes the same type rule object the validator uses, so the registry and the validator cannot
  drift apart.

## Alternatives considered

- Register the key as hot-reloadable: rejected, the extraction policy is constructed at startup, so a live
  change would apply to no object and the report would be wrong.

## Implementation
### Target file
`scripts/agent/services/config_field_registry.py`

### Procedure
- Add a `ConfigFieldRegistry` entry for the per-session event limit in the Memory section block.
- Point it at the validator added by the matching row and the integer rule the neighboring integer entries
  use.

### Method

- Registry entry only; `scripts/agent/services/config_reload.py` reads the registry generically and needs no
  change.

### Details

- With the entry present, `/reload` reports the key in the startup-only category rather than the unregistered
  category documented in `docs/23_agent/agent_08_01_configuration-loading-agent-config.md`.
- `allow_empty` is not set: the value is an integer, not a string.

### Companion test files
N/A: no companion for this row; the parity test row (seq 39,
tests/agent/services/test_config_reload_parity.py) has its own document.
## Compatibility considerations

- The dataclass field, the validator, and this entry must land in the same unit, or the key resolves without
  a validator or is reported as unregistered.

## Security considerations

- N/A: no trust-boundary change.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

- `uv run pytest tests/agent/services/test_config_reload_parity.py`
- Expected: the new key is present in the Memory value table and is reported as startup-only.
- Full sequence per `rules/toolchain.md` with `uv run python tools/run_validation_gates.py`.

## Completion criteria

- The key is a registry entry with the validator and the startup-only flag, and the parity test covers it.

## Out of Scope

- Passing the value to the extraction policy (`scripts/agent/factory.py`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the Memory registry entry for the per-session event limit | Pending | — | — | Key name is `UNK-04`; `hot_reloadable = False` |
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
- **Requirement ID**: `REQ-004` (canonical configuration keys for the per-session event limit)
- **Source issue**: `issues/done/20261127-085931_amem003_episodic-core-recovery.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261201-211818_amem003_episodic-core-recovery.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-222749
- **Related target files**: `scripts/agent/services/config_field_registry.py`
